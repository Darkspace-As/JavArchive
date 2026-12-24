import Foundation
import XCTest
#if canImport(FoundationNetworking)
import FoundationNetworking
#endif
@testable import PrivateJournalCore

final class ServerTests: XCTestCase {
    func testRefreshPreservesDraftAndRecognizesCommittedChanges() {
        func row(_ note: String, _ revision: UUID? = nil) -> PersonalRecord {
            PersonalRecord(favorite: true, rating: 7, note: note, watch_status: "planned",
                           personal_tags: [], revision: revision)
        }
        let old = row("old"), draft = row("new"), remote = row("other", UUID())
        XCTAssertEqual(PersonalRefresh.decide(base: old, draft: old, server: remote), .useServer)
        XCTAssertEqual(PersonalRefresh.decide(base: old, draft: draft, server: old), .keepDraft)
        XCTAssertEqual(PersonalRefresh.decide(base: old, draft: draft, server: remote), .conflict)
        XCTAssertEqual(PersonalRefresh.decide(base: old, draft: draft, server: row("new", UUID())), .useServer)
        var changed = draft
        changed.rating = 6
        XCTAssertEqual(PersonalRefresh.decide(base: old, draft: changed, server: row("new", UUID())), .conflict)
    }

    func testAddressAndStatus() throws {
        for address in ["http://localhost", "https://x.test/api", "https://u:p@x.test",
                        "https://x.test?secret", "https://x.test/#abc", ""] {
            XCTAssertThrowsError(try ArchiveAPI(address: address))
        }
        for (code, error) in [(401, ServerError.expired), (403, .forbidden), (409, .conflict),
                              (429, .limited), (503, .network), (404, .missing)] {
            XCTAssertThrowsError(try ArchiveAPI.status(code)) { XCTAssertEqual($0 as? ServerError, error) }
        }
    }

    func testAnonymousSessionHasNoAccess() async throws {
        let api = try ArchiveAPI(address: "https://example.test:8443")
        do {
            _ = try await api.works(query: "", page: 0)
            XCTFail("Anonymous request succeeded")
        } catch { XCTAssertEqual(error as? ServerError, .expired) }
    }

    func testUnavailableTestGateway() async throws {
        guard ["untrusted", "disconnected"].contains(ProcessInfo.processInfo.environment["JA_FAILURE"] ?? "") else {
            throw XCTSkip("Requires an isolated network namespace")
        }
        let api = try ArchiveAPI(address: "https://archive.test:56456")
        do {
            _ = try await api.checkGateway()
            XCTFail("An unavailable gateway answered")
        } catch {
            let code = try XCTUnwrap(error as? ServerError)
            XCTAssertTrue([ServerError.network, .certificate, .offline].contains(code))
            if ProcessInfo.processInfo.environment["JA_FAILURE"] == "disconnected" {
                XCTAssertNotEqual(code, .certificate)
            }
        }
    }

