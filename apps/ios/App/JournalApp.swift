import SwiftUI
import Foundation
import PrivateJournalCore

@main
@MainActor
struct JournalApp: App {
    @StateObject private var model = JournalModel()
    @Environment(\.scenePhase) private var phase

    var body: some Scene {
        WindowGroup {
            TabView {
                JournalHome(model: model)
                    .tabItem { Label("日记", systemImage: "book.closed") }
                NavigationStack {
                    Form {
                        Section("隐私与存储") {
                            NavigationLink("存储与备份") { BackupView(model: model) }
                        }
                        Section("关于") {
                            LabeledContent("版本", value: "0.1.0 · 开发候选")
                        }
                    }
                    .navigationTitle("设置")
                }
                .tabItem { Label("设置", systemImage: "gearshape") }
            }
            .overlay {
                if phase != .active {
                    Rectangle().fill(.background).ignoresSafeArea()
                        .overlay { Image(systemName: "lock.shield").font(.largeTitle).foregroundStyle(.secondary) }
                        .accessibilityLabel("隐私遮罩")
                }
            }
            .task { model.openIfNeeded() }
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
    @Published private(set) var items: [LibraryItem] = []

    func exportBackup() throws -> Data {
        guard let store else { throw JournalError.database }
        return try store.exportBackup()
    }

    func restore(_ data: Data, preview: Bool) throws -> RestoreSummary {
        guard let store else { throw JournalError.database }
        let result = try store.restore(data, preview: preview)
        if !preview { reload(page: 0) }
        return result
    }

    func save(_ item: LibraryItem) throws {
        guard let store else { throw JournalError.database }
        try store.save(item)
        items = try store.library()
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
            items = try store.library()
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
