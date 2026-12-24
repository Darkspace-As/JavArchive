import Foundation
import CSQLite

extension JournalEntry: Decodable {
    private enum EntryKeys: String, CodingKey { case id, title, date, rating, note }
    public init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: EntryKeys.self)
        try self.init(id: c.decode(UUID.self, forKey: .id), title: c.decode(String.self, forKey: .title),
                      date: c.decode(String.self, forKey: .date), rating: c.decodeIfPresent(Int.self, forKey: .rating),
                      note: c.decode(String.self, forKey: .note))
    }
}

public struct LibraryItem: Identifiable, Equatable, Codable, Sendable {
    public let id: UUID
    public var code: String
    public var title: String
    public var people: String = ""
    public var studio: String = ""
    public var release: String = ""
    public var favorite = false
    public var rating: Int?
    public var note = ""
    public var lists: [String] = []
    public var watched: [String] = []
    public var cover: Data?
    public internal(set) var deferredCover: Bool?
    public var javDBReference: String?

    /// Match a library(includeCovers: false) row without reloading the entire library.
    /// A row with a deferred cover cannot be saved until the full work is read.
    public var indexEntry: Self {
        guard cover != nil else { return self }
        var row = self
        row.cover = nil
        row.deferredCover = true
        return row
    }

    /// Only a manually entered canonical work page. Never persist query strings or user info.
    public var javDBURL: URL? {
        guard let value = javDBReference, value.hasPrefix("https://javdb.com/v/") else { return nil }
        let token = value.dropFirst("https://javdb.com/v/".count)
        guard (1...64).contains(token.utf8.count),
              token.allSatisfy({ $0.isASCII && ($0.isLetter || $0.isNumber) }) else { return nil }
        return URL(string: value)
    }
    public var modified = Date()

    public init(id: UUID = UUID(), code: String, title: String) {
        self.id = id
        self.code = code
        self.title = title
    }

    var identity: String {
        code.precomposedStringWithCompatibilityMapping.trimmingCharacters(in: .whitespacesAndNewlines).lowercased()
    }

    func validate() throws {
        guard deferredCover == nil, javDBReference == nil || javDBURL != nil,
              (cover?.count ?? 0) <= 300_000, !identity.isEmpty, !title.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty,
              [title, people, studio, code].allSatisfy({ $0.utf8.count <= 2000 && !$0.contains("\0") }),
              note.utf8.count <= 40000, !note.contains("\0"),
              release.isEmpty || JournalEntry.validDate(release),
              rating.map({ (1...10).contains($0) }) ?? true,
              watched.count <= 10000, watched.allSatisfy(JournalEntry.validDate),
              lists.count <= 100, Set(lists).count == lists.count,
              lists.allSatisfy({ !$0.isEmpty && $0.utf8.count <= 400 && !$0.contains("\0") }),
              (Date.distantPast...Date.distantFuture).contains(modified)
        else { throw JournalError.invalidEntry }
    }

    public func matches(_ query: String) -> Bool {
        let key = query.trimmingCharacters(in: .whitespacesAndNewlines)
        if key.isEmpty { return true }
        func compact(_ value: String) -> String {
            value.precomposedStringWithCompatibilityMapping.lowercased()
                .filter { !$0.isWhitespace && $0 != "-" }
        }
        let needle = compact(key)
        if !needle.isEmpty && compact(code).contains(needle) { return true }
        return ([title, code, people, studio, note, javDBReference ?? ""] + lists).contains {
            $0.localizedCaseInsensitiveContains(key)
        }
    }
}

public struct RestoreSummary: Equatable, Sendable {
    public let entries: Int
    public let works: Int
    public let unchanged: Int
}

private struct Archive: Codable {
    let format: String
    let entries: [JournalEntry]
    let works: [LibraryItem]
}

extension JournalStore {
    func transaction<T>(_ action: () throws -> T) throws -> T {
        try exec("BEGIN IMMEDIATE")
        do {
            let value = try action()
            try exec("COMMIT")
            return value
        } catch {
            try? exec("ROLLBACK")
            throw error
        }
    }

    public func library(matching query: String = "", includeCovers: Bool = true) throws -> [LibraryItem] {
        var rows: [LibraryItem] = []
        try scanWorks(includeCovers: includeCovers) { if $0.matches(query) { rows.append($0) } }
        return rows.sorted { $0.modified > $1.modified }
    }

    public func work(id: UUID) throws -> LibraryItem? {
        var row: LibraryItem?
        try scanWorks(id: id) { row = $0 }
        return row
    }

