import SwiftUI
import WebKit

/// Thistle's own pages: built from the same files as the desktop extension by tools/ios_pages.py, one self-contained
/// HTML file each. They load under a reserved https address that no website can have, so nothing on the web shares it.
enum Pages {
    static let host = "thistle.invalid"
    static let menu = [(name: "Patch chat", path: "patch"), (name: "Feeds", path: "feeds"), (name: "Weather", path: "weather"), (name: "Vault", path: "vault"), (name: "Page scripts", path: "scripts")]
    static func text(_ file: String) -> String? { Bundle.main.url(forResource: file, withExtension: nil, subdirectory: "Pages").flatMap { try? String(contentsOf: $0, encoding: .utf8) } }
}

struct WebHolder: UIViewRepresentable {
    let web: WKWebView
    func makeUIView(context: Context) -> WKWebView { web }
    func updateUIView(_ v: WKWebView, context: Context) {}
}

final class Tab: ObservableObject, Identifiable {
    let id = UUID()
    let web: WKWebView
    /// One of Thistle's own pages, which may use the Vault and the rest. Never true for a website.
    let own: Bool
    @Published var title = ""
    @Published var progress = 1.0
    /// How the page looked when you last left it, for the tab view.
    @Published var picture: UIImage?
    /// Ask websites for the version they give computers.
    @Published var desktop = false
    /// Brought back from last time, and not loaded until someone looks at it.
    var waiting: URL?
    /// The tab it was opened from, to go back to when it closes.
    weak var from: Tab?
    var watching: [NSKeyValueObservation] = []
    init(web: WKWebView, own: Bool) { self.web = web; self.own = own }
}

/// The same list as Thistle for Android.
struct Search: Identifiable, Hashable {
    let id: String, page: String, ask: String
    static let all = [Search(id: "DuckDuckGo", page: "https://duckduckgo.com/", ask: "https://duckduckgo.com/?q="), Search(id: "Startpage", page: "https://www.startpage.com/", ask: "https://www.startpage.com/sp/search?query="), Search(id: "Ecosia", page: "https://www.ecosia.org/", ask: "https://www.ecosia.org/search?q="), Search(id: "Brave Search", page: "https://search.brave.com/", ask: "https://search.brave.com/search?q="), Search(id: "Google", page: "https://www.google.com/", ask: "https://www.google.com/search?q="), Search(id: "Bing", page: "https://www.bing.com/", ask: "https://www.bing.com/search?q=")]
    static var now: Search { all.first { $0.id == UserDefaults.standard.string(forKey: "search") } ?? all[0] }
    var home: URL { URL(string: page)! }
    func find(_ s: String) -> URL? { var ok = CharacterSet.alphanumerics; ok.insert(charactersIn: "-._~"); return s.addingPercentEncoding(withAllowedCharacters: ok).flatMap { URL(string: ask + $0) } }
}

struct Question { let text: String; let choice: Bool; let field: Bool; let done: (String?) -> Void }

@MainActor
final class Browser: NSObject, ObservableObject {
    static var home: URL { Search.now.home }
    @Published var tabs: [Tab] = []
    @Published var now: Tab?
    @Published var shown = ""
    @Published var question: Question?
    @Published var reply = ""
    let store = Store()
    private var blocker: WKContentRuleList?

    override init() {
        super.init()
        store.changed = { [weak self] in self?.scriptsChanged() }
        if !comeBack() { open(Self.home) }
        WKContentRuleListStore.default().compileContentRuleList(forIdentifier: "trackers", encodedContentRuleList: Pages.text("trackers.json") ?? "[]") { [weak self] list, _ in
            guard let self, let list else { return }
            self.blocker = list
            for t in self.tabs where !t.own { t.web.configuration.userContentController.add(list) }
        }
    }

    // MARK: tabs that are still there next time

