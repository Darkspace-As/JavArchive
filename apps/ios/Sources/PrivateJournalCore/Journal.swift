import Foundation
import CSQLite

public enum JournalError: Error, Equatable {
    case invalidEntry, database, unsupportedSchema, corruptEntry, invalidBackup, conflict
}

public struct JournalEntry: Identifiable, Equatable, Sendable, Encodable {
    public let id: UUID
    public let title: String
    public let date: String
    public let rating: Int?
    public let note: String

    public init(id: UUID = UUID(), title: String, date: String, rating: Int?, note: String) throws {
        let cleanTitle = title.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !cleanTitle.isEmpty, cleanTitle.utf8.count <= 2000, note.utf8.count <= 40000,
              !cleanTitle.contains("\0"), !note.contains("\0"), Self.validDate(date),
              rating.map({ (1...10).contains($0) }) ?? true else { throw JournalError.invalidEntry }
        self.id = id; self.title = cleanTitle; self.date = date; self.rating = rating; self.note = note
    }

    static func validDate(_ text: String) -> Bool {
        let bytes = Array(text.utf8)
        guard bytes.count == 10, bytes[4] == 45, bytes[7] == 45,
              bytes.enumerated().allSatisfy({ $0.offset == 4 || $0.offset == 7 || (48...57).contains($0.element) })
        else { return false }
        let parts = text.split(separator: "-").compactMap { Int($0) }
        guard parts.count == 3, (1...9999).contains(parts[0]), (1...12).contains(parts[1]) else { return false }
        let year = parts[0], month = parts[1], day = parts[2]
        let leap = year % 4 == 0 && (year % 100 != 0 || year % 400 == 0)
        let days = [31, leap ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
        return (1...days[month - 1]).contains(day)
    }
}

/// Single-owner local SQLite journal. Calls must be serialized by the owner.
/// Errors intentionally omit SQL, database paths and personal input.
public final class JournalStore {
    private let db: OpaquePointer
    private static let transient = unsafeBitCast(-1, to: sqlite3_destructor_type.self)

    public init(url: URL, existingOnly: Bool = false) throws {
        guard url.isFileURL else { throw JournalError.database }
        var handle: OpaquePointer?
        let status = sqlite3_open_v2(url.path, &handle, SQLITE_OPEN_READWRITE | (existingOnly ? 0 : SQLITE_OPEN_CREATE) | SQLITE_OPEN_FULLMUTEX, nil)
        guard status == SQLITE_OK, let handle else {
            if let handle { sqlite3_close(handle) }
            throw JournalError.database
        }
        db = handle
        // Once db is initialized, Swift invokes deinit if a later step throws.
        guard sqlite3_busy_timeout(db, 3000) == SQLITE_OK else { throw JournalError.database }
        try initialize(existingOnly: existingOnly)
    }

    deinit { sqlite3_close(db) }

    func exec(_ sql: String) throws {
        guard sqlite3_exec(db, sql, nil, nil, nil) == SQLITE_OK else { throw JournalError.database }
    }

    func statement<T>(_ sql: String, _ action: (OpaquePointer) throws -> T) throws -> T {
        var pointer: OpaquePointer?
        guard sqlite3_prepare_v2(db, sql, -1, &pointer, nil) == SQLITE_OK, let pointer else {
            if let pointer { sqlite3_finalize(pointer) }
            throw JournalError.database
        }
        defer { sqlite3_finalize(pointer) }
        return try action(pointer)
    }

