// swift-tools-version: 5.10
import PackageDescription

let package = Package(
    name: "PrivateJournalCore",
    platforms: [.iOS(.v17), .macOS(.v13)],
    products: [.library(name: "PrivateJournalCore", targets: ["PrivateJournalCore"])],
    dependencies: [
        .package(url: "https://github.com/apple/swift-crypto.git", exact: "3.15.1")
    ],
    targets: [
        .systemLibrary(name: "CSQLite", pkgConfig: "sqlite3", providers: [.apt(["libsqlite3-dev"])]),
        .target(name: "PrivateJournalCore", dependencies: [
            "CSQLite",
            .product(name: "Crypto", package: "swift-crypto"),
            .product(name: "_CryptoExtras", package: "swift-crypto")
        ]),
        .testTarget(name: "PrivateJournalCoreTests", dependencies: ["PrivateJournalCore", "CSQLite"])
    ]
)