    private struct Kept: Codable { let url: String, title: String, now: Bool }
    static var keeps: Bool { UserDefaults.standard.object(forKey: "keep") as? Bool ?? true }
    private func place(_ t: Tab) -> URL? { t.waiting ?? t.web.url }
    /// Thistle's own pages are kept by name, because they're made again rather than loaded.
    func remember() {
        guard Self.keeps else { return UserDefaults.standard.removeObject(forKey: "tabs") }
        let l = tabs.compactMap { t -> Kept? in guard let u = place(t), !(t.own && u.lastPathComponent == "fill"), ["http", "https"].contains(u.scheme ?? "") else { return nil }; return Kept(url: t.own ? "own:" + u.lastPathComponent : u.absoluteString, title: t.title, now: t.id == now?.id) }
        UserDefaults.standard.set(try? JSONEncoder().encode(l), forKey: "tabs")
    }
    private func comeBack() -> Bool {
        guard Self.keeps, let d = UserDefaults.standard.data(forKey: "tabs"), let l = try? JSONDecoder().decode([Kept].self, from: d) else { return false }
        var front: Tab?
        for k in l.suffix(200) {
            let t: Tab
            if k.url.hasPrefix("own:") {
                let name = String(k.url.dropFirst(4)); guard Pages.menu.contains(where: { $0.path == name }), let html = Pages.text(name + ".html") else { continue }
                t = make(own: true); t.web.loadHTMLString(html, baseURL: URL(string: "https://\(Pages.host)/\(name)")!)
            } else { guard let u = URL(string: k.url) else { continue }; t = make(own: false); t.waiting = u }
            t.title = k.title; if k.now || front == nil { front = t }
        }
        if let front { show(front) }
        return front != nil
    }

    // MARK: tabs

    private func make(own: Bool, from given: WKWebViewConfiguration? = nil, run: ((String) async -> Any?)? = nil) -> Tab {
        let c = given ?? WKWebViewConfiguration()
        if given == nil { c.allowsInlineMediaPlayback = true }
        let u = WKUserContentController()
        c.userContentController = u
        c.upgradeKnownHostsToHTTPS = true
        if own { let b = Bridge(store: store, own: true); b.run = run; u.addScriptMessageHandler(b, contentWorld: .page, name: "thistle") }
        else { if let blocker { u.add(blocker) }; addScripts(to: u) }
        let web = WKWebView(frame: .zero, configuration: c)
        if !own { web.pageZoom = CGFloat(UserDefaults.standard.object(forKey: "size") as? Int ?? 100) / 100 }
        web.navigationDelegate = self; web.uiDelegate = self; web.allowsBackForwardNavigationGestures = true; web.isFindInteractionEnabled = true
        let t = Tab(web: web, own: own)
        t.watching = [
            web.observe(\.title) { [weak self, weak t] w, _ in Task { @MainActor in if t?.waiting == nil { t?.title = w.title ?? "" }; self?.refresh() } },
            web.observe(\.url) { [weak self] _, _ in Task { @MainActor in self?.refresh() } },
            web.observe(\.canGoBack) { [weak self] _, _ in Task { @MainActor in self?.objectWillChange.send() } },
            web.observe(\.estimatedProgress) { [weak self, weak t] w, _ in Task { @MainActor in t?.progress = w.estimatedProgress; self?.objectWillChange.send() } },
        ]
        tabs.append(t)
        return t
    }

    func open(_ url: URL) {
        guard ["http", "https"].contains(url.scheme?.lowercased() ?? ""), url.host != Pages.host else { return }
        let t = make(own: false); show(t); t.web.load(URLRequest(url: url))
    }

    func page(_ name: String) {
        let base = URL(string: "https://\(Pages.host)/\(name)")!
        if let t = tabs.first(where: { $0.own && $0.web.url == base }) { return show(t) }
        guard let html = Pages.text(name + ".html") else { return }
        let t = make(own: true); show(t); t.web.loadHTMLString(html, baseURL: base)
    }