    func scanWorks(id: UUID? = nil, includeCovers: Bool = true, _ body: (LibraryItem) throws -> Void) throws {
        let image = includeCovers ? "cover" : "cover IS NOT NULL"
        let filter = id == nil ? "" : " WHERE id=?"
        try statement("SELECT id,identity,payload," + image + " FROM library" + filter) { stmt in
            if let id { try bind(id.uuidString, to: stmt, at: 1) }
            while true {
                switch sqlite3_step(stmt) {
                case SQLITE_ROW:
                    guard let raw = sqlite3_column_text(stmt, 2),
                          let id = sqlite3_column_text(stmt, 0), let key = sqlite3_column_text(stmt, 1),
                          var item = try? JSONDecoder().decode(LibraryItem.self, from:
                            Data(bytes: raw, count: Int(sqlite3_column_bytes(stmt, 2)))),
                          item.id.uuidString == String(cString: id), item.identity == String(cString: key),
                          item.cover == nil
                    else { throw JournalError.corruptEntry }
                    if includeCovers, sqlite3_column_type(stmt, 3) != SQLITE_NULL {
                        guard let text = sqlite3_column_text(stmt, 3),
                              let cover = Data(base64Encoded: String(cString: text)) else { throw JournalError.corruptEntry }
                        item.cover = cover
                    }
                    try item.validate()
                    if !includeCovers && sqlite3_column_int(stmt, 3) != 0 { item.deferredCover = true }
                    try body(item)
                case SQLITE_DONE: return
                default: throw JournalError.database
                }
            }
        }
    }

    public func save(_ item: LibraryItem) throws {
        try item.validate() // never write back a partial index row
        var metadata = item
        metadata.cover = nil
        let json = String(decoding: try JSONEncoder().encode(metadata), as: UTF8.self)
        try statement("""
            INSERT INTO library(id,identity,payload,cover) VALUES(?,?,?,?)
            ON CONFLICT(id) DO UPDATE SET identity=excluded.identity,payload=excluded.payload,cover=excluded.cover
            """) { stmt in
            try bind(item.id.uuidString, to: stmt, at: 1)
            try bind(item.identity, to: stmt, at: 2)
            try bind(json, to: stmt, at: 3)
            if let cover = item.cover { try bind(cover.base64EncodedString(), to: stmt, at: 4) }
            switch sqlite3_step(stmt) {
            case SQLITE_CONSTRAINT: throw JournalError.conflict
            case SQLITE_DONE: return
            default: throw JournalError.database
            }
        }
    }

    private func snapshot() throws -> Archive {
        var all: [JournalEntry] = []
        while true {
            let page = try entries(limit: 100, offset: all.count)
            all += page
            if page.count < 100 { break }
        }
        return try Archive(format: "JavArchive.local/1", entries: all, works: library())
    }

    public static let backupLimit = 32 * 1024 * 1024

    public func exportBackup() throws -> Data {
        let data = try transaction { try JSONEncoder().encode(snapshot()) }
        guard data.count <= Self.backupLimit else { throw JournalError.invalidBackup }
        return data
    }

    /// Recheck every identity under the write lock at confirmation, even after a preview.
    @discardableResult
    public func restore(_ data: Data, preview: Bool = true) throws -> RestoreSummary {
        guard data.count <= Self.backupLimit,
              let archive = try? JSONDecoder().decode(Archive.self, from: data),
              archive.format == "JavArchive.local/1",
              Set(archive.entries.map(\.id)).count == archive.entries.count,
              Set(archive.works.map(\.id)).count == archive.works.count,
              Set(archive.works.map(\.identity)).count == archive.works.count
        else { throw JournalError.invalidBackup }
        return try transaction {
            let old = try snapshot()
            var entries: [UUID: JournalEntry] = [:]
            var works: [UUID: LibraryItem] = [:]
            for row in old.entries { entries[row.id] = row }
            for row in old.works { works[row.id] = row }
            let keys = Set(old.works.map(\.identity))
            var e = 0, w = 0
            for row in archive.entries {
                if let match = entries[row.id] {
                    guard row == match else { throw JournalError.conflict }
                } else {
                    if !preview { try save(row) }
                    e += 1
                }
            }
            for item in archive.works {
                try item.validate()
                if let match = works[item.id] {
                    guard item == match else { throw JournalError.conflict }
                } else {
                    guard !keys.contains(item.identity) else { throw JournalError.conflict }
                    if !preview { try save(item) }
                    w += 1
                }
            }
            return RestoreSummary(entries: e, works: w, unchanged: archive.entries.count + archive.works.count - e - w)
        }
    }
}
