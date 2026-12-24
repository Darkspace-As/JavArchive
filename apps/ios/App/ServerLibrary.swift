import SwiftUI
import PrivateJournalCore

struct ServerLibrary: View {
    let api: ArchiveAPI
    var related: [String: String] = [:]
    var title = "资料库"
    @Environment(\.dynamicTypeSize) private var type
    @State private var query = ""
    @State private var submitted = ""
    @State private var shelf = "recent"
    @State private var page = 0
    @State private var rows: [CatalogWork] = []
    @State private var loadedParams: [String: String]?
    @State private var loadedAt: Date?
    @State private var covers: Set<UUID> = []
    @State private var error = ""
    @State private var busy = false
    @State private var refresh = UUID()
    private let tabs = ["recent", "viewed", "rated", "favorite", "planned"]
    private let names = ["最近更新", "足迹", "评分榜", "收藏", "想看"]

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 16) {
                ScrollView(.horizontal, showsIndicators: false) {
                    HStack(spacing: 24) {
                        ForEach(tabs.indices, id: \.self) { i in
                            Button {
                                shelf = tabs[i]
                                page = 0
                                refresh = UUID()
                            } label: {
                                Text(names[i]).font(.headline).frame(minHeight: 44)
                                    .foregroundStyle(shelf == tabs[i] ? Color.archiveRose : Color.secondary)
                                    .overlay(alignment: .bottom) {
                                        if shelf == tabs[i] { Capsule().fill(Color.archiveRose).frame(height: 3) }
                                    }
                            }.accessibilityAddTraits(shelf == tabs[i] ? .isSelected : [])
                        }
                    }
                }
                if busy { ProgressView().frame(maxWidth: .infinity) }
                if !error.isEmpty {
                    Text(error).foregroundStyle(.secondary)
                    if !rows.isEmpty, let loadedAt {
                        Text("当前显示上次读取的结果 · " + loadedAt.formatted()).font(.footnote)
                    }
                    Button("重试") { refresh = UUID() }
                } else if rows.isEmpty && !busy {
                    ContentUnavailableView("没有匹配的作品", systemImage: "books.vertical",
                                           description: Text("试试其他筛选，或前往在线页预览并入库。"))
                }
                LazyVGrid(columns: [GridItem(.adaptive(minimum: type.isAccessibilitySize ? 180 : 105),
                                             spacing: 12, alignment: .top)], spacing: 18) {
                    ForEach(rows) { work in
                        NavigationLink {
                            ServerDetail(api: api, work: work)
                        } label: {
                            VStack(alignment: .leading) {
                                ServerPoster(api: api, work: work, hasCover: covers.contains(work.id))
                                if let date = work.release_date { Text(date).font(.caption).foregroundStyle(.secondary) }
                            }
                        }.buttonStyle(.plain)
                    }
                }
                if page > 0 || rows.count == 24 {
                    HStack {
                        Button("上一页") { page -= 1; refresh = UUID() }.disabled(page == 0)
                        Spacer()
                        Text("第 \(page + 1) 页")
                        Spacer()
                        Button("下一页") { page += 1; refresh = UUID() }.disabled(rows.count < 24)
                    }.disabled(busy)
                }
            }.padding()
        }
        .navigationTitle(title)
        .toolbar { NavigationLink { AccountView() } label: { Label("账号", systemImage: "person.crop.circle") } }
        .searchable(text: $query, prompt: "服务器作品名或编号")
        .onSubmit(of: .search) { submitted = query; page = 0; refresh = UUID() }
        .onChange(of: query) { _, value in
            if value.isEmpty { submitted = ""; page = 0; refresh = UUID() }
        }
        .task(id: refresh) { await load() }
        .refreshable { refresh = UUID() }
    }

    private func load() async {
        busy = true
        error = ""
        defer { if !Task.isCancelled { busy = false } }
        do {
            var params = related
            params["shelf"] = shelf
            params["q"] = submitted
            params["offset"] = String(page * 24)
            params["limit"] = "24"
            if params != loadedParams { rows = []; covers = []; loadedAt = nil }
            let found = try await api.request([CatalogWork].self, "works", query: params)
            try Task.checkCancellation()
            rows = found
            loadedParams = params
            loadedAt = Date()
            covers = []
            if !found.isEmpty {
                let ids = found.map { $0.id.uuidString }.joined(separator: ",")
                let available = try await api.request([UUID].self, "enrichment/cover-index", query: ["ids": ids])
                try Task.checkCancellation()
                covers = Set(available)
            }
        } catch {
            guard !Task.isCancelled else { return }
            self.error = error.localizedDescription
            let code = error as? ServerError
            if code != .offline && code != .network { rows = []; covers = []; loadedAt = nil }
        }
    }
}

struct ServerPoster: View {
    let api: ArchiveAPI
    let work: CatalogWork
    var hasCover = true
    @State private var cover: Data?
    @AppStorage("hideCovers") private var hidden = false

    var body: some View {
        Poster(title: work.title, code: work.namespace + " · " + work.identifier, cover: cover)
            .task(id: hasCover && !hidden) {
                guard hasCover && !hidden else { cover = nil; return }
                cover = try? await api.cover(work.id)
            }
    }
}

private struct Ref: Decodable, Sendable, Identifiable {
    let id: UUID
    let name: String
}

