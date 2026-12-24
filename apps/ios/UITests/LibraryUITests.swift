import XCTest

final class LibraryUITests: XCTestCase {
    @MainActor
    private func capture(_ name: String) {
        let attachment = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        attachment.name = name
        attachment.lifetime = .keepAlways
        add(attachment)
    }

    @MainActor
    func testAddSearchEditAndReopen() {
        continueAfterFailure = false
        let app = XCUIApplication()
        let code = "ui" + String(UUID().uuidString.prefix(6)).lowercased()
        app.launch()
        let add = app.buttons["library.add"]
        XCTAssertTrue(add.waitForExistence(timeout: 15))
        add.tap()
        let field = app.textFields["work.code"]
        XCTAssertTrue(field.waitForExistence(timeout: 5))
        field.tap()
        field.typeText(code)
        let title = app.textFields["work.title"]
        title.tap()
        title.typeText("Fixture")
        app.buttons["work.save"].tap()
        let card = app.descendants(matching: .any).matching(identifier: "library.card." + code).firstMatch
        XCTAssertTrue(card.waitForExistence(timeout: 5))
        capture("Library")
        card.tap()
        let edit = app.buttons["work.edit"]
        XCTAssertTrue(edit.waitForExistence(timeout: 5))
        capture("Detail")
        edit.tap()
        XCTAssertTrue(title.waitForExistence(timeout: 5))
        title.tap()
        title.typeText("Updated")
        app.buttons["work.save"].tap()
        XCTAssertTrue(edit.waitForExistence(timeout: 5))
        app.terminate()
        app.launch()
        XCTAssertTrue(card.waitForExistence(timeout: 10))
        let search = app.searchFields.firstMatch
        if !search.exists || !search.isHittable { app.swipeDown() }
        XCTAssertTrue(search.waitForExistence(timeout: 5))
        search.tap()
        search.typeText("Updated")
        XCTAssertTrue(card.waitForExistence(timeout: 5))
        capture("Search after relaunch")
        search.typeText("Missing")
        XCTAssertTrue(card.waitForNonExistence(timeout: 5))
    }
}
