import SwiftUI

@main
struct ThistleApp: App {
    @StateObject private var browser = Browser()
    var body: some Scene {
        WindowGroup { Root(browser: browser).onOpenURL { browser.open($0) }.tint(Color.rose) }
    }
}

/// Light, dark or whatever the phone is doing.
struct Root: View {
    let browser: Browser
    @AppStorage("theme") private var theme = "Same as the phone"
    var body: some View { BrowserView(browser: browser).preferredColorScheme(theme == "Light" ? .light : theme == "Dark" ? .dark : nil) }
}

extension Color {
    private static func pair(_ dark: UInt32, _ light: UInt32) -> Color {
        Color(UIColor { t in
            let v = t.userInterfaceStyle == .dark ? dark : light
            return UIColor(red: CGFloat(v >> 16 & 255) / 255, green: CGFloat(v >> 8 & 255) / 255, blue: CGFloat(v & 255) / 255, alpha: 1)
        })
    }
    static let night = pair(0x160c12, 0xfbf4f5), panel = pair(0x24131b, 0xf5e9ec), ink = pair(0xf1dfe3, 0x3a2430), rose = pair(0xe7a3ad, 0x9e475c)
}

struct BrowserView: View {
    @ObservedObject var browser: Browser
    @State private var typed = ""
    @State private var showTabs = false
    @State private var showSettings = false
    @State private var showMarks = false
    @State private var said: String?
    @Environment(\.scenePhase) private var phase
    @ObservedObject private var marks = Bookmarks.shared
    @AppStorage("top") private var top = false
    @FocusState private var typing: Bool

    var body: some View {
        VStack(spacing: 0) {
            if top { bar }
            if let tab = browser.now { WebHolder(web: tab.web).id(tab.id).ignoresSafeArea(.container, edges: .horizontal) }
            if let tab = browser.now, tab.progress < 1 { ProgressView(value: tab.progress).tint(.rose) }
            if !top { bar }
        }
        .background(Color.night).foregroundStyle(Color.ink)
        .onChange(of: typing) { _, on in typed = on ? (browser.now?.web.url.map { $0.host == Pages.host ? "" : $0.absoluteString } ?? "") : browser.shown }
        .onAppear { typed = browser.shown } // tabs that came back are there before this is
        .onChange(of: browser.shown) { _, s in if !typing { typed = s } }
        .fullScreenCover(isPresented: $showTabs) { TabGrid(browser: browser) { showTabs = false } }
        .onChange(of: phase) { _, p in if p != .active { browser.remember() } }
        .sheet(isPresented: $showMarks) { BookmarksView(browser: browser) { showMarks = false } }
        .overlay(alignment: .bottom) { if let said { Text(said).font(.subheadline).padding(.horizontal, 18).padding(.vertical, 12).background(Color.panel, in: Capsule()).padding(.bottom, 76).padding(.horizontal, 20).transition(.opacity) } }
        .sheet(isPresented: $showSettings) { SettingsView(browser: browser) { showSettings = false } }
        .alert(browser.question?.text ?? "", isPresented: Binding(get: { browser.question != nil }, set: { if !$0 { browser.answer(nil) } })) {
            if browser.question?.field == true { TextField("", text: $browser.reply) }
            Button("OK") { browser.answer(browser.question?.field == true ? browser.reply : "") }
            if browser.question?.choice == true { Button("Cancel", role: .cancel) { browser.answer(nil) } }
        }
    }

    private func say(_ s: String) { withAnimation { said = s }; UIAccessibility.post(notification: .announcement, argument: s); Task { try? await Task.sleep(for: .seconds(4)); withAnimation { if said == s { said = nil } } } }

    private var bar: some View {
            HStack(spacing: 10) {
                Button { browser.now?.web.goBack() } label: { Image(systemName: "chevron.backward") }.disabled(browser.now?.web.canGoBack != true).accessibilityLabel("Back")
                TextField("Search or type an address", text: $typed)
                    .focused($typing).textInputAutocapitalization(.never).autocorrectionDisabled().keyboardType(.webSearch).submitLabel(.go)
                    .padding(.horizontal, 14).padding(.vertical, 10).background(Color.panel, in: RoundedRectangle(cornerRadius: 12))
                    .onSubmit { browser.go(typed) }
                    // typing replaces the old address, as in any browser (once the whole one is in the field)
                    .onReceive(NotificationCenter.default.publisher(for: UITextField.textDidBeginEditingNotification)) { n in
                        guard let f = n.object as? UITextField else { return }
                        DispatchQueue.main.asyncAfter(deadline: .now() + 0.1) { f.selectAll(nil) }
                    }
                Button { typing = false; browser.snap { showTabs = true } } label: { Text("\(browser.tabs.count)").monospacedDigit().frame(minWidth: 26, minHeight: 26).overlay(RoundedRectangle(cornerRadius: 6).stroke(lineWidth: 1.5)) }.accessibilityLabel("Tabs")
                Menu {
                    Button("New tab") { browser.open(Browser.home) }
                    if browser.now?.web.canGoForward == true { Button("Forward") { browser.now?.web.goForward() } }
                    Button("Reload") { browser.now?.web.reload() }
                    if let u = browser.now?.web.url, u.host != Pages.host {
                        ShareLink(item: u)
                        if let t = browser.now {
                            Button("Fill password") { browser.fill(t) }
                            Button(marks.has(u) ? "Remove bookmark" : "Add bookmark") { let had = marks.has(u); marks.flip(u, t.title); say(had ? "Bookmark removed" : "Bookmark added") }
                            Button(t.desktop ? "Phone version" : "Desktop version") { browser.desktop(t) }
                            Button("Save as PDF") { say(PDF.save(t.web, t.title).map { "Saved \($0) in Files" } ?? "Couldn't make a PDF of this page.") }
                        }
                    }
                    Button("Bookmarks") { showMarks = true }
                    Button("Find in page") { browser.find() }
                    Divider()
                    ForEach(Pages.menu, id: \.path) { p in Button(p.name) { browser.page(p.path) } }
                    Divider()
                    Button("Settings") { showSettings = true }
                } label: { Image(systemName: "ellipsis").frame(minWidth: 32, minHeight: 32) }.accessibilityLabel("Menu")
            }.padding(.horizontal, 12).padding(.vertical, 8)
    }
}