    func find() { now?.web.findInteraction?.presentFindNavigator(showingReplace: false) }
    func desktop(_ t: Tab) { t.desktop.toggle(); objectWillChange.send(); t.web.reload() }
    /// The Vault's page for signing in. It fills the page it came from, and then asks to be closed.
    func fill(_ t: Tab) {
        guard !t.own, let u = t.web.url, let html = Pages.text("fill.html") else { return }
        var c = URLComponents(string: "https://\(Pages.host)/fill")!; c.queryItems = [URLQueryItem(name: "for", value: u.absoluteString)]
        c.percentEncodedQuery = c.percentEncodedQuery?.replacingOccurrences(of: "+", with: "%2B")
        let f = make(own: true, run: { [weak t] code in try? await t?.web.evaluateJavaScript(code, in: nil, contentWorld: .defaultClient) })
        f.from = t; show(f); f.web.loadHTMLString(html, baseURL: c.url!)
    }
    func show(_ t: Tab) { if now?.id != t.id { snap() }; now = t; if let u = t.waiting { t.waiting = nil; t.web.load(URLRequest(url: u)) }; refresh() }
    /// Keeps a picture of the page on screen.
    func snap(then done: @escaping () -> Void = {}) {
        guard let t = now, t.web.window != nil, t.web.bounds.width > 0 else { return done() }
        let c = WKSnapshotConfiguration(); c.snapshotWidth = 360; c.afterScreenUpdates = false
        t.web.takeSnapshot(with: c) { [weak t] i, _ in if let i { t?.picture = i }; done() }
    }
    func closeAll() { for t in tabs { t.web.stopLoading() }; tabs = []; now = nil; open(Self.home) }
    func size(_ p: Int) { UserDefaults.standard.set(p, forKey: "size"); for t in tabs where !t.own { t.web.pageZoom = CGFloat(p) / 100 } }
    func forget() async { await WKWebsiteDataStore.default().removeData(ofTypes: WKWebsiteDataStore.allWebsiteDataTypes(), modifiedSince: .distantPast) }
    func close(_ t: Tab) { t.web.stopLoading(); tabs.removeAll { $0.id == t.id }; if now?.id == t.id { now = nil; if let b = t.from, tabs.contains(where: { $0.id == b.id }) { show(b) } else if let l = tabs.last { show(l) } }; if tabs.isEmpty { open(Self.home) }; refresh() }
    private func refresh() { guard let t = now else { shown = ""; return }; shown = t.own ? t.title : (t.web.url?.scheme == "http" ? "Not secure: " : "") + (t.web.url?.host() ?? "") }

    func go(_ text: String) {
        let s = text.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !s.isEmpty else { return }
        var url = s.range(of: "^https?://", options: [.regularExpression, .caseInsensitive]) != nil ? URL(string: s) : nil
        if url == nil, !s.contains(" "), s.range(of: #"^[\w-]+(\.[\w-]+)+(:\d+)?([/?#].*)?$"#, options: .regularExpression) != nil { url = URL(string: "https://" + s) }
        if url == nil { url = Search.now.find(s) }
        guard let url else { return }
        if let t = now, !t.own { t.web.load(URLRequest(url: url)) } else { open(url) }
    }

    // MARK: page scripts

    private func addScripts(to u: WKUserContentController) {
        let on = store.enabledScripts()
        guard on != "[]", let engine = Pages.text("engine.js") else { return }
        u.addScriptMessageHandler(Bridge(store: store, own: false), contentWorld: .defaultClient, name: "thistle")
        // a world of their own: the page can't see the engine, the bridge or what a script keeps
        u.addUserScript(WKUserScript(source: engine + "\nThistlePage.boot(\(on), ThistleBridge);", injectionTime: .atDocumentStart, forMainFrameOnly: true, in: .defaultClient))
    }

    private func scriptsChanged() {
        for t in tabs where !t.own { let u = t.web.configuration.userContentController; u.removeAllUserScripts(); u.removeScriptMessageHandler(forName: "thistle", contentWorld: .defaultClient); addScripts(to: u) }
    }

    func answer(_ s: String?) { let q = question; question = nil; reply = ""; q?.done(s) }
}

extension Browser: WKNavigationDelegate, WKUIDelegate {
    func webView(_ w: WKWebView, decidePolicyFor a: WKNavigationAction, preferences p: WKWebpagePreferences) async -> (WKNavigationActionPolicy, WKWebpagePreferences) {
        p.preferredContentMode = tabs.first { $0.web === w }?.desktop == true ? .desktop : .recommended
        return (await policy(w, a), p)
    }
    private func policy(_ w: WKWebView, _ a: WKNavigationAction) async -> WKNavigationActionPolicy {
        let own = tabs.first { $0.web === w }?.own ?? false
        guard let url = a.request.url else { return .cancel }
        if own { // Thistle's pages never become a website: links open in a new tab
            if url.absoluteString == "thistle:done" { if let t = tabs.first(where: { $0.web === w }) { close(t) }; return .cancel }
            if url.host == Pages.host || url.scheme == "about" || url.scheme == "blob" { return a.shouldPerformDownload ? .download : .allow }
            open(url); return .cancel
        }
        if url.host == Pages.host { return .cancel }
        if ["tel", "mailto", "facetime", "sms"].contains(url.scheme ?? "") { await UIApplication.shared.open(url); return .cancel }
        return a.shouldPerformDownload ? .download : .allow
    }
    func webView(_ w: WKWebView, decidePolicyFor r: WKNavigationResponse) async -> WKNavigationResponsePolicy { r.canShowMIMEType ? .allow : .download }
    func webView(_ w: WKWebView, navigationAction a: WKNavigationAction, didBecome d: WKDownload) { d.delegate = Downloads.shared }
    func webView(_ w: WKWebView, navigationResponse r: WKNavigationResponse, didBecome d: WKDownload) { d.delegate = Downloads.shared }
    func webView(_ w: WKWebView, didFailProvisionalNavigation n: WKNavigation!, withError e: Error) {
        let e = e as NSError
        if e.code == NSURLErrorCancelled || (e.domain == "WebKitErrorDomain" && e.code == 102) { return } // stopped on purpose, or became a download
        guard let url = (e.userInfo[NSURLErrorFailingURLErrorKey] as? URL) ?? w.url, url.host != Pages.host else { return }
        w.loadHTMLString(Oops.page(url, e), baseURL: url)
    }
    func webViewWebContentProcessDidTerminate(_ w: WKWebView) { w.reload() }

