import SwiftUI
import WebKit

enum Role: String, CaseIterable {
    case cashier, terminal
    var path: String { self == .cashier ? "/" : "/terminal" }
    var title: String { self == .cashier ? "Kasse" : "Terminal" }
}

/// The app's own pages. Without one of them the shop is visible.
enum Page { case server, role, pin, locking, offline, askPin, menu }

/// What the parents chose on this device, and the shop from the server.
@MainActor
final class Shop: NSObject, ObservableObject {
    @Published private(set) var page: Page?
    @Published private(set) var webView: WKWebView?
    @Published private(set) var server: Server? { didSet { store.set(try? JSONEncoder().encode(server), forKey: "server") } }
    @Published private(set) var role: Role? { didSet { store.set(role?.rawValue, forKey: "role"); AppDelegate.turn(for: role) } }

    private let store = UserDefaults.standard
    private var pin: String? { didSet { store.set(pin, forKey: "pin") } }
    private var broken = false // the shop could not be loaded. Once it was, it reconnects by itself
    private var misses = 0

    override init() {
        super.init()
        server = store.data(forKey: "server").flatMap { try? JSONDecoder().decode(Server.self, from: $0) }
        role = store.string(forKey: "role").flatMap(Role.init)
        pin = store.string(forKey: "pin")
        UIApplication.shared.isIdleTimerDisabled = true
        next()
        Task { await watch() }
    }

    // MARK: First start: server, role, PIN, then the shop

    func next() {
        if server == nil { page = .server } else if role == nil { page = .role } else if pin == nil { page = .pin } else { open() }
    }

    func use(_ server: Server) { self.server = server; close(); next() }
    func use(_ role: Role) { self.role = role; close(); next() }

    func use(pin: String) {
        let first = self.pin == nil
        self.pin = pin
        if first { page = .locking } else { next() }
    }

    func show(_ page: Page) { self.page = page }

    // MARK: The shop

    func open() {
        guard let server, let role, let home = URL(string: server.address + role.path) else { return next() }
        if webView == nil {
            broken = false
            let setup = WKWebViewConfiguration()
            setup.allowsInlineMediaPlayback = true
            setup.mediaTypesRequiringUserActionForPlayback = [] // sounds without a first tap
            setup.preferences.isTextInteractionEnabled = false
            // The same bridge as in the Android app
            setup.userContentController.addUserScript(WKUserScript(
                source: "window.SupermarktApp = { keepAwake: (on) => webkit.messageHandlers.keepAwake.postMessage(on) };",
                injectionTime: .atDocumentStart, forMainFrameOnly: true))
            setup.userContentController.add(Bridge(), name: "keepAwake")
            let view = WKWebView(frame: .zero, configuration: setup)
            view.navigationDelegate = self
            view.allowsLinkPreview = false
            view.scrollView.isScrollEnabled = false
            view.scrollView.contentInsetAdjustmentBehavior = .never
            view.isOpaque = false
            view.backgroundColor = .clear
            #if DEBUG
            view.isInspectable = true
            #endif
            view.load(URLRequest(url: home, timeoutInterval: 8))
            webView = view
        }
        page = nil
    }

    var takesKeys: Bool { page == nil && webView != nil }

    func type(_ key: UIKey) {
        let name = switch key.keyCode {
        case .keyboardReturnOrEnter, .keypadEnter: "Enter"
        case .keyboardTab: "Tab"
        default: key.characters
        }
        // Shift alone, arrows and shortcuts are no part of a code
        let written = name.count == 1 && name >= " " && key.modifierFlags.isDisjoint(with: [.control, .command])
        guard written || ["Enter", "Tab"].contains(name), let text = try? JSONEncoder().encode(name) else { return }
        webView?.evaluateJavaScript("document.body.dispatchEvent(new KeyboardEvent('keydown', { key: \(String(decoding: text, as: UTF8.self)), bubbles: true, cancelable: true }))")
    }

    private func close() { webView = nil }

    // MARK: No connection. The page shows a sign itself, but it cannot know a new address of the server

    private func watch() async {
        while true {
            try? await Task.sleep(for: .seconds(page == .offline ? 4 : 15))
            guard UIApplication.shared.applicationState == .active, let server, webView != nil, page == nil || page == .offline else { continue }
            var answer = await ServerFinder.check(server.address)
            if answer == nil, page == .offline { answer = await searchAgain(server) }
            guard self.server == server else { continue } // changed meanwhile
            if let answer {
                misses = 0
                if answer != server { self.server = answer }
                if answer.address != server.address || broken { close() }
                if page == .offline || (webView == nil && page == nil) { open() }
            } else {
                misses += 1
                if misses >= 2, page == nil { page = .offline }
            }
        }
    }

    /// Routers hand out new addresses. The shop with the same name is ours, but only if there is just one.
    private func searchAgain(_ server: Server) async -> Server? {
        var found = Set<Server>()
        for await other in ServerFinder.search(limit: 1000) where other.name == server.name { found.insert(other) }
        return found.count == 1 ? found.first : nil
    }

    private func fail() {
        broken = true
        if page == nil { page = .offline }
    }

    // MARK: The way to the menu, for parents only

    private var wrongPins = 0
    private var lockedUntil = Date.distantPast

    func askPin() { if webView != nil, page == nil || page == .offline { page = .askPin } }

    /// Opens the menu, or tells why not.
    func enter(pin: String) -> String? {
        let wait = lockedUntil.timeIntervalSinceNow
        if wait > 0 { return "Zu oft falsch. Bitte \(Int(wait) + 1) Sekunden warten." }
        if pin == self.pin { wrongPins = 0; page = .menu; return nil }
        wrongPins += 1
        guard wrongPins % 5 == 0 else { return "Falsche PIN." }
        lockedUntil = Date(timeIntervalSinceNow: 60)
        return "Zu oft falsch. Bitte eine Minute warten."
    }
}

extension Shop: WKNavigationDelegate {
    // The app shows this page and nothing else, there is no way back from others
    func webView(_ webView: WKWebView, decidePolicyFor action: WKNavigationAction) async -> WKNavigationActionPolicy {
        action.navigationType == .linkActivated || action.navigationType == .formSubmitted ? .cancel : .allow
    }

    func webView(_ webView: WKWebView, decidePolicyFor response: WKNavigationResponse) async -> WKNavigationResponsePolicy {
        guard response.isForMainFrame, let status = (response.response as? HTTPURLResponse)?.statusCode, status >= 400 else { return .allow }
        fail()
        return .cancel
    }

    func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation?, withError error: Error) {
        if webView === self.webView { fail() }
    }

    func webViewWebContentProcessDidTerminate(_ webView: WKWebView) { webView.reload() }
}

/// What the pages of the server may ask the app for.
private final class Bridge: NSObject, WKScriptMessageHandler {
    func userContentController(_ controller: WKUserContentController, didReceive message: WKScriptMessage) {
        UIApplication.shared.isIdleTimerDisabled = message.body as? Bool ?? true
    }
}
