import XCTest

final class Film: XCTestCase {
    func shot(_ n: String) { try? XCUIScreen.main.screenshot().pngRepresentation.write(to: URL(fileURLWithPath: "/tmp/film-ios/\(n).png")) }
    func testFilm() {
        continueAfterFailure = true
        let app = XCUIApplication(); app.launch(); sleep(6)
        let bar = app.textFields.firstMatch
        func go(_ s: String) { bar.tap(); usleep(700_000); bar.typeText(XCUIKeyboardKey.delete.rawValue); bar.typeText(s + "\n") }
        func menu(_ s: String) { app.buttons["Menu"].firstMatch.tap(); sleep(1); app.buttons[s].firstMatch.tap() }
        let t0 = Date(); func mark(_ s: String) { print("MARK ios \(s) \(Date().timeIntervalSince1970)") }
        _ = t0; go("etworks.xyz"); sleep(6); mark("etworks"); shot("i0"); app.swipeUp(velocity: .slow); sleep(1); app.swipeUp(velocity: .slow); sleep(1)
        go("en.wikipedia.org/wiki/Loch_Lomond"); sleep(6); mark("wikipedia"); shot("i1"); app.swipeUp(velocity: .slow); sleep(2)
        app.buttons["Menu"].firstMatch.tap(); sleep(1); shot("i2"); mark("menu"); app.buttons["Patch chat"].firstMatch.tap(); sleep(3); mark("patch"); shot("i3")
        menu("Weather"); sleep(6); mark("weather"); shot("i4"); menu("Page scripts"); sleep(3); mark("scripts"); shot("i5")
        app.buttons["Tabs"].firstMatch.tap(); sleep(2); mark("tabs"); shot("i6"); mark("end")
    }
}
