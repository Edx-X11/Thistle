import SwiftUI
import UniformTypeIdentifiers
import WebKit

/// The pages you've kept, newest first. They stay on this phone, and can come from or go to any other browser as a file.
struct Mark: Codable, Identifiable, Hashable { let url: String, title: String; var id: String { url } }

@MainActor
final class Bookmarks: ObservableObject {
    static let shared = Bookmarks()
    @Published private(set) var all: [Mark] { didSet { UserDefaults.standard.set(try? JSONEncoder().encode(all), forKey: "bookmarks") } }
    private init() { all = UserDefaults.standard.data(forKey: "bookmarks").flatMap { try? JSONDecoder().decode([Mark].self, from: $0) } ?? [] }
    func has(_ u: URL) -> Bool { all.contains { $0.url == u.absoluteString } }
    func flip(_ u: URL, _ title: String) { let s = u.absoluteString; if has(u) { all.removeAll { $0.url == s } } else { all.insert(Mark(url: s, title: title.isEmpty ? s : title), at: 0) } }
    func remove(_ at: IndexSet) { all.remove(atOffsets: at) }
    func remove(_ m: Mark) { all.removeAll { $0 == m } }

    /// Reads the file every browser can save its bookmarks as, and says how many were new.
    func bring(_ html: String) -> Int {
        var have = Set(all.map(\.url)), new: [Mark] = []
        let r = try? NSRegularExpression(pattern: #"<a\s[^>]*?href\s*=\s*"([^"]*)"[^>]*>(.*?)</a>"#, options: [.caseInsensitive, .dotMatchesLineSeparators]), s = html as NSString
        for m in r?.matches(in: html, range: NSRange(location: 0, length: s.length)) ?? [] {
            let u = Self.plain(s.substring(with: m.range(at: 1))), t = Self.plain(s.substring(with: m.range(at: 2)).replacingOccurrences(of: "<[^>]+>", with: "", options: .regularExpression)).trimmingCharacters(in: .whitespacesAndNewlines)
            guard u.range(of: "^https?://.+", options: [.regularExpression, .caseInsensitive]) != nil, URL(string: u) != nil, have.insert(u).inserted else { continue }
            new.append(Mark(url: u, title: t.isEmpty ? u : t))
        }
        if !new.isEmpty { all += new }
        return new.count
    }
    var file: String { "<!DOCTYPE NETSCAPE-Bookmark-file-1>\n<META HTTP-EQUIV=\"Content-Type\" CONTENT=\"text/html; charset=UTF-8\">\n<TITLE>Bookmarks</TITLE>\n<H1>Bookmarks</H1>\n<DL><p>\n" + all.map { "    <DT><A HREF=\"\(escaped($0.url))\">\(escaped($0.title))</A>\n" }.joined() + "</DL><p>\n" }
    private static func plain(_ s: String) -> String { var t = s; for (a, b) in [("&lt;", "<"), ("&gt;", ">"), ("&quot;", "\""), ("&#39;", "'"), ("&#x27;", "'"), ("&amp;", "&")] { t = t.replacingOccurrences(of: a, with: b) }; return t }
}

func escaped(_ s: String) -> String { s.replacingOccurrences(of: "&", with: "&amp;").replacingOccurrences(of: "<", with: "&lt;").replacingOccurrences(of: ">", with: "&gt;").replacingOccurrences(of: "\"", with: "&quot;").replacingOccurrences(of: "'", with: "&#39;") }

struct BookmarkFile: FileDocument {
    static let readableContentTypes = [UTType.html]
    let text: String
    init(text: String) { self.text = text }
    init(configuration c: ReadConfiguration) throws { text = String(decoding: c.file.regularFileContents ?? Data(), as: UTF8.self) }
    func fileWrapper(configuration: WriteConfiguration) throws -> FileWrapper { FileWrapper(regularFileWithContents: Data(text.utf8)) }
}

struct BookmarksView: View {
    @ObservedObject private var marks = Bookmarks.shared
    let browser: Browser
    let done: () -> Void
    @State private var bring = false
    @State private var save = false
    @State private var said: String?
    var body: some View {
        NavigationStack {
            List {
                ForEach(marks.all) { m in
                    Button { if let u = URL(string: m.url) { browser.open(u) }; done() } label: {
                        VStack(alignment: .leading, spacing: 2) { Text(m.title).lineLimit(2).foregroundStyle(Color.ink); Text(URL(string: m.url)?.host() ?? m.url).font(.footnote).foregroundStyle(Color.ink.opacity(0.75)) }
                    }.contextMenu { Button("Remove", systemImage: "trash", role: .destructive) { marks.remove(m) } }
                }.onDelete { marks.remove($0) }
            }
            .overlay { if marks.all.isEmpty { ContentUnavailableView("Nothing here yet", systemImage: "bookmark", description: Text("Open a page you like, then press Add bookmark in the menu. To bring yours from another browser, save its bookmarks as a file first.")) } }
            .navigationTitle("Bookmarks").navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .topBarLeading) { Menu { Button("Bring in from a file") { bring = true }; if !marks.all.isEmpty { Button("Save to a file") { save = true } } } label: { Image(systemName: "ellipsis.circle") }.accessibilityLabel("More") }
                ToolbarItem(placement: .topBarTrailing) { Button("Done", action: done) }
            }
            .fileImporter(isPresented: $bring, allowedContentTypes: [.html, .plainText]) { r in
                guard let u = try? r.get() else { return }
                let open = u.startAccessingSecurityScopedResource(); defer { if open { u.stopAccessingSecurityScopedResource() } }
                guard let d = try? Data(contentsOf: u), d.count < 20_000_000 else { said = "Couldn't read that file."; return }
                let n = marks.bring(String(decoding: d, as: UTF8.self)); said = n == 0 ? "There was nothing new in that file." : n == 1 ? "1 bookmark added." : "\(n) bookmarks added."
            }
            .fileExporter(isPresented: $save, document: BookmarkFile(text: marks.file), contentType: .html, defaultFilename: "Thistle bookmarks") { r in if case .failure = r { said = "Couldn't save the file." } }
            .alert(said ?? "", isPresented: Binding(get: { said != nil }, set: { if !$0 { said = nil } })) { Button("OK") {} }
        }
    }
}

