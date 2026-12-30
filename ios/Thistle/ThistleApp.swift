import SwiftUI

@main
struct ThistleApp: App {
    @StateObject private var browser = Browser()
    var body: some Scene {
        WindowGroup { BrowserView(browser: browser).onOpenURL { browser.open($0) }.tint(Color.rose) }
    }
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
    @FocusState private var typing: Bool

    var body: some View {
        VStack(spacing: 0) {
            if let tab = browser.now { WebHolder(web: tab.web).id(tab.id).ignoresSafeArea(.container, edges: .horizontal) }
            if let tab = browser.now, tab.progress < 1 { ProgressView(value: tab.progress).tint(.rose) }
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
                Button { showTabs = true } label: { Text("\(browser.tabs.count)").monospacedDigit().frame(minWidth: 26, minHeight: 26).overlay(RoundedRectangle(cornerRadius: 6).stroke(lineWidth: 1.5)) }.accessibilityLabel("Tabs")
                Menu {
                    Button("New tab") { browser.open(Browser.home) }
                    Button("Reload") { browser.now?.web.reload() }
                    if let u = browser.now?.web.url, u.host != Pages.host { ShareLink(item: u) }
                    Divider()
                    ForEach(Pages.menu, id: \.path) { p in Button(p.name) { browser.page(p.path) } }
                } label: { Image(systemName: "ellipsis").frame(minWidth: 32, minHeight: 32) }.accessibilityLabel("Menu")
            }.padding(.horizontal, 12).padding(.vertical, 8)
        }
        .background(Color.night).foregroundStyle(Color.ink)
        .onChange(of: typing) { _, on in typed = on ? (browser.now?.web.url.map { $0.host == Pages.host ? "" : $0.absoluteString } ?? "") : browser.shown }
        .onChange(of: browser.shown) { _, s in if !typing { typed = s } }
        .sheet(isPresented: $showTabs) {
            NavigationStack {
                List { ForEach(browser.tabs) { t in Button(t.title.isEmpty ? "New tab" : t.title) { browser.show(t); showTabs = false } }.onDelete { $0.map { browser.tabs[$0] }.forEach(browser.close) } }
                    .navigationTitle("Tabs").toolbar { Button("New tab") { browser.open(Browser.home); showTabs = false } }
            }.presentationDetents([.medium, .large])
        }
        .alert(browser.question?.text ?? "", isPresented: Binding(get: { browser.question != nil }, set: { if !$0 { browser.answer(nil) } })) {
            if browser.question?.field == true { TextField("", text: $browser.reply) }
            Button("OK") { browser.answer(browser.question?.field == true ? browser.reply : "") }
            if browser.question?.choice == true { Button("Cancel", role: .cancel) { browser.answer(nil) } }
        }
    }
}
