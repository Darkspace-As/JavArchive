import SwiftUI
import PhotosUI
import ImageIO
import PrivateJournalCore

extension Color {
    static let archiveRose = Color(uiColor: UIColor { style in
        style.userInterfaceStyle == .dark
            ? UIColor(red: 1, green: 0.61, blue: 0.70, alpha: 1)
            : UIColor(red: 0.61, green: 0.20, blue: 0.32, alpha: 1)
    })
}

enum Shelf: String, CaseIterable, Identifiable {
    case recent = "最近更新", watched = "足迹", rated = "评分榜", favorite = "收藏", planned = "未看"
    var id: String { rawValue }
}

struct LocalTabs: View {
    @ObservedObject var model: JournalModel
    var body: some View {
        TabView {
            LibraryHome(model: model)
                .tabItem { Label("首页", systemImage: "house") }
            JournalHome(model: model)
                .tabItem { Label("日记", systemImage: "book.closed") }
            NavigationStack { SettingsView(model: model) }
                .tabItem { Label("设置", systemImage: "gearshape") }
        }
        .archiveTabs()
    }
}

extension View {
    @ViewBuilder func archiveTabs() -> some View {
        #if compiler(>=6.0)
        if #available(iOS 18, *) { self.tabViewStyle(.sidebarAdaptable) }
        else { self }
        #else
        self
        #endif
    }

    @ViewBuilder func shortcutSurface(selected: Bool) -> some View {
        let shape = RoundedRectangle(cornerRadius: 13)
        #if compiler(>=6.2)
        if #available(iOS 26, *) {
            self.glassEffect(.regular.tint(selected ? Color.archiveRose.opacity(0.18) : nil).interactive(), in: shape)
        } else {
            self.background(selected ? Color.archiveRose.opacity(0.12) : Color(uiColor: .secondarySystemBackground), in: shape)
        }
        #else
        self.background(selected ? Color.archiveRose.opacity(0.12) : Color(uiColor: .secondarySystemBackground), in: shape)
        #endif
    }
}

struct Poster: View {
    let title: String
    let code: String
    var cover: Data?
    var favorite = false
    var rating: Int?
    @AppStorage("hideCovers") private var hidden = false

    var body: some View {
        VStack(alignment: .leading, spacing: 5) {
            RoundedRectangle(cornerRadius: 12)
                .fill(LinearGradient(colors: [.archiveRose.opacity(0.22), .secondary.opacity(0.07)],
                                     startPoint: .topLeading, endPoint: .bottomTrailing))
                .aspectRatio(0.71, contentMode: .fit)
                .overlay {
                    if !hidden, let cover, let image = UIImage(data: cover) {
                        GeometryReader { size in
                            Image(uiImage: image).resizable().scaledToFill()
                                .frame(width: size.size.width, height: size.size.height)
                        }
                    } else {
                        VStack(spacing: 10) {
                            Image(systemName: hidden ? "eye.slash" : "film.stack").font(.title2)
                            Text(code).font(.caption.monospaced().bold()).lineLimit(2)
                        }.padding(6).foregroundStyle(Color.archiveRose)
                    }
                }
                .clipShape(RoundedRectangle(cornerRadius: 12))
                .overlay(alignment: .topTrailing) {
                    if favorite || rating != nil {
                        HStack(spacing: 4) {
                            if favorite { Image(systemName: "heart.fill").accessibilityLabel("已收藏") }
                            if let rating { Label("\(rating)", systemImage: "star.fill") }
                        }.font(.caption.bold()).foregroundStyle(.white).padding(6)
                            .background(.black.opacity(0.7), in: Capsule()).padding(6)
                    }
                }
            Text(title).font(.subheadline.weight(.semibold)).lineLimit(2).foregroundStyle(.primary)
            Text(code).font(.caption.monospaced()).foregroundStyle(Color.archiveRose).lineLimit(1)
        }.accessibilityElement(children: .combine)
    }
}

/// A visible cell owns its thumbnail. The shared index never retains the cover bytes.
private struct LocalPoster: View {
    @ObservedObject var model: JournalModel
    let item: PrivateJournalCore.LibraryItem
    @State private var cover: Data?
    @AppStorage("hideCovers") private var hidden = false

    var body: some View {
        Poster(title: item.title, code: item.code, cover: cover,
               favorite: item.favorite, rating: item.rating)
            .task(id: hidden ? nil : item.modified) {
                cover = nil
                guard !hidden, item.deferredCover == true else { return }
                await Task.yield()
                if !Task.isCancelled { cover = try? model.complete(item).cover }
            }
            .onDisappear { cover = nil }
    }
}

