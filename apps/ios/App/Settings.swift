import SwiftUI
import PrivateJournalCore

struct Account: Identifiable {
    let id = UUID()
    let username: String
    let address: String
    let api: ArchiveAPI
}

@MainActor
final class Connection: ObservableObject {
    @Published private(set) var current: Account?
    @Published var busy = false
    @Published var message = ""

    func login(_ address: String, _ username: String, _ password: String) async {
        guard !busy, current == nil else { return }
        busy = true
        defer { busy = false }
        do {
            let api = try ArchiveAPI(address: address)
            let name = try await api.login(username: username, password: password)
            UserDefaults.standard.set(address, forKey: "archiveServer")
            message = ""
            current = Account(username: name, address: address, api: api)
        } catch { message = error.localizedDescription }
    }

    func logout() async {
        guard let current, !busy else { return }
        busy = true
        defer { busy = false; self.current = nil }
        do { try await current.api.logout(); message = "" }
        catch { message = "本机已断开。未确认服务器撤销，请联网后在 Web 中撤销会话。" }
    }
}

struct AccountView: View {
    @EnvironmentObject private var connection: Connection
    @State private var address = UserDefaults.standard.string(forKey: "archiveServer") ?? ""
    @State private var username = "admin"
    @State private var password = ""
    @State private var checking = false
    @State private var report = ""
    @State private var status: GatewayStatus?

    private func inspect() async {
        guard !checking else { return }
        checking = true
        report = ""
        status = nil
        defer { checking = false }
        do {
            if let account = connection.current {
                status = try await account.api.serviceStatus()
                report = "上次检查 · " + Date().formatted()
            } else {
                let api = try ArchiveAPI(address: address)
                let version = try await api.checkGateway()
                report = "HTTPS 可达 · 数据库已连接 · " + version
            }
        } catch { report = error.localizedDescription }
    }

    private func heartbeat(_ key: String) -> String {
        guard let service = status?.services[key], let age = service.age_seconds else { return "暂无心跳" }
        return (service.status == "recent" ? "正常" : "延迟") + " · " + age.formatted(.number.precision(.fractionLength(0))) + " 秒前"
    }

    var body: some View {
        Form {
            Section("JavArchive 私有服务器") {
                if let account = connection.current {
                    LabeledContent("当前账号", value: account.username)
                    Text(account.address)
                    if let status {
                        LabeledContent("数据库", value: status.database == "connected" ? "已连接" : "未连接")
                        LabeledContent("安全 Cookie", value: status.secure_cookie ? "已启用" : "未启用")
                        LabeledContent("任务处理", value: heartbeat("worker"))
                        LabeledContent("计划任务", value: heartbeat("scheduler"))
                    }
                    Button("刷新服务状态") { Task { await inspect() } }
                    Button("退出并返回本机", role: .destructive) { Task { await connection.logout() } }
                } else {
                    TextField("https://archive.example.org", text: $address).keyboardType(.URL)
                        .autocorrectionDisabled().textInputAutocapitalization(.never)
                        .onChange(of: address) { _, _ in report = "" }
                    Button("检查连接（不发送账号密码）") { Task { await inspect() } }
                        .disabled(address.isEmpty)
                    TextField("账号", text: $username).textContentType(.username)
                        .autocorrectionDisabled().textInputAutocapitalization(.never)
                    SecureField("密码", text: $password).textContentType(.password)
                    Button("登录服务器") {
                        let secret = password
                        password = ""
                        Task { await connection.login(address, username, secret) }
                    }.disabled(address.isEmpty || username.isEmpty || password.isEmpty)
                    Text("只填写你管理的 HTTPS 主机。登录后单独使用服务器资料库，本机作品和日记不会上传。关闭应用后需重新登录。")
                        .font(.footnote).foregroundStyle(.secondary)
                }
                if connection.busy || checking { ProgressView() }
                if !report.isEmpty { Text(report).font(.footnote) }
                if !connection.message.isEmpty { Text(connection.message).foregroundStyle(.red) }
            }.disabled(connection.busy || checking)
            Section("JavDB") {
                LabeledContent("资料接口", value: "待确认授权")
                LabeledContent("第三方账号登录", value: "未接通")
                Link("在浏览器中打开 JavDB 登录", destination: URL(string: "https://javdb.com/")!)
                Text("登录、退出请在网站内完成。应用无法读取网站会话，请勿将网站密码填入上方。")
                    .font(.footnote).foregroundStyle(.secondary)
            }
        }.navigationTitle("账号与来源")
            .task { if connection.current != nil { await inspect() } }
    }
}

struct SettingsView: View {
    var model: JournalModel?
    @EnvironmentObject private var connection: Connection
    @AppStorage("hideCovers") private var hideCovers = false

    var body: some View {
        Form {
            Section("账号") {
                NavigationLink { AccountView() } label: {
                    LabeledContent("服务器与 JavDB", value: connection.current?.username ?? "本机模式")
                }
                if !connection.message.isEmpty { Text(connection.message).foregroundStyle(.secondary) }
            }
            Section("数据与隐私") {
                if let model {
                    NavigationLink("存储与备份") { BackupView(model: model) }
                } else {
                    Text("资料与记录写入 PostgreSQL。备份由服务器管理员执行；断网时未提交的更改不会自动上传。")
                }
                Toggle("隐藏封面", isOn: $hideCovers)
                Label("切到后台时遮挡内容", systemImage: "lock.shield")
            }
            Section("关于") {
                LabeledContent("JavArchive", value: "0.3 · 开发候选")
                Link("TVmaze 资料许可 · CC BY-SA", destination: URL(string: "https://www.tvmaze.com/api")!)
            }
        }.navigationTitle("设置")
    }
}

struct ServerTabs: View {
    let account: Account

    var body: some View {
        TabView {
            NavigationStack { ServerLibrary(api: account.api) }
                .tabItem { Label("资料库", systemImage: "books.vertical") }
            NavigationStack { OnlineSearch(api: account.api) }
                .tabItem { Label("在线", systemImage: "globe") }
            NavigationStack { JobList(api: account.api) }
                .tabItem { Label("同步", systemImage: "arrow.triangle.2.circlepath") }
            NavigationStack { SettingsView(model: nil) }
                .tabItem { Label("设置", systemImage: "gearshape") }
        }
        .archiveTabs()
    }
}
