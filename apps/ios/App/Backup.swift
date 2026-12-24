import SwiftUI
import UniformTypeIdentifiers
import PrivateJournalCore

private struct BackupDocument: FileDocument {
    static var readableContentTypes: [UTType] { [.json] }
    let data: Data
    init(data: Data) { self.data = data }
    init(configuration: ReadConfiguration) throws {
        guard let data = configuration.file.regularFileContents else { throw JournalError.invalidBackup }
        self.data = data
    }
    func fileWrapper(configuration: WriteConfiguration) throws -> FileWrapper {
        FileWrapper(regularFileWithContents: data)
    }
}

struct BackupView: View {
    @ObservedObject var model: JournalModel
    @State private var document: BackupDocument?
    @State private var exporting = false
    @State private var importing = false
    @State private var pending: Data?
    @State private var preview = ""
    @State private var message = ""

    var body: some View {
        Form {
            Section("本机 SQLite") {
                LabeledContent("作品", value: "\(model.items.count)")
                Text("备份包含本机作品、清单和日记。文件是明文 JSON，请存入受保护的位置。服务器数据需单独备份。")
                Button("导出完整备份") {
                    do {
                        document = try BackupDocument(data: model.exportBackup())
                        exporting = true
                    } catch { message = "导出失败，请检查数据库及 32 MB 文件上限。" }
                }
                Button("选择备份并预览") { importing = true }
            }.disabled(!model.ready || model.failure)
            Text("相同内容会跳过。若编号或记录冲突，整次恢复都会取消。系统备份不包含本机资料库。")
                .font(.footnote).foregroundStyle(.secondary)
            if !message.isEmpty { Text(message) }
        }
        .navigationTitle("存储与备份")
        .fileExporter(isPresented: $exporting, document: document, contentType: .json,
                      defaultFilename: "JavArchive-\(Int(Date().timeIntervalSince1970))") { result in
            document = nil
            switch result {
            case .success: message = "已导出，请在安全位置保存。"
            case .failure: message = "未能保存文件。"
            }
        }
        .fileImporter(isPresented: $importing, allowedContentTypes: [.json]) { result in
            do {
                let url = try result.get()
                let scoped = url.startAccessingSecurityScopedResource()
                defer { if scoped { url.stopAccessingSecurityScopedResource() } }
                let file = try FileHandle(forReadingFrom: url)
                defer { try? file.close() }
                guard let data = try file.read(upToCount: JournalStore.backupLimit + 1),
                      try file.read(upToCount: 1) == nil else { throw JournalError.invalidBackup }
                let summary = try model.restore(data, preview: true)
                preview = "新增 \(summary.works) 部作品、\(summary.entries) 条日记，跳过 \(summary.unchanged) 条。"
                pending = data
            } catch JournalError.conflict { message = "与本机内容冲突，未写入任何资料。" }
            catch { message = "文件无效、超过 32 MB 或不可读。" }
        }
        .alert("确认恢复？", isPresented: Binding(get: { pending != nil }, set: { if !$0 { pending = nil } }),
               presenting: pending) { data in
            Button("恢复") {
                do {
                    _ = try model.restore(data, preview: false)
                    message = "已恢复。" + preview
                } catch { message = "恢复失败，未合并任何内容。" }
            }
            Button("取消", role: .cancel) {}
        } message: { _ in Text(preview) }
    }
}