struct LibraryHome: View {
    @ObservedObject var model: JournalModel
    @Environment(\.dynamicTypeSize) private var type
    @State private var query = ""
    @State private var shelf = Shelf.recent
    @State private var list: String?
    @State private var adding = false

    private var results: [PrivateJournalCore.LibraryItem] {
        let rows = model.items.filter { item in
            item.matches(query) && (list.map { item.lists.contains($0) } ?? true)
        }
        switch shelf {
        case .recent: return rows
        case .favorite: return rows.filter(\.favorite)
        case .planned: return rows.filter { $0.watched.isEmpty }
        case .watched:
            return rows.filter { !$0.watched.isEmpty }.sorted { ($0.watched.max() ?? "") > ($1.watched.max() ?? "") }
        case .rated:
            return rows.filter { $0.rating != nil }.sorted { ($0.rating ?? 0) > ($1.rating ?? 0) }
        }
    }

    var body: some View {
        let visible = results
        return NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 18) {
                    ScrollView(.horizontal, showsIndicators: false) {
                        HStack(spacing: 24) {
                            ForEach([Shelf.watched, .recent, .rated]) { tab in
                                Button { shelf = tab; list = nil } label: {
                                    Text(tab.rawValue).font(.headline).frame(minHeight: 44)
                                        .foregroundStyle(shelf == tab ? Color.archiveRose : Color.secondary)
                                        .overlay(alignment: .bottom) {
                                            if shelf == tab { Capsule().fill(Color.archiveRose).frame(height: 3) }
                                        }
                                }.accessibilityAddTraits(shelf == tab ? .isSelected : [])
                            }
                        }
                    }
                    LazyVGrid(columns: [GridItem(.adaptive(minimum: type.isAccessibilitySize ? 140 : 72))]) {
                        shortcut("全部", "square.grid.2x2", .recent)
                        shortcut("未看", "bookmark", .planned)
                        Menu {
                            Button("全部清单") { list = nil; shelf = .recent }
                            ForEach(Set(model.items.flatMap(\.lists)).sorted(), id: \.self) { name in
                                Button(name) { list = name; shelf = .recent }
                            }
                        } label: { tile("清单", "list.bullet.rectangle", list != nil) }
                        shortcut("收藏", "heart", .favorite)
                    }
                    HStack {
                        Text(list ?? (shelf == .planned ? "未看" : shelf.rawValue)).font(.title2.bold())
                        Spacer()
                        Text("\(visible.count) 部").font(.subheadline).foregroundStyle(.secondary)
                    }
                    if !model.ready && !model.failure {
                        ProgressView()
                    } else if model.failure {
                        ContentUnavailableView("资料库无法读取", systemImage: "externaldrive.badge.exclamationmark",
                                               description: Text("原文件已保留。请在日记页重试。"))
                    } else if model.items.isEmpty && model.ready {
                        ContentUnavailableView {
                            Label("建立本机资料库", systemImage: "books.vertical")
                        } description: {
                            Text("添加第一部作品，或在设置中连接私有服务器、恢复备份。")
                        } actions: {
                            Button("新增作品") { adding = true }.buttonStyle(.borderedProminent)
                            NavigationLink("连接服务器") { AccountView() }
                        }
                    } else if visible.isEmpty {
                        ContentUnavailableView("没有匹配的作品", systemImage: "magnifyingglass")
                    } else {
                        LazyVGrid(columns: [GridItem(.adaptive(minimum: type.isAccessibilitySize ? 185 : 100),
                                                    spacing: 12, alignment: .top)], spacing: 18) {
                            ForEach(visible) { item in
                                NavigationLink(value: item.id) {
                                    LocalPoster(model: model, item: item)
                                }.buttonStyle(.plain).accessibilityIdentifier("library.card." + item.code)
                            }
                        }
                    }
                }.padding()
            }
            .navigationTitle("JavArchive")
            .searchable(text: $query, prompt: "编号、作品、演员或笔记")
            .navigationDestination(for: UUID.self) { id in LocalDetail(model: model, id: id) }
            .toolbar {
                NavigationLink { AccountView() } label: { Label("账号与来源", systemImage: "person.crop.circle") }
                Button { adding = true } label: { Label("新增作品", systemImage: "plus") }
                    .accessibilityIdentifier("library.add")
                    .disabled(!model.ready || model.failure)
            }
            .sheet(isPresented: $adding) {
                LocalEditor(model: model, item: PrivateJournalCore.LibraryItem(code: "", title: "")).modifier(PrivacyScreen())
            }
        }
    }

    private func shortcut(_ title: String, _ symbol: String, _ target: Shelf) -> some View {
        Button { shelf = target; list = nil; query = "" } label: { tile(title, symbol, shelf == target && list == nil) }
    }

    private func tile(_ title: String, _ symbol: String, _ selected: Bool) -> some View {
        VStack(spacing: 6) {
            Image(systemName: symbol).font(.title3)
            Text(title).font(.caption)
        }.frame(maxWidth: .infinity, minHeight: 64)
            .foregroundStyle(selected ? Color.archiveRose : Color.primary)
            .shortcutSurface(selected: selected)
    }
}

