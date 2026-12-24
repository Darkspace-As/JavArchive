import XCTest

final class LibraryUITests: XCTestCase {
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
        card.tap()
        let edit = app.buttons["work.edit"]
        XCTAssertTrue(edit.waitForExistence(timeout: 5))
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
        search.typeText("Missing")
        XCTAssertTrue(card.waitForNonExistence(timeout: 5))
    }
}