/// Every open tab as a picture.
struct TabGrid: View {
    @ObservedObject var browser: Browser
    let done: () -> Void
    @State private var sure = false
    var body: some View {
        NavigationStack {
            ScrollView {
                LazyVGrid(columns: [GridItem(.adaptive(minimum: 155), spacing: 14)], spacing: 14) { ForEach(browser.tabs) { t in Card(tab: t, here: t.id == browser.now?.id, go: { browser.show(t); done() }, shut: { withAnimation { browser.close(t) } }) } }.padding(14)
            }
            .background(Color.night).foregroundStyle(Color.ink).navigationTitle("\(browser.tabs.count) \(browser.tabs.count == 1 ? "tab" : "tabs")").navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .topBarLeading) { Button("Close all") { sure = true } }
                ToolbarItem(placement: .topBarTrailing) { Button("Done", action: done) }
                ToolbarItem(placement: .bottomBar) { Button { browser.open(Browser.home); done() } label: { Label("New tab", systemImage: "plus").labelStyle(.titleAndIcon) } }
            }
            .confirmationDialog("Close every tab?", isPresented: $sure, titleVisibility: .visible) { Button("Close all tabs", role: .destructive) { browser.closeAll(); done() } }
        }
    }
    private struct Card: View {
        @ObservedObject var tab: Tab
        let here: Bool, go: () -> Void, shut: () -> Void
        private var name: String { tab.title.isEmpty ? "New tab" : tab.title }
        var body: some View {
            Button(action: go) {
                VStack(spacing: 0) {
                    Color.panel.aspectRatio(0.82, contentMode: .fit).overlay(alignment: .topLeading) { if let p = tab.picture { Image(uiImage: p).resizable().scaledToFill() } else { Image(systemName: tab.own ? "leaf" : "globe").font(.largeTitle).foregroundStyle(Color.rose).frame(maxWidth: .infinity, maxHeight: .infinity) } }.clipped()
                    Text(name).font(.footnote.weight(.semibold)).lineLimit(1).frame(maxWidth: .infinity, alignment: .leading).padding(.leading, 12).padding(.trailing, 42).padding(.vertical, 13).background(Color.panel)
                }.clipShape(RoundedRectangle(cornerRadius: 14)).overlay(RoundedRectangle(cornerRadius: 14).stroke(here ? Color.rose : Color.ink.opacity(0.15), lineWidth: here ? 2 : 1))
            }.buttonStyle(.plain).accessibilityLabel(name)
            .overlay(alignment: .bottomTrailing) { Button(action: shut) { Image(systemName: "xmark").font(.footnote.weight(.bold)).frame(width: 44, height: 44) }.accessibilityLabel("Close \(name)") }
        }
    }
}

struct SettingsView: View {
    let browser: Browser
    let done: () -> Void
    @AppStorage("search") private var search = "DuckDuckGo"
    @AppStorage("theme") private var theme = "Same as the phone"
    @AppStorage("top") private var top = false
    @AppStorage("size") private var size = 100
    @AppStorage("keep") private var keep = true
    @State private var sure = false
    @State private var cleared = false
    private func out(_ s: String) { browser.open(URL(string: s)!); done() }
    var body: some View {
        NavigationStack {
            Form {
                Section("Look") {
                    Picker("Theme", selection: $theme) { ForEach(["Same as the phone", "Light", "Dark"], id: \.self) { Text($0) } }
                    Picker("Address bar", selection: $top) { Text("At the bottom").tag(false); Text("At the top").tag(true) }
                    Picker("Text size on websites", selection: $size) { ForEach([80, 90, 100, 115, 130, 150], id: \.self) { Text("\($0)%") } }.onChange(of: size) { _, n in browser.size(n) }
                }
                Section("Tabs") { Toggle("Keep my tabs", isOn: $keep) }
                Section("Search") { Picker("Search with", selection: $search) { ForEach(Search.all) { Text($0.id).tag($0.id) } } }
                Section("Privacy") { Button(cleared ? "Cleared" : "Clear browsing data", role: .destructive) { sure = true }.disabled(cleared).confirmationDialog("Cookies, sign-ins and saved files from websites go. Your bookmarks, Vault and scripts stay.", isPresented: $sure, titleVisibility: .visible) { Button("Clear it", role: .destructive) { Task { await browser.forget(); cleared = true } } } }
                Section("Thistle") {
                    Button("Help") { out("https://edx-x11.github.io/Thistle/help.html") }
                    Button("Guide") { out("https://github.com/Edx-X11/Thistle/wiki") }
                    Button("Report a problem") { out("https://github.com/Edx-X11/Thistle/issues") }
                    Button("Look for a new version") { out("https://github.com/Edx-X11/Thistle/releases/latest") }
                    LabeledContent("This is Thistle", value: Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String ?? "")
                }
            }.navigationTitle("Settings").navigationBarTitleDisplayMode(.inline).toolbar { Button("Done", action: done) }
        }
    }
}
