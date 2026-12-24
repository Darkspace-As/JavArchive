import SwiftUI
import PrivateJournalCore

struct TVCredit: View {
    let identifier: String
    var body: some View {
        Link("TVmaze · CC BY-SA", destination: URL(string: "https://www.tvmaze.com/shows/")!
            .appendingPathComponent(identifier))
    }
}

struct OnlineSearch: View {
    let api: ArchiveAPI
    @State private var query: String
    @State private var source: RemoteSource?
    @State private var results: [Proposal] = []
    @State private var searched = false
    @State private var busy = false
    @State private var error = ""
    @State private var job: ImportJob?
    @State private var chosen: Proposal?

    init(api: ArchiveAPI, initial: String = "") {
        self.api = api
        _query = State(initialValue: initial)
    }

    var body: some View {
        List {
            Section("TVmaze · 查询后选择入库") {
                if let source {
                    TextField("片名、数字 ID 或 ?数字片名", text: $query).submitLabel(.search)
                        .onSubmit { Task { await search(source) } }
                        .onChange(of: query) { _, _ in results = []; searched = false }
                    Button("查询并预览") { Task { await search(source) } }
                        .disabled(query.trimmingCharacters(in: .whitespaces).isEmpty)
                    Text("查询会发送给 TVmaze。每 \(source.min_interval_seconds) 秒可请求一次。")
                        .font(.footnote).foregroundStyle(.secondary)
                    if let last = source.last_collection_at {
                        Text("上次同步 · \(last)").font(.caption).foregroundStyle(.secondary)
                    }
                } else if !busy {
                    Text("未配置可用来源。请在 Web 插件中心和采集中心启用并授权 TVmaze。")
                    Button("检查配置") { Task { await configure() } }
                }
            }.disabled(busy)
            if busy { ProgressView() }
            if !error.isEmpty { Text(error).foregroundStyle(.red) }
            if let job {
                Section("本次任务") {
                    JobRow(job: job)
                    NavigationLink("查看最新状态") { JobList(api: api) }
                }
            }
            if searched && results.isEmpty { Text("没有匹配结果，请调整片名。") }
            ForEach(results) { row in
                Section {
                    Text(row.title).font(.headline)
                    Text([row.identifier, row.release_date, row.duration_minutes.map { "\($0) 分钟" }]
                        .compactMap { $0 }.joined(separator: " · ")).foregroundStyle(.secondary)
                    if let text = row.description { Text(text).font(.subheadline) }
                    TVCredit(identifier: row.identifier)
                    Button("保存或更新到服务器") { chosen = row }.disabled(busy)
                }
            }
        }
        .navigationTitle("在线查询")
        .task { await configure() }
        .alert("确认提交后台任务？", isPresented: Binding(get: { chosen != nil },
            set: { if !$0 { chosen = nil } }), presenting: chosen) { item in
            Button("提交") { Task { await submit(item) } }
            Button("取消", role: .cancel) {}
        } message: { item in Text(item.title + " · " + item.identifier) }
    }

    private func configure() async {
        guard !busy else { return }
        busy = true
        defer { busy = false }
        do {
            var offset = 0
            source = nil
            repeat {
                let chunk = try await api.request([RemoteSource].self, "source-profiles",
                                                  query: ["offset": "\(offset)", "limit": "100"])
                source = chunk.first { $0.plugin_id == "javarchive.tvmaze" && $0.enabled && $0.authorized }
                if chunk.count < 100 { break }
                offset += 100
            } while source == nil
            error = ""
        } catch { self.error = error.localizedDescription }
    }

    private func search(_ source: RemoteSource) async {
        guard !busy, !query.isEmpty else { return }
        busy = true; error = ""; searched = false; results = []
        defer { busy = false }
        do {
            results = try await api.preview(source.id, query: query)
            searched = true
        } catch { self.error = error.localizedDescription }
    }

    private func submit(_ item: Proposal) async {
        guard !busy, let source else { return }
        busy = true; error = ""; job = nil
        defer { busy = false }
        do { job = try await api.enqueue(source.id, identifier: item.identifier) }
        catch { self.error = error.localizedDescription + " 重试前请先查看同步页。" }
    }
}

struct JobRow: View {
    let job: ImportJob
    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            Text(job.source_name + " · " + (job.identifier ?? "批量")).font(.headline)
            Text(["succeeded":"完成", "failed":"失败", "running":"执行中", "pending":"等待执行",
                  "cancelled":"已取消"][job.status] ?? job.status).foregroundStyle(Color.archiveRose)
            if let code = job.error_code { Text(code).foregroundStyle(.secondary) }
            Text("新增 \(job.created) · 更新 \(job.updated) · 跳过 \(job.skipped) · 冲突 \(job.conflicts)")
            Text(job.finished_at ?? job.created_at).font(.caption).foregroundStyle(.secondary)
            if job.conflicts > 0 { Text("请在 Web 审核冲突，个人记录不参与来源合并。") }
        }.font(.subheadline)
    }
}

struct JobList: View {
    let api: ArchiveAPI
    @State private var rows: [ImportJob] = []
    @State private var error = ""
    @State private var page = 0
    @State private var busy = false

    var body: some View {
        List {
            if !error.isEmpty { Text(error).foregroundStyle(.red) }
            if rows.isEmpty && !busy && error.isEmpty { Text("这一页没有任务") }
            ForEach(rows) { row in
                JobRow(job: row)
                if row.status == "failed" {
                    Button("重试该任务") { Task { await load(retry: row.id) } }.disabled(busy)
                }
            }
            Pager(page: $page, hasNext: rows.count == 30).disabled(busy)
        }
        .navigationTitle("同步任务")
        .task(id: page) { await load() }
        .refreshable { await load() }
        .toolbar { Button("刷新") { Task { await load() } }.disabled(busy) }
    }

    private func load(retry: UUID? = nil) async {
        guard !busy else { return }
        busy = true
        defer { busy = false }
        do {
            if let retry { _ = try await api.request(ImportJob.self, "tasks/\(retry)/retry", method: "POST") }
            rows = try await api.request([ImportJob].self, "tasks", query: ["offset": "\(page * 30)"])
            error = ""
        } catch { self.error = error.localizedDescription }
    }
}

struct Pager: View {
    @Binding var page: Int
    let hasNext: Bool
    var body: some View {
        if page != 0 || hasNext {
            HStack {
                Button("上一页") { page -= 1 }.disabled(page == 0)
                Spacer()
                Text("\(page + 1)")
                Spacer()
                Button("下一页") { page += 1 }.disabled(!hasNext)
            }.buttonStyle(.borderless)
        }
    }
}
