import SwiftUI
import Foundation
import PrivateJournalCore

private struct EditorRequest: Identifiable {
    let id = UUID()
    let entry: JournalEntry?
}

@MainActor
struct JournalHome: View {
    @ObservedObject var model: JournalModel
    @State private var editor: EditorRequest?
    @State private var removal: JournalEntry?

    var body: some View {
        NavigationStack {
            Group {
                if model.failure {
                    ContentUnavailableView {
                        Label("无法读取日记", systemImage: "exclamationmark.triangle")
                    } description: {
                        Text("未重置数据库。请重试；若仍失败，请保留原文件。")
                    } actions: {
                        Button("重试") {
                            if model.ready { model.reload(page: model.page) }
                            else { model.openIfNeeded() }
                        }
                    }
                } else if !model.ready {
                    ProgressView()
                } else if model.entries.isEmpty {
                    ContentUnavailableView {
                        Label("暂无私人记录", systemImage: "book.closed")
                    } actions: {
                        Button("添加记录") { editor = EditorRequest(entry: nil) }
                            .buttonStyle(.borderedProminent)
                    }
                } else {
                    List {
                        ForEach(model.entries) { entry in
                            Button { editor = EditorRequest(entry: entry) } label: {
                                VStack(alignment: .leading, spacing: 6) {
                                    Text(entry.title).font(.headline).lineLimit(2)
                                    HStack {
                                        Text(entry.date)
                                        if let rating = entry.rating {
                                            Label("\(rating)/10", systemImage: "star")
                                        }
                                    }
                                    .font(.subheadline).foregroundStyle(.secondary)
                                }
                                .padding(.vertical, 4)
                                .foregroundStyle(.primary)
                            }
                            .swipeActions {
                                Button(role: .destructive) { removal = entry } label: {
                                    Label("删除", systemImage: "trash")
                                }
                            }
                        }
                        if model.page > 0 || model.hasNext {
                            HStack {
                                Button("上一页") { model.reload(page: model.page - 1) }
                                    .disabled(model.page == 0)
                                Spacer()
                                Text("\(model.page + 1)").monospacedDigit()
                                Spacer()
                                Button("下一页") { model.reload(page: model.page + 1) }
                                    .disabled(!model.hasNext)
                            }.buttonStyle(.borderless)
                        }
                    }
                }
            }
            .navigationTitle("私人日记")
            .toolbar {
                ToolbarItem(placement: .primaryAction) {
                    Button { editor = EditorRequest(entry: nil) } label: {
                        Label("添加记录", systemImage: "plus")
                    }.disabled(!model.ready || model.failure)
                }
            }
            .sheet(item: $editor) { request in
                EntryEditor(entry: request.entry, save: model.save)
            }
            .confirmationDialog("删除这条记录？", isPresented: Binding(
                get: { removal != nil }, set: { if !$0 { removal = nil } }
            ), titleVisibility: .visible, presenting: removal) { entry in
                Button("删除", role: .destructive) { model.delete(entry); removal = nil }
                Button("取消", role: .cancel) { removal = nil }
            }
        }
    }
}

@MainActor
private struct EntryEditor: View {
    @Environment(\.dismiss) private var dismiss
    @Environment(\.scenePhase) private var phase
    private let id: UUID
    private let save: (JournalEntry) throws -> Void
    @State private var title: String
    @State private var day: String
    @State private var rating: Int
    @State private var note: String
    @State private var error: String?

    init(entry: JournalEntry?, save: @escaping (JournalEntry) throws -> Void) {
        id = entry?.id ?? UUID()
        self.save = save
        let formatter = DateFormatter()
        formatter.calendar = Calendar(identifier: .gregorian)
        formatter.locale = Locale(identifier: "en_US_POSIX")
        formatter.dateFormat = "yyyy-MM-dd"
        _title = State(initialValue: entry?.title ?? "")
        _day = State(initialValue: entry?.date ?? formatter.string(from: Date()))
        _rating = State(initialValue: entry?.rating ?? 0)
        _note = State(initialValue: entry?.note ?? "")
    }

    var body: some View {
        NavigationStack {
            Form {
                Section("基本信息") {
                    TextField("自定义标题", text: $title)
                    TextField("日期（YYYY-MM-DD）", text: $day)
                        .textInputAutocapitalization(.never).autocorrectionDisabled()
                    Picker("个人评分", selection: $rating) {
                        Text("未评分").tag(0)
                        ForEach(1...10, id: \.self) { n in Text("\(n)/10").tag(n) }
                    }
                }
                Section("私人笔记") {
                    TextEditor(text: $note).frame(minHeight: 120)
                }
                if let error { Text(error).foregroundStyle(.red).accessibilityLabel(error) }
            }
            .navigationTitle("编辑记录")
            .toolbar {
                ToolbarItem(placement: .cancellationAction) { Button("取消") { dismiss() } }
                ToolbarItem(placement: .confirmationAction) { Button("保存", action: commit) }
            }
        }
        .overlay {
            if phase != .active {
                Rectangle().fill(.background).ignoresSafeArea()
                    .overlay { Image(systemName: "lock.shield").font(.largeTitle).foregroundStyle(.secondary) }
                    .accessibilityLabel("隐私遮罩")
            }
        }
    }

    private func commit() {
        do {
            let entry = try JournalEntry(id: id, title: title, date: day, rating: rating == 0 ? nil : rating, note: note)
            try save(entry)
            dismiss()
        } catch JournalError.invalidEntry {
            self.error = "请检查标题、日期、评分和笔记长度。"
        } catch {
            self.error = "保存失败，原有记录未被重置。"
        }
    }
}