struct LocalDetail: View {
    @ObservedObject var model: JournalModel
    let id: UUID
    @State private var editing: PrivateJournalCore.LibraryItem?
    @State private var failure = false

    var body: some View {
        if let item = model.items.first(where: { $0.id == id }) {
            ScrollView {
                VStack(alignment: .leading, spacing: 18) {
                    LocalPoster(model: model, item: item)
                        .frame(maxWidth: 240).frame(maxWidth: .infinity)
                    HStack {
                        Button(item.favorite ? "取消收藏" : "收藏", systemImage: item.favorite ? "heart.fill" : "heart") {
                            guard var changed = try? model.complete(item) else { failure = true; return }
                            changed.favorite.toggle()
                            persist(changed)
                        }
                        Button("记录今天", systemImage: "calendar.badge.plus") {
                            guard var changed = try? model.complete(item) else { failure = true; return }
                            changed.watched.append(dayString(Date()))
                            persist(changed)
                        }
                    }.buttonStyle(.bordered)
                    if failure { Text("写入失败，请重试。").foregroundStyle(.red) }
                    GroupBox("作品资料") {
                        VStack(spacing: 12) {
                            LabeledContent("发行日期", value: item.release.isEmpty ? "—" : item.release)
                            LabeledContent("演员", value: item.people.isEmpty ? "—" : item.people)
                            LabeledContent("片商", value: item.studio.isEmpty ? "—" : item.studio)
                            LabeledContent("来源", value: "本机 · 手动录入")
                            if let url = item.javDBURL {
                                Link(destination: url) {
                                    Label("在浏览器核对 JavDB 作品页", systemImage: "arrow.up.right.square")
                                }
                            }
                            LabeledContent("更新", value: item.modified.formatted())
                        }.font(.subheadline).padding(.top, 6)
                    }
                    GroupBox("私人记录") {
                        VStack(alignment: .leading, spacing: 10) {
                            LabeledContent("观看", value: "\(item.watched.count) 次")
                            Text(item.watched.sorted(by: >).prefix(5).joined(separator: " · "))
                            Text(item.lists.joined(separator: " / ")).foregroundStyle(Color.archiveRose)
                            Text(item.note.isEmpty ? "还没有笔记" : item.note).textSelection(.enabled)
                        }.padding(.top, 4)
                    }
                    let related = model.items.filter { $0.id != item.id &&
                        ((!item.studio.isEmpty && $0.studio == item.studio) ||
                         (!item.people.isEmpty && $0.people == item.people) ||
                         !Set(item.lists).isDisjoint(with: $0.lists)) }
                    if !related.isEmpty {
                        Text("关联作品").font(.title2.bold())
                        ScrollView(.horizontal) {
                            LazyHStack(alignment: .top) {
                                ForEach(related) { row in
                                    NavigationLink(value: row.id) {
                                        LocalPoster(model: model, item: row).frame(width: 112)
                                    }.buttonStyle(.plain)
                                }
                            }
                        }
                    }
                }.padding().frame(maxWidth: 680)
            }
            .navigationTitle(item.code).navigationBarTitleDisplayMode(.inline)
            .toolbar { Button("编辑") {
                do { editing = try model.complete(item) } catch { failure = true }
            }.accessibilityIdentifier("work.edit") }
            .sheet(item: $editing) { full in LocalEditor(model: model, item: full).modifier(PrivacyScreen()) }
        }
    }

    private func persist(_ value: PrivateJournalCore.LibraryItem) {
        var copy = value
        copy.modified = Date()
        do { try model.save(copy); failure = false } catch { failure = true }
    }
}

func dayString(_ date: Date) -> String {
    let formatter = DateFormatter()
    formatter.locale = Locale(identifier: "en_US_POSIX")
    formatter.calendar = Calendar(identifier: .gregorian)
    formatter.dateFormat = "yyyy-MM-dd"
    return formatter.string(from: date)
}

