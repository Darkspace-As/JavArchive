import Foundation
#if canImport(FoundationNetworking)
import FoundationNetworking
#endif

public enum ServerError: Error, Equatable, LocalizedError {
    case address, expired, forbidden, conflict, limited, offline, network, certificate, unavailable, invalid, missing, rejected
    public var errorDescription: String? {
        switch self {
        case .address: return "请填写可信的 HTTPS 服务器地址，不能含路径、账号或查询参数。"
        case .expired: return "登录失败或会话已过期，请重新登录。"
        case .forbidden: return "账号权限不足。"
        case .conflict: return "记录已变更或已有任务，请刷新后核对。"
        case .limited: return "请求过于频繁，请等待来源间隔后重试。"
        case .offline: return "当前离线，请联网后重试。"
        case .network: return "无法连接服务。请检查私网、域名、端口和证书。"
        case .certificate: return "无法验证 HTTPS 证书。请检查域名、有效期和设备信任。"
        case .unavailable: return "服务未就绪，请检查 API 与数据库。"
        case .invalid: return "服务器返回格式不兼容。"
        case .missing: return "找不到资源，请检查配置。"
        case .rejected: return "请求未被接受，请核对输入和来源配置。"
        }
    }
}

private final class NoRedirect: NSObject, URLSessionTaskDelegate {
    func urlSession(_ session: URLSession, task: URLSessionTask,
                    willPerformHTTPRedirection response: HTTPURLResponse, newRequest request: URLRequest,
                    completionHandler: @escaping (URLRequest?) -> Void) {
        completionHandler(nil)
    }
}

/// One instance per login. No disk cache, credential storage, shared cookies or cross-host redirects.
public actor ArchiveAPI {
    private let origin: URL
    private var cookie: String?
    private let session: URLSession
    private var closed = false

    public init(address: String) throws {
        guard let u = URLComponents(string: address), u.scheme == "https",
              let host = u.host, !host.isEmpty, u.user == nil, u.password == nil,
              u.query == nil, u.fragment == nil, u.path.isEmpty || u.path == "/",
              let url = u.url else { throw ServerError.address }
        origin = url
        let config = URLSessionConfiguration.ephemeral
        config.httpCookieStorage = nil
        config.httpShouldSetCookies = false
        config.urlCredentialStorage = nil
        config.urlCache = nil
        config.timeoutIntervalForRequest = 22
        config.timeoutIntervalForResource = 30
        session = URLSession(configuration: config, delegate: NoRedirect(), delegateQueue: nil)
    }

    deinit { session.invalidateAndCancel() }

    public static func status(_ code: Int) throws {
        switch code {
        case 200..<300: return
        case 401: throw ServerError.expired
        case 403: throw ServerError.forbidden
        case 404: throw ServerError.missing
        case 409: throw ServerError.conflict
        case 429: throw ServerError.limited
        case 500...599: throw ServerError.network
        default: throw ServerError.rejected
        }
    }

    private func send(_ path: String, _ method: String, _ query: [String: String], _ body: Data?,
                      login: Bool = false) async throws -> Data {
        let probe = method == "GET" && path == "health"
        guard !closed, login || probe || cookie != nil else { throw ServerError.expired }
        guard !path.contains(".."), !path.contains("%"), !path.contains("\\"),
              var url = URLComponents(url: origin, resolvingAgainstBaseURL: false) else { throw ServerError.address }
        url.path = "/api/v1/" + path
        if !query.isEmpty { url.queryItems = query.map { URLQueryItem(name: $0.key, value: $0.value) } }
        guard let target = url.url else { throw ServerError.address }
        var request = URLRequest(url: target)
        request.httpMethod = method
        request.httpBody = body
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        if !probe, let cookie { request.setValue(cookie, forHTTPHeaderField: "Cookie") }
        do {
            let (data, raw) = try await session.data(for: request)
            try Task.checkCancellation()
            guard !closed, let response = raw as? HTTPURLResponse else { throw ServerError.expired }
            if probe && response.statusCode == 503 { throw ServerError.unavailable }
            if response.statusCode == 401 && !probe { cookie = nil }
            try Self.status(response.statusCode)
            if login {
                guard let header = response.value(forHTTPHeaderField: "Set-Cookie"),
                      let value = HTTPCookie.cookies(withResponseHeaderFields: ["Set-Cookie": header],
                                                     for: target).first(where: { $0.name == "javarchive_session" }),
                      value.isSecure, !value.value.isEmpty else { throw ServerError.invalid }
                cookie = value.name + "=" + value.value
            }
            return data
        } catch let error as URLError {
            if error.code == .cancelled { throw CancellationError() }
            switch error.code {
            case .notConnectedToInternet: throw ServerError.offline
            case .serverCertificateHasBadDate, .serverCertificateUntrusted, .serverCertificateHasUnknownRoot,
                 .serverCertificateNotYetValid, .clientCertificateRejected, .clientCertificateRequired:
                throw ServerError.certificate
            default: throw ServerError.network
            }
        }
    }

    public func checkGateway() async throws -> String {
        struct Health: Decodable, Sendable {
            let status, database, version: String
        }
        let health = try await request(Health.self, "health")
        guard health.status == "ok", health.database == "connected" else { throw ServerError.unavailable }
        return health.version
    }

    public func serviceStatus() async throws -> GatewayStatus {
        try await request(GatewayStatus.self, "system/status")
    }

    public func login(username: String, password: String) async throws -> String {
        guard cookie == nil else { throw ServerError.conflict }
        let body = try JSONEncoder().encode(["username": username, "password": password])
        let data = try await send("auth/login", "POST", [:], body, login: true)
        guard let name = (try? JSONDecoder().decode([String: String].self, from: data))?["username"]
        else { throw ServerError.invalid }
        return name
    }

    public func logout() async throws {
        defer { closed = true; cookie = nil; session.invalidateAndCancel() }
        _ = try await send("auth/logout", "POST", [:], nil)
    }

    public func request<T: Decodable & Sendable>(_ type: T.Type, _ path: String,
                                                 query: [String: String] = [:],
                                                 method: String = "GET", body: Data? = nil) async throws -> T {
        let data = try await send(path, method, query, body)
        guard let value = try? JSONDecoder().decode(type, from: data) else { throw ServerError.invalid }
        return value
    }

    public func cover(_ id: UUID) async throws -> Data {
        try await send("enrichment/covers/" + id.uuidString, "GET", [:], nil)
    }
}

