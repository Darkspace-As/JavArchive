import SwiftUI
import Foundation
import PrivateJournalCore

@main
@MainActor
struct JournalApp: App {
    @StateObject private var model = JournalModel()
    @StateObject private var connection = Connection()

    var body: some Scene {
        WindowGroup {
            Group {
                if let account = connection.current {
                    ServerTabs(account: account).id(account.id)
                } else {
                    LocalTabs(model: model).task { model.openIfNeeded() }
                }
            }
            .environmentObject(connection)
            .tint(.archiveRose)
            .modifier(PrivacyScreen())
        }
    }
}

struct PrivacyScreen: ViewModifier {
    @Environment(\.scenePhase) private var phase

    func body(content: Content) -> some View {
        content.overlay {
            if phase != .active {
                Rectangle().fill(.background).ignoresSafeArea()
                    .overlay { Image(systemName: "lock.shield").font(.largeTitle).foregroundStyle(.secondary) }
                    .accessibilityLabel("隐私遮罩")
            }
        }
    }
}

@MainActor
final class JournalModel: ObservableObject {
    @Published private(set) var entries: [JournalEntry] = []
    @Published private(set) var page = 0
    @Published private(set) var hasNext = false
    @Published private(set) var ready = false
    @Published private(set) var failure = false
    @Published private(set) var items: [PrivateJournalCore.LibraryItem] = []

    private(set) var databaseURL: URL?

    func complete(_ row: PrivateJournalCore.LibraryItem) throws -> PrivateJournalCore.LibraryItem {
        if row.deferredCover != true { return row }
        guard let full = try store?.work(id: row.id) else { throw JournalError.database }
        return full
    }

    func save(_ item: PrivateJournalCore.LibraryItem) throws {
        guard let store else { throw JournalError.database }
        try store.save(item)
        var index = item
        if index.cover != nil { index.deferredCover = true; index.cover = nil }
        items.removeAll { $0.id == item.id }
        items.insert(index, at: 0)
    }

    private var store: JournalStore?
    private let size = 50

    func openIfNeeded() {
        if store != nil { return }
        do {
            let manager = FileManager.default
            var folder = try manager.url(for: .applicationSupportDirectory, in: .userDomainMask,
                                         appropriateFor: nil, create: true)
                .appendingPathComponent("PrivateJournal", isDirectory: true)
            try manager.createDirectory(at: folder, withIntermediateDirectories: true,
                                        attributes: [.protectionKey: FileProtectionType.completeUntilFirstUserAuthentication])
            var values = URLResourceValues()
            values.isExcludedFromBackup = true
            try folder.setResourceValues(values)
            let url = folder.appendingPathComponent("journal.sqlite")
            let candidate = try JournalStore(url: url)
            try manager.setAttributes([.protectionKey: FileProtectionType.completeUntilFirstUserAuthentication],
                                      ofItemAtPath: url.path)
            store = candidate
            databaseURL = url
            ready = true
            reload(page: 0)
        } catch {
            failure = true
            ready = false
        }
    }

    func reload(page requested: Int) {
        guard let store, requested >= 0 else { return }
        do {
            items = try store.library(includeCovers: false)
            let rows = try store.entries(limit: size + 1, offset: requested * size)
            entries = Array(rows.prefix(size))
            hasNext = rows.count > size
            page = requested
            failure = false
        } catch {
            entries = []; hasNext = false; failure = true
        }
    }

    func save(_ entry: JournalEntry) throws {
        guard let store else { throw JournalError.database }
        try store.save(entry)
        reload(page: 0)
    }

    func delete(_ entry: JournalEntry) {
        do {
            guard let store else { throw JournalError.database }
            try store.delete(id: entry.id)
            reload(page: 0)
        } catch { failure = true }
    }
}