    private func initialize(existingOnly: Bool) throws {
        try exec("BEGIN IMMEDIATE")
        do {
            let version = try statement("PRAGMA user_version") { stmt -> Int32 in
                guard sqlite3_step(stmt) == SQLITE_ROW else { throw JournalError.database }
                return sqlite3_column_int(stmt, 0)
            }
            if existingOnly && version != 3 { throw JournalError.unsupportedSchema }
            switch version {
            case 0:
                try statement("SELECT 1 FROM sqlite_master WHERE type='table' LIMIT 1") {
                    guard sqlite3_step($0) == SQLITE_DONE else { throw JournalError.unsupportedSchema }
                }
                try exec("CREATE TABLE journal(id TEXT PRIMARY KEY NOT NULL, title TEXT NOT NULL, day TEXT NOT NULL, rating INTEGER CHECK(rating BETWEEN 1 AND 10), note TEXT NOT NULL)")
                try exec("CREATE INDEX journal_day ON journal(day DESC, id)")
                fallthrough
            case 1:
                try exec("CREATE TABLE library(id TEXT PRIMARY KEY NOT NULL, identity TEXT UNIQUE NOT NULL, payload TEXT NOT NULL)")
                try exec("PRAGMA user_version=2")
                fallthrough
            case 2:
                try exec("ALTER TABLE library ADD COLUMN cover TEXT")
                try exec("""
                    UPDATE library SET cover=json_extract(payload,'$.cover'),
                        payload=json_remove(payload,'$.cover') WHERE json_type(payload,'$.cover') IS NOT NULL
                    """)
                try scanWorks { _ in } // validate every migrated row before committing
                try exec("PRAGMA user_version=3")
                fallthrough
            case 3:
                try statement("SELECT id,identity,payload,cover FROM library LIMIT 0") {
                    guard sqlite3_step($0) == SQLITE_DONE else { throw JournalError.database }
                }
                try statement("SELECT id,title,day,rating,note FROM journal LIMIT 0") { stmt in
                    guard sqlite3_step(stmt) == SQLITE_DONE else { throw JournalError.database }
                }
            default: throw JournalError.unsupportedSchema
            }
            try exec("COMMIT")
        } catch {
            try? exec("ROLLBACK")
            throw error
        }
    }

    func bind(_ value: String, to stmt: OpaquePointer, at index: Int32) throws {
        let status = value.withCString { sqlite3_bind_text(stmt, index, $0, -1, Self.transient) }
        guard status == SQLITE_OK else { throw JournalError.database }
    }

    public func save(_ entry: JournalEntry) throws {
        try statement("INSERT INTO journal(id,title,day,rating,note) VALUES(?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET title=excluded.title,day=excluded.day,rating=excluded.rating,note=excluded.note") { stmt in
            try bind(entry.id.uuidString, to: stmt, at: 1)
            try bind(entry.title, to: stmt, at: 2)
            try bind(entry.date, to: stmt, at: 3)
            let status = entry.rating.map { sqlite3_bind_int(stmt, 4, Int32($0)) } ?? sqlite3_bind_null(stmt, 4)
            guard status == SQLITE_OK else { throw JournalError.database }
            try bind(entry.note, to: stmt, at: 5)
            guard sqlite3_step(stmt) == SQLITE_DONE else { throw JournalError.database }
        }
    }

    public func delete(id: UUID) throws {
        try statement("DELETE FROM journal WHERE id=?") { stmt in
            try bind(id.uuidString, to: stmt, at: 1)
            guard sqlite3_step(stmt) == SQLITE_DONE else { throw JournalError.database }
        }
    }

    public func entries(limit: Int = 50, offset: Int = 0) throws -> [JournalEntry] {
        guard (1...100).contains(limit), (0...Int(Int32.max)).contains(offset) else { throw JournalError.invalidEntry }
        return try readEntries(limit: limit, offset: offset, id: nil)
    }

    func readEntries(limit: Int = 1, offset: Int = 0, id: UUID?) throws -> [JournalEntry] {
        let clause = id == nil ? "ORDER BY day DESC,id" : "WHERE id=?3"
        return try statement("SELECT id,title,day,rating,note FROM journal " + clause + " LIMIT ?1 OFFSET ?2") { stmt in
            guard sqlite3_bind_int(stmt, 1, Int32(limit)) == SQLITE_OK,
                  sqlite3_bind_int(stmt, 2, Int32(offset)) == SQLITE_OK else { throw JournalError.database }
            if let id { try bind(id.uuidString, to: stmt, at: 3) }
            var result: [JournalEntry] = []
            func text(_ column: Int32) throws -> String {
                guard let value = sqlite3_column_text(stmt, column) else { throw JournalError.corruptEntry }
                let length = Int(sqlite3_column_bytes(stmt, column))
                guard let decoded = String(bytes: UnsafeBufferPointer(start: value, count: length), encoding: .utf8)
                else { throw JournalError.corruptEntry }
                return decoded
            }
            while true {
                switch sqlite3_step(stmt) {
                case SQLITE_ROW:
                    guard let id = UUID(uuidString: try text(0)) else { throw JournalError.corruptEntry }
                    let rating = sqlite3_column_type(stmt, 3) == SQLITE_NULL ? nil : Int(sqlite3_column_int64(stmt, 3))
                    do {
                        result.append(try JournalEntry(id: id, title: text(1), date: text(2), rating: rating, note: text(4)))
                    } catch { throw JournalError.corruptEntry }
                case SQLITE_DONE: return result
                default: throw JournalError.database
                }
            }
        }
    }
}