struct RatingPicker: View {
    @Binding var rating: Int?
    var body: some View {
        Picker("个人评分", selection: $rating) {
            Text("未评分").tag(nil as Int?)
            ForEach(1...10, id: \.self) { n in Text("\(n) / 10").tag(Optional(n)) }
        }
    }
}

struct LocalEditor: View {
    @ObservedObject var model: JournalModel
    @State var item: PrivateJournalCore.LibraryItem
    @Environment(\.dismiss) private var dismiss
    @State private var photo: PhotosPickerItem?
    @State private var day = Date()
    @State private var error = ""
    @State private var loading = false

    var body: some View {
        NavigationStack {
            Form {
                Section("作品") {
                    TextField("编号（必填）", text: $item.code).autocorrectionDisabled()
                        .textInputAutocapitalization(.never).accessibilityIdentifier("work.code")
                    TextField("标题（必填）", text: $item.title).accessibilityIdentifier("work.title")
                    TextField("发行日期 YYYY-MM-DD", text: $item.release)
                    TextField("演员", text: $item.people)
                    TextField("片商", text: $item.studio)
                    PhotosPicker(item.cover == nil ? "选择封面" : "更换封面", selection: $photo, matching: .images)
                    if item.cover != nil { Button("移除封面", role: .destructive) { item.cover = nil; photo = nil } }
                }
                Section {
                    TextField("https://javdb.com/v/…", text: Binding(
                        get: { item.javDBReference ?? "" },
                        set: { item.javDBReference = $0.isEmpty ? nil : $0 }
                    )).keyboardType(.URL).autocorrectionDisabled().textInputAutocapitalization(.never)
                } header: { Text("JavDB 作品链接（选填）") }
                footer: { Text("仅保存手动填写的官网链接，不含查询参数。点击详情中的链接才会打开网站。") }
                Section("我的记录") {
                    Toggle("收藏", isOn: $item.favorite)
                    RatingPicker(rating: $item.rating)
                    TextField("清单，用逗号分隔", text: Binding(get: { item.lists.joined(separator: ",") },
                        set: { item.lists = $0.components(separatedBy: CharacterSet(charactersIn: ",，")) }))
                    TextField("私人笔记", text: $item.note, axis: .vertical).lineLimit(3...12)
                }
                Section("观看记录") {
                    DatePicker("日期", selection: $day, displayedComponents: .date)
                    Button("添加一次观看") { item.watched.append(dayString(day)) }
                    ForEach(item.watched.indices, id: \.self) { i in Text(item.watched[i]) }
                        .onDelete { item.watched.remove(atOffsets: $0) }
                }
                if !error.isEmpty { Text(error).foregroundStyle(.red) }
            }
            .navigationTitle("编辑作品")
            .toolbar {
                ToolbarItem(placement: .cancellationAction) { Button("取消") { dismiss() } }
                ToolbarItem(placement: .confirmationAction) { Button("保存", action: save).disabled(loading).accessibilityIdentifier("work.save") }
            }
            .task(id: photo) {
                guard let photo else { return }
                loading = true
                defer { loading = false }
                guard let raw = try? await photo.loadTransferable(type: Data.self),
                      let source = CGImageSourceCreateWithData(raw as CFData, nil),
                      let thumbnail = CGImageSourceCreateThumbnailAtIndex(source, 0, [
                        kCGImageSourceCreateThumbnailFromImageAlways: true,
                        kCGImageSourceThumbnailMaxPixelSize: 520,
                        kCGImageSourceCreateThumbnailWithTransform: true
                      ] as CFDictionary),
                      let data = UIImage(cgImage: thumbnail).jpegData(compressionQuality: 0.78),
                      data.count <= 300_000 else { error = "无法生成封面，请换一张图片。"; return }
                if !Task.isCancelled { item.cover = data; error = "" }
            }
        }
    }

    private func save() {
        if let raw = item.javDBReference {
            let trimmed = raw.trimmingCharacters(in: .whitespacesAndNewlines)
            item.javDBReference = trimmed.isEmpty ? nil : trimmed
            if item.javDBReference != nil && item.javDBURL == nil {
                error = "请填写 https://javdb.com/v/ 后接作品 ID 的链接，去掉参数及片段。"
                return
            }
        }
        item.lists = item.lists.map { $0.trimmingCharacters(in: .whitespaces) }.filter { !$0.isEmpty }
        item.modified = Date()
        do { try model.save(item); dismiss() }
        catch JournalError.conflict { self.error = "该编号已存在，请编辑已有作品。" }
        catch { self.error = "请检查标题、编号、日期、笔记及清单是否重复。" }
    }
}
