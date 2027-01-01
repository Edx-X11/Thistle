import Foundation
import WebKit

/// What extensions keep in browser.storage on the desktop: JSON text by key, in one protected file.
@MainActor
final class Store {
    private var all: [String: String]
    private let file: URL
    var changed: () -> Void = {}
    private(set) var logs: [[String: Any]] = []

    init() {
        let dir = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0]
        try? FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        file = dir.appendingPathComponent("thistle.json")
        all = (try? JSONDecoder().decode([String: String].self, from: Data(contentsOf: file))) ?? [:]
    }
    func get(_ k: String) -> String? { all[k] }
    var everything: [String: String] { all }
    func set(_ new: [String: String?]) throws {
        for (k, v) in new { all[k] = v }
        try JSONEncoder().encode(all).write(to: file, options: [.atomic, .completeFileProtection])
        if new.keys.contains("scripts") { changed() }
    }
    func log(_ l: [String: Any]) { logs.append(l); if logs.count > 500 { logs.removeFirst() } }
    func clearLogs() { logs = [] }

    private var scripts: [[String: Any]] { (try? JSONSerialization.jsonObject(with: Data((all["scripts"] ?? "[]").utf8))) as? [[String: Any]] ?? [] }
    func script(_ id: String) -> [String: Any]? { scripts.first { $0["id"] as? String == id && $0["enabled"] as? Bool == true } }
    func enabledScripts() -> String {
        let on = scripts.filter { $0["enabled"] as? Bool == true }.map { s in s.filter { ["id", "name", "match", "exclude", "net", "run", "code"].contains($0.key) } }
        guard !on.isEmpty, let d = try? JSONSerialization.data(withJSONObject: on) else { return "[]" }
        return String(decoding: d, as: UTF8.self).replacingOccurrences(of: "\u{2028}", with: "\\u2028").replacingOccurrences(of: "\u{2029}", with: "\\u2029")
    }
}

/// Answers messages from Thistle's own pages (everything) and from page scripts (their own values, and the sites they list).
@MainActor
final class Bridge: NSObject, WKScriptMessageHandlerWithReply {
    private let store: Store, own: Bool
    /// Runs code in the page that Fill password was pressed on. Only that one page of Thistle's is given this.
    var run: ((String) async -> Any?)?
    init(store: Store, own: Bool) { self.store = store; self.own = own }

    func userContentController(_ c: WKUserContentController, didReceive m: WKScriptMessage) async -> (Any?, String?) {
        guard m.frameInfo.isMainFrame, let b = m.body as? [String: Any], let op = b["op"] as? String else { return (nil, "bad message") }
        if own { guard m.frameInfo.securityOrigin.host == Pages.host else { return (nil, "not allowed") }; return await page(op, b) }
        return await script(op, b)
    }

    private func page(_ op: String, _ b: [String: Any]) async -> (Any?, String?) {
        switch op {
        case "all": return (store.everything, nil)
        case "set":
            guard let v = b["values"] as? [String: Any] else { return (nil, "bad values") }
            do { try store.set(v.mapValues { $0 as? String }); return (true, nil) } catch { return (nil, "Couldn't save: \(error.localizedDescription)") }
        case "run":
            guard let run, let code = b["code"] as? String else { return (nil, "not allowed") }
            return (await run(code) ?? NSNull(), nil)
        case "logs": return (store.logs, nil)
        case "clear-logs": store.clearLogs(); return (true, nil)
        case "fetch":
            guard let u = (b["url"] as? String).flatMap(URL.init(string:)) else { return (["error": "That isn't an address."], nil) }
            return (await fetch(u, "GET", [:], nil, allowed: { _ in true }), nil)
        default: return (nil, "unknown")
        }
    }

