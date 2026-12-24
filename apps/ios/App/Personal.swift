import SwiftUI
import PrivateJournalCore

struct ViewingList: View {
    let api: ArchiveAPI
    let id: UUID
    @State private var day = Date()
    @State private var page = 0
    @State private var result: ViewingPage?
    @State private var busy = false
    @State private var retry: UUID?
    @State private var error = ""

    var body: some View {
        Form {
            Section("添加观看") {
                DatePicker("日期", selection: $day, displayedComponents: .date).disabled(retry != nil)
                Button(retry == nil ? "记录一次观看" : "重试同一次记录") {
                    Task { await update(add: true) }
                }
                if retry != nil {
                    Button("取消重试并核对列表") { retry = nil; Task { await update() } }
                }
            }.disabled(busy)
            if !error.isEmpty { Text(error).foregroundStyle(.red) }
            if let result {
                Section("共 \(result.count) 次") {
                    ForEach(result.items) { row in Text(row.viewed_on) }
                    Pager(page: $page, hasNext: (page + 1) * 30 < result.count)
                }.disabled(busy)
            }
        }
        .navigationTitle("观看记录")
        .toolbar { Button("刷新") { Task { await update() } }.disabled(busy) }
        .task(id: page) { await update() }
    }

    private func update(add: Bool = false) async {
        guard !busy else { return }
        busy = true
        defer { busy = false }
        let path = "personal/works/\(id)/viewings"
        do {
            if add {
                let key = retry ?? UUID()
                retry = key
                let body = try JSONEncoder().encode(["viewed_on": dayString(day)])
                _ = try await api.request(Viewing.self, path + "/\(key)", method: "PUT", body: body)
                retry = nil
            }
            error = ""
            result = try await api.request(ViewingPage.self, path, query: ["offset": "\(page * 30)"])
        } catch { self.error = error.localizedDescription }
    }
}

private struct Membership: Decodable, Sendable, Identifiable {
    let id: UUID
    let name: String
    let enabled: Bool?
}

struct Memberships: View {
    let api: ArchiveAPI
    let id: UUID
    @State private var rows: [Membership] = []
    @State private var name = ""
    @State private var busy = false
    @State private var error = ""
    @State private var page = 0

    var body: some View {
        Form {
            Section("新建清单") {
                TextField("清单名称", text: $name)
                Button("创建并加入") { Task { await load(create: true) } }
                    .disabled(name.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
            }
            if !error.isEmpty { Text(error).foregroundStyle(.red) }
            Section("点按加入或移出") {
                ForEach(rows) { row in
                    Button { Task { await load(toggle: row) } } label: {
                        Label(row.name, systemImage: row.enabled == true ? "checkmark.circle.fill" : "circle")
                    }.accessibilityValue(row.enabled == true ? "已加入" : "未加入")
                }
                Pager(page: $page, hasNext: rows.count == 100)
            }
        }
        .disabled(busy)
        .navigationTitle("我的清单")
        .toolbar { Button("刷新") { Task { await load() } }.disabled(busy) }
        .task(id: page) { await load() }
    }

    private func load(toggle: Membership? = nil, create: Bool = false) async {
        guard !busy else { return }
        busy = true
        defer { busy = false }
        do {
            var target = toggle
            if create {
                target = try await api.request(Membership.self, "personal/collections", method: "POST",
                                               body: JSONEncoder().encode(["name": name]))
                name = ""
            }
            if let target {
                _ = try await api.request([String: Bool].self, "personal/collections/\(target.id)/items/\(id)",
                                          method: "PUT", body: JSONEncoder().encode(["enabled": target.enabled != true]))
            }
            rows = try await api.request([Membership].self, "personal/works/\(id)/collections",
                                         query: ["offset": "\(page * 100)"])
            error = ""
        } catch { self.error = error.localizedDescription + " 请刷新核对清单。" }
    }
}
