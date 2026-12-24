// swift-tools-version: 5.9
import PackageDescription

let package = Package(
    name: "PrivateJournalCore",
    platforms: [.iOS(.v17), .macOS(.v13)],
    products: [.library(name: "PrivateJournalCore", targets: ["PrivateJournalCore"])],
    targets: [
        .systemLibrary(name: "CSQLite", pkgConfig: "sqlite3", providers: [.apt(["libsqlite3-dev"])]),
        .target(name: "PrivateJournalCore", dependencies: ["CSQLite"]),
        .testTarget(name: "PrivateJournalCoreTests", dependencies: ["PrivateJournalCore", "CSQLite"])
    ]
)
