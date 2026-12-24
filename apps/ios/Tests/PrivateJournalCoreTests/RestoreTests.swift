import Foundation
import XCTest
import CSQLite
@testable import PrivateJournalCore

final class RestoreTests: XCTestCase {
    func testManualReferenceValidationAndLegacyPayload() throws {
        var item = LibraryItem(code: "AB-123", title: "Sample")
        let legacy = try JSONEncoder().encode(item)
        XCTAssertFalse(String(decoding: legacy, as: UTF8.self).contains("javDBReference"))
        XCTAssertNil(try JSONDecoder().decode(LibraryItem.self, from: legacy).javDBURL)
        for value in ["http://javdb.com/v/a", "https://javdb.com.example/v/X", "https://u:p@javdb.com/v/X",
                      "https://javdb.com/v/", "https://javdb.com/v/../", "https://javdb.com/v/X?token=X",
                      "https://javdb.com/v/X#anchor", "https://javdb.com/v/%2f", "https://javdb.com/v/Ａ"] {
            item.javDBReference = value
            XCTAssertNil(item.javDBURL)
            XCTAssertThrowsError(try item.validate())
        }
    }

    func testUpgradeAndIsolatedRestore() throws {
        let folder = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: false)
        defer { try? FileManager.default.removeItem(at: folder) }
        let url = folder.appendingPathComponent("v1")
        var db: OpaquePointer?
        XCTAssertEqual(sqlite3_open(url.path, &db), SQLITE_OK)
        let id = UUID()
        let sql = """
            PRAGMA user_version=1;
            CREATE TABLE journal(id TEXT PRIMARY KEY, title TEXT, day TEXT, rating INTEGER, note TEXT);
            INSERT INTO journal VALUES ('\(id.uuidString)','Legacy','2026-01-01',9,'original');
            """
        XCTAssertEqual(sqlite3_exec(db, sql, nil, nil, nil), SQLITE_OK)
        sqlite3_close(db)
        let store = try JournalStore(url: url)
        XCTAssertEqual(try store.entries().first?.id, id)
        for i in 0..<101 {
            try store.save(JournalEntry(title: "Test \(i)", date: "2025-04-02", rating: nil, note: ""))
        }
        var item = LibraryItem(code: "ABC-012", title: "测试")
        item.javDBReference = "https://javdb.com/v/Fixture77"
        item.favorite = true
        item.cover = Data([0,1,2,254,255])
        item.note = "keep me"
        item.watched = ["2025-04-02", "2025-04-02"]
        item.lists = ["周末"]
        try store.save(item)
        item.rating = 8
        try store.save(item)
        XCTAssertThrowsError(try store.save(LibraryItem(code: " ａｂｃ-012 ", title: "Duplicate")))
        let data = try store.exportBackup()
        let target = folder.appendingPathComponent("restored")
        let copy = try JournalStore(url: target)
        XCTAssertEqual(try copy.restore(data).entries, 102)
        XCTAssertTrue(try copy.entries().isEmpty)
        XCTAssertEqual(try copy.restore(data, preview: false).works, 1)
        XCTAssertEqual(try copy.restore(data, preview: false).unchanged, 103)
        let reopened = try JournalStore(url: target)
        XCTAssertEqual(try reopened.library(matching: "abc"), [item])
        XCTAssertEqual(try reopened.library(matching: "ａｂｃ０１２"), [item])
        XCTAssertEqual(try reopened.library(matching: "abc 012"), [item])
        XCTAssertEqual(try reopened.library(matching: "Fixture77").first?.javDBURL?.absoluteString,
                       "https://javdb.com/v/Fixture77")
        XCTAssertEqual(try reopened.library(matching: "周末"), [item])
        XCTAssertEqual(try reopened.entries().first?.note, "original")
        XCTAssertEqual(try reopened.entries(offset: 100).count, 2)

        let conflict = try JournalStore(url: folder.appendingPathComponent("conflict"))
        item.note = "Newer"
        try conflict.save(item)
        XCTAssertThrowsError(try conflict.restore(data, preview: false))
        XCTAssertThrowsError(try conflict.restore(data.dropLast(), preview: false))
        XCTAssertTrue(try conflict.entries().isEmpty)
        XCTAssertEqual(try conflict.library(), [item])
    }
}
