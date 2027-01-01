import XCTest

/// Taps through the iPhone app on Apple's simulator. A small website runs beside it (see .github/workflows/iphone.yml).
final class Tour: XCTestCase {
    let app = XCUIApplication(), site = "http://localhost:8077/t.html"
    var n = 0
    func shot(_ s: String) { n += 1; try? XCUIScreen.main.screenshot().pngRepresentation.write(to: URL(fileURLWithPath: "/tmp/tour/\(n)-\(s).png")) }
    func ok(_ c: Bool, _ s: String) { print("TOUR \(c ? "ok  " : "FAIL") \(s)"); if !c { shot("fail") }; XCTAssertTrue(c, s) }
    func has(_ s: String, _ secs: Double = 15) -> Bool { app.descendants(matching: .any).matching(NSPredicate(format: "label == %@", s)).firstMatch.waitForExistence(timeout: secs) }
    func press(_ s: String, _ file: String = "") { let b = app.buttons[s].firstMatch; if b.waitForExistence(timeout: 10) { b.tap(); sleep(2) } else { ok(false, "there is a button called \(s)") } }
    func menu(_ s: String) { press("Menu"); press(s) }
    var bar: XCUIElement { app.textFields.matching(NSPredicate(format: "placeholderValue == %@", "Search or type an address")).firstMatch }
    func go(_ s: String) { bar.tap(); sleep(2); bar.typeText(s + "\n"); sleep(4) }
    func at(_ s: String) -> Bool { for _ in 0..<10 { if (bar.value as? String ?? "").contains(s) { return true }; sleep(1) }; print("TOUR the bar says", bar.value ?? ""); return false }

    func testTour() {
        continueAfterFailure = true
        app.launch(); sleep(8); shot("start"); ok(at("duckduckgo"), "it opens the search page")
        go(site); ok(has("as a phone"), "typing opens a site"); shot("page")
        menu("Desktop version"); ok(has("as a computer"), "a site can be asked for its computer version"); menu("Phone version"); ok(has("as a phone"), "and for its phone version again")
        menu("Find in page"); app.typeText("heather"); sleep(3); shot("find"); ok(app.staticTexts.matching(NSPredicate(format: "label CONTAINS '3'")).firstMatch.waitForExistence(timeout: 8), "find counts the words"); press("Done")
        menu("Add bookmark"); press("Menu"); shot("menu"); ok(app.buttons["Remove bookmark"].exists, "the page is bookmarked"); press("Bookmarks"); shot("bookmarks")
        let mark = app.buttons.matching(NSPredicate(format: "label CONTAINS 'Test page'")).firstMatch; ok(mark.waitForExistence(timeout: 8), "bookmarks list it"); mark.tap(); sleep(3); ok(at("localhost"), "and open it")
        press("Menu"); app.buttons["Save as PDF"].firstMatch.tap(); ok(has("Saved Test page.pdf in Files", 6), "a page is saved as a PDF")
        go("http://nosuchsite.invalid/"); ok(has("Can't find nosuchsite.invalid"), "a page that isn't there says so"); shot("oops")
        go("http://localhost:8077/two.html"); ok(has("Two"), "and the next page opens"); press("Tabs"); shot("tabs"); ok(has("2 tabs"), "the tabs are counted"); press("Done")
        XCUIDevice.shared.press(.home); sleep(3); app.terminate(); app.launch(); sleep(6); shot("again"); ok(has("Two"), "it comes back to the same page"); ok(at("localhost"), "and the address bar says so"); press("Tabs"); ok(has("2 tabs"), "and the other tabs are there too"); ok(has("Test page"), "with their names"); shot("tabs-again"); app.buttons["Test page"].firstMatch.tap(); sleep(4); ok(has("as a phone"), "and they load when you look at them")
        menu("Vault"); sleep(3); ok(at("Vault"), "the Vault opens"); XCUIDevice.shared.press(.home); sleep(3); app.terminate(); app.launch(); sleep(6); ok(at("Vault"), "Thistle's own pages come back as well")
        // the Vault fills in a sign-in page
        func into(_ f: XCUIElement, _ s: String) { if f.waitForExistence(timeout: 8) { f.tap(); sleep(1); f.typeText(s) } else { ok(false, "there is a box for \(s)") } }
        let web = app.webViews.firstMatch; into(web.secureTextFields.element(boundBy: 0), "heather-loch-rain"); into(web.secureTextFields.element(boundBy: 1), "heather-loch-rain\n"); sleep(6); ok(has("Add login"), "a Vault is made"); shot("vault")
        press("Tabs"); press("New tab"); sleep(3); go("http://localhost:8077/in.html"); ok(has("nothing typed"), "a sign-in page opens"); into(web.textFields.firstMatch, "maddie"); into(web.secureTextFields.firstMatch, "s3cret"); sleep(1); ok(has("right login"), "the login is typed")
        menu("Fill password"); sleep(2); into(web.secureTextFields.firstMatch, "heather-loch-rain\n"); sleep(5); shot("fill-empty"); let keep = web.buttons.matching(NSPredicate(format: "label BEGINSWITH 'Save what I typed'")).firstMatch; ok(keep.waitForExistence(timeout: 8), "the fill page unlocks"); keep.tap(); ok(web.staticTexts.matching(NSPredicate(format: "label CONTAINS 'Saved localhost'")).firstMatch.waitForExistence(timeout: 8), "what was typed is saved"); shot("fill-saved")
        press("Tabs"); press("Close Fill password"); press("Done"); ok(has("right login"), "closing it goes back to the page"); menu("Reload"); ok(has("nothing typed"), "which is empty after a reload")
        menu("Fill password"); sleep(2); into(web.secureTextFields.firstMatch, "heather-loch-rain\n"); sleep(5); shot("fill-pick"); let pick = web.buttons.matching(NSPredicate(format: "label CONTAINS 'maddie'")).firstMatch; ok(pick.waitForExistence(timeout: 8), "the login is offered"); pick.tap(); sleep(3); shot("filled"); ok(has("right login"), "picking it goes back with the page filled in")
        menu("Bookmarks"); let m = app.buttons.matching(NSPredicate(format: "label CONTAINS 'Test page'")).firstMatch; ok(m.waitForExistence(timeout: 5), "bookmarks are kept"); m.swipeLeft(); sleep(1); press("Delete"); ok(has("Nothing here yet"), "and can be removed"); shot("empty"); press("Done")
        menu("Settings"); shot("settings"); ok(app.switches["Keep my tabs"].exists, "settings open"); press("Done"); ok(app.state == .runningForeground, "Thistle is still running")
    }
}
