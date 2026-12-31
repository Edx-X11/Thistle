import XCTest

final class Film: XCTestCase {
    func shot(_ n: String) { try? XCUIScreen.main.screenshot().pngRepresentation.write(to: URL(fileURLWithPath: "/tmp/film-ios/\(n).png")) }
    func testFilm() {
        continueAfterFailure = true
        let app = XCUIApplication(); app.launch(); sleep(6)
        let bar = app.textFields.firstMatch
        func go(_ s: String) { bar.tap(); usleep(700_000); bar.typeText(s + "\n") }
        func menu(_ s: String) { app.buttons["Menu"].firstMatch.tap(); sleep(1); app.buttons[s].firstMatch.tap() }
        let t0 = Date(); func mark(_ s: String) { print("MARK ios \(s) \(Date().timeIntervalSince1970)") }
        _ = t0; go("etworks.xyz"); sleep(6); mark("one")
        menu("New tab"); sleep(4); go("en.wikipedia.org/wiki/Loch_Lomond"); sleep(6); menu("Weather"); sleep(5); menu("Patch chat"); sleep(3); shot("j0")
        app.buttons["Join room"].firstMatch.tap(); sleep(8); shot("j1"); mark("patch")
        app.buttons["Tabs"].firstMatch.tap(); sleep(3); shot("j2"); mark("tabs"); app.buttons["Close Weather"].firstMatch.tap(); sleep(1); shot("j3"); app.buttons["Done"].firstMatch.tap(); sleep(1)
        menu("Settings"); sleep(2); shot("j4"); app.swipeUp(); sleep(1); shot("j5"); app.buttons["Look for a new version"].firstMatch.tap(); sleep(6); shot("j6"); mark("end")
    }
}
