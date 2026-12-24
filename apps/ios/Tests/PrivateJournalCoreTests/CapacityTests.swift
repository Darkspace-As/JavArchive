import Foundation
import XCTest
#if canImport(Darwin)
import Darwin
#endif
@testable import PrivateJournalCore

final class CapacityTests: XCTestCase {
    /// One scenario per test process so the peak includes no earlier fixture.
    func testSyntheticLibrary() throws {
        let env = ProcessInfo.processInfo.environment
        guard let count = env["JA_CAPACITY_COUNT"].flatMap(Int.init),
              let bytes = env["JA_COVER_BYTES"].flatMap(Int.init) else {
            throw XCTSkip("Opt in with JA_CAPACITY_COUNT and JA_COVER_BYTES")
        }
        guard (1...5000).contains(count), (0...300000).contains(bytes),
              count * bytes <= 50_000_000 else { return XCTFail("Unsupported fixture size") }
        let dir = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: false)
        defer { try? FileManager.default.removeItem(at: dir) }
        let url = dir.appendingPathComponent("test.sqlite")
        let cover = bytes == 0 ? nil : Data(repeating: 72, count: bytes)
        do {
            let store = try JournalStore(url: url)
            // Fixture setup outside timed operations.
            try store.exec("BEGIN")
            for i in 0..<count {
                var item = LibraryItem(code: "SYN-\(i)", title: "Title \(i)")
                item.cover = cover
                item.lists = ["list"]
                item.watched = ["2024-02-29"]
                try store.save(item)
            }
            try store.exec("COMMIT")
        }
        func now() -> Double { ProcessInfo.processInfo.systemUptime }
        func ms(_ start: Double) -> Int { Int((now() - start) * 1000) }
        let start = now()
        let db = try JournalStore(url: url)
        let rows = try db.library(includeCovers: false)
        XCTAssertEqual(rows.count, count)
        let opened = ms(start)
        let s = now()
        XCTAssertEqual(rows.filter { $0.matches("syn\(count - 1)") }.count, 1)
        let search = ms(s)
        let t = now()
        var edited = try XCTUnwrap(db.work(id: XCTUnwrap(rows.first).id))
        edited.note = "Edited"
        try db.save(edited)
        XCTAssertEqual(try db.work(id: edited.id)?.note, "Edited")
        let saved = ms(t)
        let e = now()
        let file = dir.appendingPathComponent("archive.jab")
        let password = UUID().uuidString
        try db.exportEncrypted(to: file, password: password)
        let size = try file.resourceValues(forKeys: [.fileSizeKey]).fileSize ?? 0
        let exported = ms(e)
        let target = try JournalStore(url: dir.appendingPathComponent("new.sqlite"))
        let receipt = try target.importFile(file, password: password)
        XCTAssertEqual(receipt.summary.works, count)
        XCTAssertTrue(try target.library(includeCovers: false).isEmpty)
        _ = try target.importFile(file, password: password, confirming: receipt)
        XCTAssertEqual(try target.work(id: edited.id), edited)
        XCTAssertEqual(try target.library(includeCovers: false).count, count)
        var rss = "see Instruments"
        #if os(Linux)
        let status = try String(contentsOfFile: "/proc/self/status", encoding: .utf8)
        rss = status.components(separatedBy: "\n").first { $0.hasPrefix("VmHWM") } ?? "unknown"
        #elseif canImport(Darwin)
        var usage = rusage()
        if getrusage(RUSAGE_SELF, &usage) == 0 { rss = "\(usage.ru_maxrss / 1024) KiB" }
        #endif
        print("CAPACITY n=\(count) cover=\(bytes) open_ms=\(opened) search_ms=\(search) save_ms=\(saved) export_ms=\(exported) bytes=\(size) peak=\(rss)")
    }
}