    private func script(_ op: String, _ b: [String: Any]) async -> (Any?, String?) {
        guard let id = b["script"] as? String, let s = store.script(id) else { return (nil, "That script is off.") }
        let pre = "v:\(id):"
        switch op {
        case "store.get": return (store.get(pre + (b["key"] as? String ?? "")).flatMap(Self.plain) ?? NSNull(), nil)
        case "store.set":
            do { try store.set([pre + (b["key"] as? String ?? ""): (b["value"] as? String).map(Self.quoted)]); return (true, nil) } catch { return (nil, "Couldn't save.") }
        case "store.keys": return (store.everything.keys.filter { $0.hasPrefix(pre) }.map { String($0.dropFirst(pre.count)) }, nil)
        case "log": store.log(["at": Date().timeIntervalSince1970 * 1000, "name": s["name"] ?? "", "level": b["level"] ?? "", "text": b["text"] ?? "", "url": b["url"] ?? ""]); return (true, nil)
        case "http":
            guard let u = (b["url"] as? String).flatMap(URL.init(string:)) else { return (["error": "That isn't an address."], nil) }
            let net = s["net"] as? [String] ?? []
            return (await fetch(u, b["method"] as? String ?? "GET", b["headers"] as? [String: String] ?? [:], b["body"] as? String, allowed: { Self.allowed($0, net) }), nil)
        default: return (nil, "unknown")
        }
    }
    // values are kept as JSON, the way browser.storage keeps them
    private static func quoted(_ s: String) -> String { (try? JSONEncoder().encode(s)).map { String(decoding: $0, as: UTF8.self) } ?? "\"\"" }
    private static func plain(_ s: String) -> String? { try? JSONDecoder().decode(String.self, from: Data(s.utf8)) }
    nonisolated static func allowed(_ u: URL, _ net: [String]) -> Bool {
        guard ["http", "https"].contains(u.scheme ?? ""), let h = u.host()?.lowercased() else { return false }
        return net.contains { $0.hasPrefix("*.") ? h == $0.dropFirst(2) || h.hasSuffix($0.dropFirst(1)) : h == $0 }
    }

    private func fetch(_ u: URL, _ method: String, _ headers: [String: String], _ body: String?, allowed: @escaping @Sendable (URL) -> Bool) async -> [String: Any] {
        guard ["http", "https"].contains(u.scheme ?? ""), allowed(u) else { return ["error": "This script may not talk to \(u.host() ?? "that site")."] }
        var r = URLRequest(url: u, timeoutInterval: 30); r.httpMethod = method; r.httpBody = body?.data(using: .utf8); r.httpShouldHandleCookies = false
        for (k, v) in headers { r.setValue(v, forHTTPHeaderField: k) }
        do {
            let (d, resp) = try await URLSession(configuration: .ephemeral, delegate: Redirects(allowed: allowed), delegateQueue: nil).data(for: r)
            guard let h = resp as? HTTPURLResponse, d.count < 20_000_000 else { return ["error": "That answer is too big (over 20 MB)."] }
            let cs = h.textEncodingName.map { CFStringConvertEncodingToNSStringEncoding(CFStringConvertIANACharSetNameToEncoding($0 as CFString)) }
            let text = cs.flatMap { String(data: d, encoding: String.Encoding(rawValue: $0)) } ?? String(decoding: d, as: UTF8.self)
            var hs: [String: String] = [:]; for (k, v) in h.allHeaderFields { hs["\(k)".lowercased()] = "\(v)" }
            return ["status": h.statusCode, "text": text, "headers": hs, "url": h.url?.absoluteString ?? u.absoluteString]
        } catch { return ["error": "Can't reach \(u.host() ?? "that site"): \(error.localizedDescription)"] }
    }
}

/// Stops a listed site from passing a script on to one it didn't list.
private final class Redirects: NSObject, URLSessionTaskDelegate {
    let allowed: @Sendable (URL) -> Bool
    init(allowed: @escaping @Sendable (URL) -> Bool) { self.allowed = allowed }
    func urlSession(_ s: URLSession, task: URLSessionTask, willPerformHTTPRedirection r: HTTPURLResponse, newRequest n: URLRequest) async -> URLRequest? { n.url.map(allowed) == true ? n : nil }
}
