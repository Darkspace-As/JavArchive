import Foundation
import XCTest
@testable import PrivateJournalCore

final class ServerTests: XCTestCase {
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

    // Opt in only on a disposable TLS instance with one imported TVmaze show.
    func testDisposableServer() async throws {
        let env = ProcessInfo.processInfo.environment
        guard env["JAVARCHIVE_IOS_TEST"] == "1", let password = env["ADMIN_PASSWORD"] else {
            throw XCTSkip("Requires disposable TLS server")
        }
        let address = "https://127.0.0.1:56456"
        let api = try ArchiveAPI(address: address)
        do {
            _ = try await api.login(username: "unauthorized", password: password)
            XCTFail("Unknown account accepted")
        } catch { XCTAssertEqual(error as? ServerError, .expired) }
        let user = try await api.login(username: "admin", password: password)
        XCTAssertEqual(user, "admin")
        let works = try await api.works(query: "Planet Earth", page: 0)
        let work = try XCTUnwrap(works.first)
        let other = try ArchiveAPI(address: address)
        do {
            _ = try await other.personal(work.id)
            XCTFail("Shared session")
        } catch { XCTAssertEqual(error as? ServerError, .expired) }
        var p = try await api.personal(work.id)
        let original = p
        p.note = UUID().uuidString
        var saved = try await api.personal(work.id, save: p)
        XCTAssertEqual(saved.note, p.note)
        do {
            _ = try await api.personal(work.id, save: original)
            XCTFail("Stale revision accepted")
        } catch { XCTAssertEqual(error as? ServerError, .conflict) }
        saved.note = original.note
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
        try await api.logout()
        do {
            _ = try await api.personal(work.id)
            XCTFail("Closed session was reused")
        } catch { XCTAssertEqual(error as? ServerError, .expired) }
    }
}