public struct GatewayStatus: Decodable, Sendable {
    public struct Service: Decodable, Sendable {
        public let status: String
        public let age_seconds: Double?
    }
    public let services: [String: Service]
    public let secure_cookie: Bool
    public let database: String
}

public struct CatalogWork: Decodable, Identifiable, Sendable {
    public let id: UUID
    public let namespace, identifier, title, updated_at: String
    public let description, release_date, source_reference: String?
    public let duration_minutes: Int?
    public let people_ids, tag_ids: [UUID]
    public let studio_id, series_id, publisher_id: UUID?
}

public struct PersonalRecord: Codable, Equatable, Sendable {
    public var favorite: Bool
    public var rating: Int?
    public var note: String?
    public var watch_status: String
    public var personal_tags: [String]
    public let revision: UUID?
}

public enum PersonalRefresh: Equatable, Sendable {
    case useServer, keepDraft, conflict

    public static func decide(base: PersonalRecord?, draft: PersonalRecord?, server: PersonalRecord) -> Self {
        guard let draft, draft != base else { return .useServer }
        // A response may have been lost after the server committed the change.
        if draft.favorite == server.favorite && draft.rating == server.rating &&
            draft.note == server.note && draft.watch_status == server.watch_status &&
            draft.personal_tags == server.personal_tags { return .useServer }
        return draft.revision == server.revision ? .keepDraft : .conflict
    }
}

public struct RemoteSource: Decodable, Identifiable, Sendable {
    public let id: UUID
    public let name, plugin_id, mode: String
    public let enabled, authorized: Bool
    public let last_preview_at, last_collection_at, last_status: String?
    public let min_interval_seconds: Int
}

public struct Proposal: Decodable, Identifiable, Sendable {
    public var id: String { namespace + ":" + identifier }
    public let namespace, identifier, title: String
    public let release_date, description: String?
    public let duration_minutes: Int?
}

public struct Proposals: Decodable, Sendable {
    public let works: [Proposal]
}

public struct ImportJob: Decodable, Identifiable, Sendable {
    public let id: UUID
    public let status, source_name, created_at: String
    public let updated, created, skipped, conflicts: Int
    public let finished_at, identifier, error_code: String?
}

public struct Viewing: Codable, Identifiable, Sendable {
    public let id: UUID
    public let viewed_on: String
}

public struct ViewingPage: Decodable, Sendable {
    public let count: Int
    public let items: [Viewing]
}

public extension ArchiveAPI {
    func works(query: String, page: Int) async throws -> [CatalogWork] {
        try await request([CatalogWork].self, "works",
                          query: ["q": query, "limit": "24", "offset": String(page * 24)])
    }

    func personal(_ id: UUID, save: PersonalRecord? = nil) async throws -> PersonalRecord {
        let path = "personal/works/" + id.uuidString
        guard let save else { return try await request(PersonalRecord.self, path) }
        return try await request(PersonalRecord.self, path, method: "PUT", body: JSONEncoder().encode(save))
    }

    func preview(_ source: UUID, query: String) async throws -> [Proposal] {
        let data = try JSONEncoder().encode(["identifier": query])
        return try await request(Proposals.self, "source-profiles/\(source)/preview",
                                 method: "POST", body: data).works
    }

    func enqueue(_ source: UUID, identifier: String) async throws -> ImportJob {
        let data = try JSONEncoder().encode(["source_id": source.uuidString, "identifier": identifier])
        return try await request(ImportJob.self, "tasks", method: "POST", body: data)
    }
}
