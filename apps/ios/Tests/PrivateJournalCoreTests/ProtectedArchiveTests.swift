import Foundation
import XCTest
import CSQLite
@testable import PrivateJournalCore

final class ProtectedArchiveTests: XCTestCase {
    func testV2PayloadMigrationAndFailureRollback() throws {
        let url = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        defer { try? FileManager.default.removeItem(at: url) }
        XCTAssertThrowsError(try JournalStore(url: url, existingOnly: true))
        XCTAssertFalse(FileManager.default.fileExists(atPath: url.path))
        let original = try JournalStore(url: url)
        try original.exec("ALTER TABLE library DROP COLUMN cover")
        try original.exec("PRAGMA user_version=2")
        var row = LibraryItem(code: "T-001", title: "Legacy")
        row.cover = Data([0, 1, 255, 17])
        let raw = String(decoding: try JSONEncoder().encode(row), as: UTF8.self)
        try original.statement("INSERT INTO library VALUES(?,?,?)") { s in
            try original.bind(row.id.uuidString, to: s, at: 1)
            try original.bind(row.identity, to: s, at: 2)
            try original.bind(raw, to: s, at: 3)
            XCTAssertEqual(sqlite3_step(s), SQLITE_DONE)
        }
        try original.exec("INSERT INTO library VALUES('bad','bad','not json')")
        XCTAssertThrowsError(try JournalStore(url: url))
        try original.statement("PRAGMA user_version") {
            XCTAssertEqual(sqlite3_step($0), SQLITE_ROW)
            XCTAssertEqual(sqlite3_column_int($0, 0), 2)
        }
        try original.exec("DELETE FROM library WHERE id='bad'")
        let migrated = try JournalStore(url: url)
        XCTAssertEqual(try migrated.work(id: row.id), row)
        let partial = try XCTUnwrap(migrated.library(includeCovers: false).first)
        XCTAssertTrue(partial.deferredCover == true && partial.cover == nil)
        XCTAssertThrowsError(try migrated.save(partial))
        XCTAssertEqual(try migrated.work(id: row.id), row)
    }

    func testSavedIndexEntryMatchesReloadWithoutDroppingCover() throws {
        let dir = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: false)
        defer { try? FileManager.default.removeItem(at: dir) }
        let url = dir.appendingPathComponent("library")
        let store = try JournalStore(url: url)
        var item = LibraryItem(code: "TEST-1", title: "Fixture")
        XCTAssertEqual(item.indexEntry, item)
        item.cover = Data([0, 1, 2])
        try store.save(item)
        let row = item.indexEntry
        XCTAssertNil(row.cover)
        XCTAssertEqual(row.deferredCover, true)
        XCTAssertEqual(row.indexEntry, row)
        XCTAssertEqual(try store.library(includeCovers: false), [row])
        XCTAssertThrowsError(try store.save(row))
        let reopened = try JournalStore(url: url, existingOnly: true)
        var full = try XCTUnwrap(reopened.work(id: row.id))
        XCTAssertEqual(full.cover, Data([0, 1, 2]))
        full.favorite.toggle()
        try reopened.save(full)
        XCTAssertEqual(try store.work(id: row.id), full)
        full.cover = nil
        try reopened.save(full)
        XCTAssertEqual(try store.library(includeCovers: false), [full])
    }

    func testEncryptedRoundTripAndLateFailure() throws {
        let dir = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: false)
        defer { try? FileManager.default.removeItem(at: dir) }
        let file = dir.appendingPathComponent("archive.jab")
        let pass = "fixture-" + UUID().uuidString
        let sourceURL = dir.appendingPathComponent("source")
        let source = try JournalStore(url: sourceURL)
        let entry = try JournalEntry(title: "日记", date: "2024-02-29", rating: 9, note: "test")
        try source.save(entry)
        var item = LibraryItem(code: "T-2", title: "record")
        item.cover = Data(repeating: 28, count: 200000)
        item.lists = ["list"]
        item.note = "UNIQUE FIXTURE PRIVATE NOTE"
        item.watched = ["2025-01-01"]
        item.favorite = true
        item.rating = 8
        try source.save(item)
        XCTAssertThrowsError(try source.exportEncrypted(to: file, password: "short"))
        try JournalStore(url: sourceURL, existingOnly: true).exportEncrypted(to: file, password: pass)
        XCTAssertThrowsError(try source.exportEncrypted(to: file, password: pass))
        let raw = try Data(contentsOf: file)
        XCTAssertNil(raw.range(of: Data(item.note.utf8)))
        let restored = dir.appendingPathComponent("restored")
        let copy = try JournalStore(url: restored)
        XCTAssertThrowsError(try copy.importFile(file, password: pass + "wrong"))
        let preview = try copy.importFile(file, password: pass)
        XCTAssertEqual(preview.summary, RestoreSummary(entries: 1, works: 1, unchanged: 0))
        XCTAssertTrue(try copy.entries().isEmpty)
        var broken = raw
        broken[broken.count - 1] ^= 1
        for altered in [broken, raw.dropLast(), raw + Data([0])] {
            try altered.write(to: file)
            XCTAssertThrowsError(try copy.importFile(file, password: pass, confirming: preview))
            XCTAssertTrue(try copy.entries().isEmpty)
            XCTAssertTrue(try copy.library().isEmpty)
        }
        let replacement = dir.appendingPathComponent("new.jab")
        try source.exportEncrypted(to: replacement, password: pass)
        XCTAssertThrowsError(try copy.importFile(replacement, password: pass, confirming: preview))
        XCTAssertTrue(try copy.entries().isEmpty)
        try raw.write(to: file)
        _ = try copy.importFile(file, password: pass, confirming: preview)
        let reopened = try JournalStore(url: restored)
        XCTAssertEqual(try reopened.entries(), [entry])
        XCTAssertEqual(try reopened.library(), [item])
        let repeatReceipt = try reopened.importFile(file, password: pass)
        XCTAssertEqual(try reopened.importFile(file, password: pass, confirming: repeatReceipt).summary.unchanged, 2)
        let conflict = try JournalStore(url: dir.appendingPathComponent("conflict"))
        let before = try conflict.importFile(file, password: pass)
        item.note = "Newer"
        try conflict.save(item)
        XCTAssertThrowsError(try conflict.importFile(file, password: pass, confirming: before))
        XCTAssertEqual(try conflict.library(), [item])
        XCTAssertTrue(try conflict.entries().isEmpty)
        let legacy = dir.appendingPathComponent("old.json")
        try source.exportBackup().write(to: legacy)
        let target = try JournalStore(url: dir.appendingPathComponent("legacy"))
        let check = try target.importFile(legacy, password: "")
        _ = try target.importFile(legacy, password: "", confirming: check)
        XCTAssertEqual(try target.library(), try source.library())
    }
}