    func webView(_ w: WKWebView, createWebViewWith c: WKWebViewConfiguration, for a: WKNavigationAction, windowFeatures f: WKWindowFeatures) -> WKWebView? {
        if tabs.first(where: { $0.web === w })?.own == true { if let u = a.request.url { open(u) }; return nil }
        let t = make(own: false, from: c); t.from = tabs.first { $0.web === w }; show(t); return t.web
    }
    func webViewDidClose(_ w: WKWebView) { if let t = tabs.first(where: { $0.web === w }) { close(t) } }
    private func ask(_ q: Question) { if question != nil { q.done(nil) } else { question = q } }
    func webView(_ w: WKWebView, runJavaScriptAlertPanelWithMessage m: String, initiatedByFrame f: WKFrameInfo, completionHandler h: @escaping () -> Void) { ask(Question(text: m, choice: false, field: false) { _ in h() }) }
    func webView(_ w: WKWebView, runJavaScriptConfirmPanelWithMessage m: String, initiatedByFrame f: WKFrameInfo, completionHandler h: @escaping (Bool) -> Void) { ask(Question(text: m, choice: true, field: false) { h($0 != nil) }) }
    func webView(_ w: WKWebView, runJavaScriptTextInputPanelWithPrompt m: String, defaultText d: String?, initiatedByFrame f: WKFrameInfo, completionHandler h: @escaping (String?) -> Void) { reply = d ?? ""; ask(Question(text: m, choice: true, field: true, done: h)) }
}

/// Saves into Thistle's folder in the Files app.
final class Downloads: NSObject, WKDownloadDelegate {
    static let shared = Downloads()
    func download(_ d: WKDownload, decideDestinationUsing r: URLResponse, suggestedFilename name: String) async -> URL? {
        Self.place(name)
    }
    static func place(_ name: String) -> URL? {
        guard let dir = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask).first else { return nil }
        let safe = (name as NSString).lastPathComponent; var to = dir.appendingPathComponent(safe), n = 2
        while FileManager.default.fileExists(atPath: to.path) { to = dir.appendingPathComponent("\((safe as NSString).deletingPathExtension) \(n).\((safe as NSString).pathExtension)"); n += 1 }
        return to
    }
}
