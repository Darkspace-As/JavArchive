import Foundation
import XCTest
import CSQLite
@testable import PrivateJournalCore

final class JournalTests: XCTestCase {
    private func withDatabase(_ body: (URL) throws -> Void) throws {
        let folder = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: false)
        defer { try? FileManager.default.removeItem(at: folder) }
        try body(folder.appendingPathComponent("fixture.sqlite"))
    }

    func testPersistenceAndEdit() throws {
        try withDatabase { url in
            let entry = try JournalEntry(title: "  Sample  ", date: "2024-02-29", rating: nil, note: "Private fixture")
            do {
                let store = try JournalStore(url: url)
                try store.save(entry)
                try store.save(entry)
                XCTAssertEqual(try store.entries(), [entry])
            }
            let reopened = try JournalStore(url: url)
            XCTAssertEqual(try reopened.entries(), [entry])
            let edited = try JournalEntry(id: entry.id, title: "Edited", date: entry.date, rating: 9, note: "")
            try reopened.save(edited)
            XCTAssertEqual(try reopened.entries(), [edited])
        }
    }

    func testStablePaginationAndDeletion() throws {
        try withDatabase { url in
            let store = try JournalStore(url: url)
            let old = try JournalEntry(title: "Old", date: "2026-01-01", rating: 1, note: "")
            let new = try JournalEntry(title: "New", date: "2026-01-02", rating: 10, note: "")
            try store.save(old); try store.save(new)
            XCTAssertEqual(try store.entries(limit: 1), [new])
            XCTAssertEqual(try store.entries(limit: 1, offset: 1), [old])
            XCTAssertEqual(try store.entries(limit: 1, offset: 2), [])
            try store.delete(id: new.id); try store.delete(id: new.id)
            XCTAssertEqual(try store.entries(), [old])
            XCTAssertThrowsError(try store.entries(limit: 0))
            XCTAssertThrowsError(try store.entries(limit: 101))
            XCTAssertThrowsError(try store.entries(offset: -1))
        }
    }

    func testValidation() throws {
        for date in ["2026-02-29", "1900-02-29", "0000-01-01", "2026-04-31", "2026-1-01", "２０２６-01-01"] {
            XCTAssertThrowsError(try JournalEntry(title: "Fixture", date: date, rating: nil, note: ""))
        }
        for rating in [0, 11] {
            XCTAssertThrowsError(try JournalEntry(title: "Fixture", date: "2026-01-01", rating: rating, note: ""))
        }
        XCTAssertThrowsError(try JournalEntry(title: " ", date: "2026-01-01", rating: nil, note: ""))
        XCTAssertThrowsError(try JournalEntry(title: "Fixture", date: "2026-01-01", rating: nil, note: "\0"))
        XCTAssertThrowsError(try JournalEntry(title: String(repeating: "a", count: 2001), date: "2026-01-01", rating: nil, note: ""))
        XCTAssertNoThrow(try JournalEntry(title: "Fixture", date: "2000-02-29", rating: 5, note: ""))
    }

    func testBoundTextDoesNotBecomeSQL() throws {
        try withDatabase { url in
            let store = try JournalStore(url: url)
            let entry = try JournalEntry(title: "' ; DROP TABLE journal; --", date: "2026-01-01", rating: nil, note: "测试・日本語・🌿")
            try store.save(entry)
            XCTAssertEqual(try store.entries(), [entry])
        }
    }

    func testFutureSchemaRefusedWithoutReset() throws {
        try withDatabase { url in
            var handle: OpaquePointer?
            XCTAssertEqual(sqlite3_open(url.path, &handle), SQLITE_OK)
            XCTAssertEqual(sqlite3_exec(handle, "PRAGMA user_version=99; CREATE TABLE sentinel(value TEXT)", nil, nil, nil), SQLITE_OK)
            sqlite3_close(handle)
            let before = try Data(contentsOf: url)
            XCTAssertThrowsError(try JournalStore(url: url)) { XCTAssertEqual($0 as? JournalError, .unsupportedSchema) }
            XCTAssertEqual(try Data(contentsOf: url), before)
        }
    }

    func testUnreadableDatabaseIsNotOverwritten() throws {
        try withDatabase { url in
            let data = Data("not a database".utf8)
            try data.write(to: url)
            XCTAssertThrowsError(try JournalStore(url: url))
            XCTAssertEqual(try Data(contentsOf: url), data)
        }
    }
}