    // Opt in only on a disposable TLS instance with one imported TVmaze show.
    func testDisposableServer() async throws {
        let env = ProcessInfo.processInfo.environment
        guard env["JAVARCHIVE_IOS_TEST"] == "1", let password = env["ADMIN_PASSWORD"] else {
            throw XCTSkip("Requires disposable TLS server")
        }
        let compose = env["JAVARCHIVE_COMPOSE_TLS"] == "1"
        let address = compose ? "https://archive.test:56456" : "https://127.0.0.1:56456"
        let api = try ArchiveAPI(address: address)
        let version = try await api.checkGateway()
        XCTAssertFalse(version.isEmpty)
        do { _ = try await api.serviceStatus(); XCTFail("Anonymous status") }
        catch { XCTAssertEqual(error as? ServerError, .expired) }
        do {
            _ = try await api.login(username: "unauthorized", password: password)
            XCTFail("Unknown account accepted")
        } catch { XCTAssertEqual(error as? ServerError, .expired) }
        let user = try await api.login(username: "admin", password: password)
        XCTAssertEqual(user, "admin")
        let status = try await api.serviceStatus()
        XCTAssertTrue(status.secure_cookie)
        XCTAssertEqual(status.database, "connected")
        if compose {
            XCTAssertEqual(status.services["worker"]?.status, "recent")
            XCTAssertEqual(status.services["scheduler"]?.status, "recent")
        }
        let works = try await api.works(query: "Planet Earth", page: 0)
        let work = try XCTUnwrap(works.first)
        let other = try ArchiveAPI(address: address)
        do {
            _ = try await other.personal(work.id)
            XCTFail("Shared session")
        } catch { XCTAssertEqual(error as? ServerError, .expired) }
        _ = try await other.login(username: "admin", password: password)
        let stale = try await other.personal(work.id)
        let web = URLSession(configuration: .ephemeral)
        defer { web.invalidateAndCancel() }
        let root = address + "/api/v1/"
        var request = URLRequest(url: try XCTUnwrap(URL(string: root + "auth/login")))
        request.httpMethod = "POST"
        request.setValue(address, forHTTPHeaderField: "Origin")
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.httpBody = try JSONEncoder().encode(["username": "admin", "password": password])
        let (_, login) = try await web.data(for: request)
        let response = try XCTUnwrap(login as? HTTPURLResponse)
        XCTAssertEqual(response.statusCode, 200)
        let header = try XCTUnwrap(response.value(forHTTPHeaderField: "Set-Cookie"))
        let cookie = try XCTUnwrap(HTTPCookie.cookies(withResponseHeaderFields: ["Set-Cookie": header],
                                                      for: try XCTUnwrap(request.url)).first)
        XCTAssertTrue(cookie.isSecure)
        request.setValue(cookie.name + "=" + cookie.value, forHTTPHeaderField: "Cookie")
        request.url = URL(string: root + "personal/works/" + work.id.uuidString)
        request.httpMethod = "PUT"
        request.httpBody = try JSONEncoder().encode(stale)
        var p = try await api.personal(work.id)
        let original = p
        p.note = UUID().uuidString
        p.rating = original.rating == 7 ? 6 : 7
        var saved = try await api.personal(work.id, save: p)
        XCTAssertEqual(saved.note, p.note)
        let refreshed = try await other.personal(work.id)
        XCTAssertEqual(refreshed, saved)
        let (_, conflict) = try await web.data(for: request)
        XCTAssertEqual((conflict as? HTTPURLResponse)?.statusCode, 409)
        request.url = URL(string: root + "auth/logout")
        request.httpBody = nil
        request.httpMethod = "POST"
        let (_, logout) = try await web.data(for: request)
        XCTAssertEqual((logout as? HTTPURLResponse)?.statusCode, 204)
        do {
            _ = try await other.personal(work.id, save: stale)
            XCTFail("Second client overwrote a concurrent edit")
        } catch { XCTAssertEqual(error as? ServerError, .conflict) }
        do {
            _ = try await api.personal(work.id, save: original)
            XCTFail("Stale revision accepted")
        } catch { XCTAssertEqual(error as? ServerError, .conflict) }
        saved.note = original.note
        saved.rating = original.rating
        _ = try await api.personal(work.id, save: saved)
        let jobs = try await api.request([ImportJob].self, "tasks")
        XCTAssertFalse(jobs.isEmpty)
        let sources = try await api.request([RemoteSource].self, "source-profiles")
        XCTAssertEqual(sources.first?.plugin_id, "javarchive.tvmaze")
        let path = "personal/works/\(work.id)/viewings"
        let id = UUID()
        let data = try JSONEncoder().encode(["viewed_on": "2025-01-02"])
        let before = try await api.request(ViewingPage.self, path)
        for _ in 1...2 {
            _ = try await api.request(Viewing.self, path + "/\(id)", method: "PUT", body: data)
        }
        let after = try await api.request(ViewingPage.self, path)
        XCTAssertEqual(after.count, before.count + 1)
        let favorites = try await api.request([CatalogWork].self, "works", query: ["shelf": "favorite"])
        XCTAssertEqual(favorites.first?.id, work.id)
        if env["JAVARCHIVE_LIVE_TVMAZE"] == "1" {
            let source = try XCTUnwrap(sources.first)
            let found = try await api.preview(source.id, query: "Planet Earth")
            let row = try XCTUnwrap(found.first { $0.identifier == work.identifier })
            var task = try await api.enqueue(source.id, identifier: row.identifier)
            for _ in 0..<45 {
                if task.status != "pending" && task.status != "running" { break }
                try await Task.sleep(nanoseconds: 1_000_000_000)
                task = try await api.request(ImportJob.self, "tasks/\(task.id)")
            }
            XCTAssertEqual(task.status, "succeeded")
            XCTAssertEqual(task.skipped, 1)
            let again = try await api.works(query: work.identifier, page: 0)
            XCTAssertEqual(again.map(\.id), [work.id])
        }
        try await other.logout()
        let stillActive = try await api.personal(work.id)
        XCTAssertEqual(stillActive.note, original.note)
        try await api.logout()
        do {
            _ = try await api.personal(work.id)
            XCTFail("Closed session was reused")
        } catch { XCTAssertEqual(error as? ServerError, .expired) }
    }
}