private struct RelatedLink: View {
    let api: ArchiveAPI
    let kind: String
    let id: UUID
    @State private var name: String?

    var body: some View {
        NavigationLink {
            ServerLibrary(api: api, related: ["ref_kind": kind, "ref_id": id.uuidString], title: name ?? "关联作品")
        } label: { Text(name ?? "查看关联作品") }
            .task { name = try? await api.request(Ref.self, "references/\(kind)/\(id)").name }
    }
}

struct ServerDetail: View {
    let api: ArchiveAPI
    let work: CatalogWork
    @State private var personal: PersonalRecord?
    @State private var baseline: PersonalRecord?
    @State private var busy = false
    @State private var error = ""
    @State private var message = ""
    @State private var conflict: PersonalRecord?
    @State private var offerReload = false

    var body: some View {
        Form {
            Section {
                ServerPoster(api: api, work: work).frame(maxWidth: 250).frame(maxWidth: .infinity)
                if let date = work.release_date { LabeledContent("发行日期", value: date) }
                if let duration = work.duration_minutes { LabeledContent("时长", value: "\(duration) 分钟") }
                if let summary = work.description { Text(summary).textSelection(.enabled) }
                LabeledContent("更新", value: String(work.updated_at.prefix(16)).replacingOccurrences(of: "T", with: " "))
                if work.namespace == "tvmaze" {
                    TVCredit(identifier: work.identifier)
                    NavigationLink("从 TVmaze 更新") { OnlineSearch(api: api, initial: work.identifier) }
                } else { LabeledContent("来源", value: work.source_reference ?? work.namespace) }
            }
            if let p = Binding($personal) {
                Section("私人记录") {
                    Toggle("收藏", isOn: p.favorite)
                    RatingPicker(rating: p.rating)
                    Picker("观看状态", selection: p.watch_status) {
                        Text("未设置").tag("untracked")
                        Text("想看").tag("planned")
                        Text("正在看").tag("watching")
                        Text("看过").tag("watched")
                        Text("搁置").tag("dropped")
                    }
                    TextField("私人笔记", text: Binding(get: { p.wrappedValue.note ?? "" },
                                                      set: { p.wrappedValue.note = $0 }), axis: .vertical)
                        .lineLimit(3...12)
                    Button("保存个人记录") { Task { await save() } }.buttonStyle(.borderedProminent)
                    if !message.isEmpty { Text(message).foregroundStyle(.secondary) }
                }.disabled(busy)
            }
            if !error.isEmpty {
                Section {
                    Text(error).foregroundStyle(.red)
                    if let conflict {
                        Text("服务器版本 · \(conflict.favorite ? "已收藏" : "未收藏") · \(conflict.rating ?? 0) 分")
                        Text(conflict.note ?? "无笔记").textSelection(.enabled)
                        Button("放弃草稿并读取服务器版本", role: .destructive) { offerReload = true }
                    } else { Button("重新读取个人记录") { Task { await load() } }.disabled(busy) }
                }
            }
            Section {
                NavigationLink("观看记录") { ViewingList(api: api, id: work.id) }
                NavigationLink("加入清单") { Memberships(api: api, id: work.id) }
            }
            Section("关联资料") {
                if let id = work.studio_id { RelatedLink(api: api, kind: "studios", id: id) }
                if let id = work.series_id { RelatedLink(api: api, kind: "series", id: id) }
                if let id = work.publisher_id { RelatedLink(api: api, kind: "publishers", id: id) }
                ForEach(work.people_ids, id: \.self) { RelatedLink(api: api, kind: "people", id: $0) }
                ForEach(work.tag_ids, id: \.self) { RelatedLink(api: api, kind: "tags", id: $0) }
            }
        }
        .navigationTitle(work.identifier).navigationBarTitleDisplayMode(.inline)
        .task { if personal == nil { await load() } }
        .refreshable { await load() }
        .toolbar {
            Button { Task { await load() } } label: { Label("刷新个人记录", systemImage: "arrow.clockwise") }
                .disabled(busy)
        }
        .onChange(of: personal) { old, new in
            if old?.revision == new?.revision && old != new { message = "" }
        }
        .confirmationDialog("确认丢弃未保存的草稿？", isPresented: $offerReload) {
            Button("使用服务器版本", role: .destructive) { personal = conflict; baseline = conflict; conflict = nil; error = ""; message = "" }
        }
    }

    private func load() async {
        guard !busy else { return }
        busy = true
        message = ""
        conflict = nil
        defer { busy = false }
        do {
            let server = try await api.personal(work.id)
            error = ""
            switch PersonalRefresh.decide(base: baseline, draft: personal, server: server) {
            case .useServer:
                baseline = server
                personal = server
                message = "已读取最新记录"
            case .keepDraft: message = "服务器记录未变，当前草稿尚未保存。"
            case .conflict:
                conflict = server
                error = "其他设备已修改，草稿仍保留。"
            }
        } catch { self.error = error.localizedDescription }
    }

    private func save() async {
        guard let original = personal, !busy else { return }
        busy = true
        message = ""
        defer { busy = false }
        do {
            personal = try await api.personal(work.id, save: original)
            baseline = personal
            error = ""
            message = "已保存"
            conflict = nil
        } catch ServerError.conflict {
            conflict = try? await api.personal(work.id)
            error = "记录已在别处修改，草稿仍保留，请核对。"
        } catch { self.error = error.localizedDescription }
    }
}
