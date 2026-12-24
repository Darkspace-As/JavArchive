import Foundation
import Crypto
import _CryptoExtras
import CSQLite

/// Never deserialize a record until its tag and position have been verified.
/// A required end frame authenticates the length, including an empty archive.
private enum Frame: Codable {
    case entry(JournalEntry)
    case item(LibraryItem)
    case end
}

private enum Envelope {
    static let magic = Data("JAR3ENC1".utf8)
    static let maxFrame = 2 * 1024 * 1024
    static let maxRecords = 100_000

    static func key(_ password: String, salt: Data) throws -> SymmetricKey {
        let bytes = Data(password.precomposedStringWithCanonicalMapping.utf8)
        guard password.count >= 12, bytes.count <= 1024, !password.allSatisfy(\.isWhitespace)
        else { throw JournalError.invalidBackup }
        return try KDF.Insecure.PBKDF2.deriveKey(from: bytes, salt: salt, using: .sha256,
                                                outputByteCount: 32, rounds: 600_000)
    }

    static func number(_ value: Int) -> Data {
        withUnsafeBytes(of: UInt32(value).bigEndian) { Data($0) }
    }
}

public struct ImportPreview: Sendable {
    public let summary: RestoreSummary
    fileprivate let fingerprint: Data
}

extension JournalStore {
    public static let encryptedLimit = 256 * 1024 * 1024

    /// Caller owns the new file. Existing documents are never truncated.
    public func exportEncrypted(to url: URL, password: String) throws {
        guard url.isFileURL else { throw JournalError.invalidBackup }
        let salt = SymmetricKey(size: .bits128).withUnsafeBytes { Data($0) }
        let header = Envelope.magic + salt
        let key = try Envelope.key(password, salt: salt)
        try header.write(to: url, options: .withoutOverwriting)
        var done = false
        defer { if !done { try? FileManager.default.removeItem(at: url) } }
        let file = try FileHandle(forWritingTo: url)
        defer { try? file.close() }
        try file.seekToEnd()
        var index = 0, total = header.count
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.withoutEscapingSlashes]
        func emit(_ frame: Frame) throws {
            try Task.checkCancellation()
            guard index <= Envelope.maxRecords else { throw JournalError.invalidBackup }
            let bytes = try encoder.encode(frame)
            guard let sealed = try AES.GCM.seal(bytes, using: key,
                authenticating: header + Envelope.number(index)).combined,
                sealed.count <= Envelope.maxFrame else { throw JournalError.invalidBackup }
            total += 4 + sealed.count
            guard total <= Self.encryptedLimit else { throw JournalError.invalidBackup }
            try file.write(contentsOf: Envelope.number(sealed.count))
            try file.write(contentsOf: sealed)
            index += 1
        }
        try exec("BEGIN")
        do {
            var offset = 0
            while true {
                let batch = try entries(limit: 100, offset: offset)
                for entry in batch { try emit(.entry(entry)) }
                offset += batch.count
                if batch.count < 100 { break }
            }
            try scanWorks { try emit(.item($0)) }
            try emit(.end)
            try exec("COMMIT")
        } catch {
            try? exec("ROLLBACK")
            throw error
        }
        try file.synchronize()
        done = true
    }

    /// Blank passphrase explicitly selects legacy JSON. No fallback after failed authentication.
    /// Without a receipt this method can only preview. Confirmation pins the exact file contents.
    public func importFile(_ url: URL, password: String, confirming receipt: ImportPreview? = nil) throws -> ImportPreview {
        guard url.isFileURL else { throw JournalError.invalidBackup }
        let file = try FileHandle(forReadingFrom: url)
        defer { try? file.close() }
        if password.isEmpty {
            guard let data = try file.read(upToCount: Self.backupLimit + 1),
                  data.count <= Self.backupLimit, try file.read(upToCount: 1) == nil
            else { throw JournalError.invalidBackup }
            let hash = Data(SHA256.hash(data: data))
            if let receipt, receipt.fingerprint != hash { throw JournalError.invalidBackup }
            return try ImportPreview(summary: restore(data, preview: receipt == nil), fingerprint: hash)
        }

        var digest = SHA256()
        var used = 0
        func read(_ count: Int) throws -> Data {
            used += count
            guard used <= Self.encryptedLimit,
                  let data = try file.read(upToCount: count), data.count == count
            else { throw JournalError.invalidBackup }
            digest.update(data: data)
            return data
        }
        let header = try read(Envelope.magic.count + 16)
        guard header.starts(with: Envelope.magic) else { throw JournalError.invalidBackup }
        let key = try Envelope.key(password, salt: Data(header.suffix(16)))
        let decoder = JSONDecoder()
        let writing = receipt != nil
        return try transaction {
            var entries = Set<UUID>(), works = Set<UUID>(), codes = Set<String>()
            var e = 0, w = 0, same = 0
            for index in 0...Envelope.maxRecords {
                try Task.checkCancellation()
                let count = try read(4).reduce(0) { $0 * 256 + Int($1) }
                guard (29...Envelope.maxFrame).contains(count) else { throw JournalError.invalidBackup }
                let box = try AES.GCM.SealedBox(combined: read(count))
                let plain = try AES.GCM.open(box, using: key, authenticating: header + Envelope.number(index))
                switch try decoder.decode(Frame.self, from: plain) {
                case .entry(let entry):
                    guard entries.insert(entry.id).inserted else { throw JournalError.invalidBackup }
                    if let old = try readEntries(id: entry.id).first {
                        guard old == entry else { throw JournalError.conflict }
                        same += 1
                    } else {
                        if writing { try save(entry) }
                        e += 1
                    }
                case .item(let item):
                    try item.validate()
                    guard works.insert(item.id).inserted, codes.insert(item.identity).inserted
                    else { throw JournalError.invalidBackup }
                    if let old = try work(id: item.id) {
                        guard old == item else { throw JournalError.conflict }
                        same += 1
                    } else {
                        try statement("SELECT 1 FROM library WHERE identity=?") { stmt in
                            try bind(item.identity, to: stmt, at: 1)
                            switch sqlite3_step(stmt) {
                            case SQLITE_DONE: break
                            case SQLITE_ROW: throw JournalError.conflict
                            default: throw JournalError.database
                            }
                        }
                        if writing { try save(item) }
                        w += 1
                    }
                case .end:
                    guard try file.read(upToCount: 1) == nil else { throw JournalError.invalidBackup }
                    let hash = Data(digest.finalize())
                    if let receipt, receipt.fingerprint != hash { throw JournalError.invalidBackup }
                    return ImportPreview(summary: RestoreSummary(entries: e, works: w, unchanged: same),
                                         fingerprint: hash)
                }
            }
            throw JournalError.invalidBackup
        }
    }
}
