import SwiftUI
import UniformTypeIdentifiers
import PrivateJournalCore

private struct ExportFile: Identifiable {
    let url: URL
    var id: URL { url }
}

// Hand the Files picker an encrypted file URL, without making an in-memory copy.
private struct ExportPicker: UIViewControllerRepresentable {
    let file: URL
    let finished: (Bool) -> Void

    final class Coordinator: NSObject, UIDocumentPickerDelegate {
        let finished: (Bool) -> Void
        init(_ finished: @escaping (Bool) -> Void) { self.finished = finished }
        func documentPickerWasCancelled(_ controller: UIDocumentPickerViewController) { finished(false) }
        func documentPicker(_ controller: UIDocumentPickerViewController, didPickDocumentsAt urls: [URL]) {
            finished(!urls.isEmpty)
        }
    }

    func makeCoordinator() -> Coordinator { Coordinator(finished) }
    func makeUIViewController(context: Context) -> UIDocumentPickerViewController {
        let picker = UIDocumentPickerViewController(forExporting: [file], asCopy: true)
        picker.delegate = context.coordinator
        return picker
    }
    func updateUIViewController(_ controller: UIDocumentPickerViewController, context: Context) {}
}

private struct PendingRestore {
    let url: URL
    let password: String
    let preview: ImportPreview
}

struct BackupView: View {
    @ObservedObject var model: JournalModel
    @State private var password = ""
    @State private var confirmation = ""
    @State private var legacy = false
    @State private var importing = false
    @State private var busy = false
    @State private var message = ""
    @State private var export: ExportFile?
    @State private var temporary: URL?
    @State private var pending: PendingRestore?

    var body: some View {
        Form {
            Section("本机 SQLite") {
                LabeledContent("作品", value: "\(model.items.count)")
                Text("包括作品、封面、清单、个人记录和日记。服务器需单独备份。")
                Toggle("导入旧版明文 JSON", isOn: $legacy)
                    .onChange(of: legacy) { _, _ in clearFields() }
            }
            if !legacy {
                Section("加密备份") {
                    SecureField("备份口令，至少 12 个字符", text: $password)
                    SecureField("导出时再次输入", text: $confirmation)
                    Button("导出加密文件") { beginExport() }
                        .disabled(password.count < 12 || password != confirmation)
                    Text("请将口令另存于密码管理器。忘记口令无法恢复。加密文件最多 256 MiB。")
                        .font(.footnote).foregroundStyle(.secondary)
                }
            }
            Section("从文件恢复") {
                Button("选择备份并预览") { importing = true }
                    .disabled(!legacy && password.count < 12)
                Text(legacy ? "仅选择可信的旧版 JSON，最大 32 MiB。" : "输入备份口令即可预览，无需重复输入。")
                Text("相同内容跳过。编号、内容冲突或文件损坏会取消整次恢复。")
            }
            if busy { ProgressView("正在处理，请稍候") }
            if !message.isEmpty { Text(message).accessibilityIdentifier("backup.status") }
        }
        .disabled(busy || !model.ready || model.failure)
        .navigationTitle("存储与备份")
        .navigationBarBackButtonHidden(busy)
        .sheet(item: $export, onDismiss: removeTemporary) { file in
            ExportPicker(file: file.url) { saved in
                message = saved ? "已导出加密备份。建议在独立安装验证恢复。" : "已取消导出。"
                export = nil
            }.interactiveDismissDisabled()
        }
        .fileImporter(isPresented: $importing, allowedContentTypes: legacy ? [.json] : [.data]) { result in
            switch result {
            case .success(let url): read(url, pass: legacy ? "" : password)
            case .failure: clearFields(); message = "未选择或无法打开文件。"
            }
        }
        .alert("确认恢复？", isPresented: Binding(get: { pending != nil }, set: { if !$0 { pending = nil } }),
               presenting: pending) { choice in
            Button("恢复") { read(choice.url, pass: choice.password, receipt: choice.preview) }
            Button("取消", role: .cancel) { message = "已取消，未写入资料。" }
        } message: { choice in
            let summary = choice.preview.summary
            Text("新增 \(summary.works) 部作品、\(summary.entries) 条日记，跳过 \(summary.unchanged) 条。")
        }
    }

    private func clearFields() { password = ""; confirmation = "" }

    private func removeTemporary() {
        if let temporary { try? FileManager.default.removeItem(at: temporary) }
        temporary = nil
    }

    private func beginExport() {
        guard !busy, let db = model.databaseURL else { return }
        let pass = password
        clearFields()
        let file = FileManager.default.temporaryDirectory
            .appendingPathComponent("JavArchive-" + UUID().uuidString + ".jab")
        busy = true
        message = ""
        Task { @MainActor in
            defer { busy = false }
            do {
                try await Task.detached(priority: .userInitiated) {
                    try JournalStore(url: db, existingOnly: true).exportEncrypted(to: file, password: pass)
                }.value
                temporary = file
                export = ExportFile(url: file)
            } catch { message = "导出失败。请检查磁盘空间、口令及 256 MiB 上限。" }
        }
    }

    private func read(_ url: URL, pass: String, receipt: ImportPreview? = nil) {
        guard !busy, let db = model.databaseURL else { return }
        busy = true
        message = ""
        clearFields()
        Task { @MainActor in
            defer { busy = false }
            do {
                let result = try await Task.detached(priority: .userInitiated) {
                    let scoped = url.startAccessingSecurityScopedResource()
                    defer { if scoped { url.stopAccessingSecurityScopedResource() } }
                    return try JournalStore(url: db, existingOnly: true)
                        .importFile(url, password: pass, confirming: receipt)
                }.value
                if receipt == nil {
                    pending = PendingRestore(url: url, password: pass, preview: result)
                } else {
                    model.reload(page: 0)
                    message = "已恢复 \(result.summary.works) 部作品、\(result.summary.entries) 条日记。"
                }
            } catch JournalError.conflict { message = "与本机资料冲突，未合并任何内容。" }
            catch { message = "口令不符、文件变动、无效或无法读取。未写入资料。" }
        }
    }
}
