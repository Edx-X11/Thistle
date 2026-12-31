import XCTest

/// The iPhone app goes into a room of the Patch and talks to the computer that tests/meet.py runs.
final class Meet: XCTestCase {
    func shot(_ n: String) { try? XCUIScreen.main.screenshot().pngRepresentation.write(to: URL(fileURLWithPath: "/tmp/meet-ios/\(n).png")) }
    func testMeet() {
        continueAfterFailure = false
        let room = ProcessInfo.processInfo.environment["ROOM"] ?? "#none", app = XCUIApplication(); app.launch(); sleep(6)
        app.buttons["Menu"].firstMatch.tap(); sleep(1); app.buttons["Patch chat"].firstMatch.tap(); sleep(4)
        let page = app.webViews.firstMatch
        func fill(_ f: XCUIElement, _ s: String) { f.coordinate(withNormalizedOffset: CGVector(dx: 0.95, dy: 0.5)).tap(); sleep(1); f.typeText(String(repeating: XCUIKeyboardKey.delete.rawValue, count: 24) + s) }
        fill(page.textFields.element(boundBy: 0), "phone"); fill(page.textFields.element(boundBy: 1), room); shot("1"); page.textFields.element(boundBy: 1).typeText("\n"); sleep(3); shot("2")
        func see(_ s: String, _ secs: Double) -> Bool { page.staticTexts.containing(NSPredicate(format: "label CONTAINS %@", s)).firstMatch.waitForExistence(timeout: secs) }
        func say(_ s: String) { let t = page.textFields.firstMatch; t.tap(); sleep(1); t.typeText(s + "\n"); sleep(1) }
        XCTAssertTrue(see("computer joined", 700), "the computer turns up"); print("MEET they met"); shot("3"); sleep(12)
        say("hello, phone here"); XCTAssertTrue(see("hello, computer here", 120), "its message arrives"); print("MEET heard the computer"); say("phone heard you"); shot("4")
        XCTAssertTrue(see("computer heard you", 120), "and it heard ours"); print("MEET the computer heard the phone"); shot("5"); sleep(5)
    }
}