/// The page on A4 sheets, as it would print.
@MainActor
enum PDF {
    private final class Sheets: UIPrintPageRenderer {
        override var paperRect: CGRect { CGRect(x: 0, y: 0, width: 595, height: 842) }
        override var printableRect: CGRect { paperRect.insetBy(dx: 28, dy: 28) }
    }
    static func save(_ web: WKWebView, _ title: String) -> String? {
        let r = Sheets(), d = NSMutableData()
        r.addPrintFormatter(web.viewPrintFormatter(), startingAtPageAt: 0)
        UIGraphicsBeginPDFContextToData(d, r.paperRect, nil)
        let n = min(r.numberOfPages, 500)
        r.prepare(forDrawingPages: NSRange(location: 0, length: n))
        for i in 0..<n { UIGraphicsBeginPDFPage(); r.drawPage(at: i, in: UIGraphicsGetPDFContextBounds()) }
        UIGraphicsEndPDFContext()
        let bad = CharacterSet(charactersIn: "/\\:*?\"<>|").union(.controlCharacters), name = String(title.components(separatedBy: bad).joined(separator: " ").trimmingCharacters(in: .whitespaces).prefix(80))
        guard n > 0, let to = Downloads.place((name.isEmpty ? "Page" : name) + ".pdf"), (try? d.write(to: to, options: .atomic)) != nil else { return nil }
        return to.lastPathComponent
    }
}

/// What you see when a page can't open: what happened, and what to do about it.
enum Oops {
    static func page(_ url: URL, _ e: NSError) -> String {
        let site = url.host() ?? "This page", t: String, s: String
        switch e.code {
        case NSURLErrorNotConnectedToInternet, NSURLErrorDataNotAllowed: t = "You're offline"; s = "Check your Wi-Fi or mobile data, then try again."
        case NSURLErrorCannotFindHost, NSURLErrorDNSLookupFailed: t = "Can't find \(site)"; s = "Check the address for typos. If it's right, your connection may be down."
        case NSURLErrorTimedOut: t = "\(site) took too long"; s = "It may be busy, or your connection may be slow."
        case NSURLErrorCannotConnectToHost, NSURLErrorNetworkConnectionLost: t = "\(site) isn't answering"; s = "It may be down for a while. Try again in a few minutes."
        case NSURLErrorHTTPTooManyRedirects: t = "\(site) keeps sending you in circles"; s = "Clearing browsing data in Settings sometimes helps."
        case NSURLErrorSecureConnectionFailed, NSURLErrorServerCertificateUntrusted, NSURLErrorServerCertificateHasBadDate, NSURLErrorServerCertificateNotYetValid, NSURLErrorServerCertificateHasUnknownRoot: t = "This may not be \(site)"; s = "It couldn't prove who it is, so Thistle didn't open it. If your phone's date is wrong, put that right first. Public Wi-Fi with a sign-in page can also cause this."
        default: t = "Can't open \(site)"; s = e.localizedDescription
        }
        return "<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width'><meta name=color-scheme content='light dark'><title>\(escaped(t))</title><style>body{font:17px/1.55 -apple-system,sans-serif;margin:0;min-height:88vh;display:grid;align-content:center;padding:32px 24px;background:#fbf4f5;color:#3a2430}h1{font-size:26px;line-height:1.25;margin:0 0 12px;overflow-wrap:anywhere}p{margin:0}a{display:inline-block;margin-top:28px;padding:14px 24px;border-radius:14px;background:#9e475c;color:#fff;font-weight:700;text-decoration:none}@media(prefers-color-scheme:dark){body{background:#160c12;color:#f1dfe3}a{background:#e7a3ad;color:#160c12}}</style><main><h1>\(escaped(t))</h1><p>\(escaped(s))</p><a href='\(escaped(url.absoluteString))'>Try again</a></main></html>"
    }
}
