import SwiftUI
import WebKit

@main
final class AppDelegate: UIResponder, UIApplicationDelegate {
    private static var allowed = UIInterfaceOrientationMask.all

    func application(_ application: UIApplication, supportedInterfaceOrientationsFor window: UIWindow?) -> UIInterfaceOrientationMask { Self.allowed }

    /// iPhones hold the cashier across and the terminal upright. iPads turn as they like, the pages fit both ways.
    @MainActor static func turn(for role: Role?) {
        guard UIDevice.current.userInterfaceIdiom == .phone, let role else { return }
        allowed = role == .cashier ? .landscape : .portrait
        for case let scene as UIWindowScene in UIApplication.shared.connectedScenes {
            scene.keyWindow?.rootViewController?.setNeedsUpdateOfSupportedInterfaceOrientations()
            scene.requestGeometryUpdate(.iOS(interfaceOrientations: allowed))
        }
    }
}

/// Named in Info.plist.
final class SceneDelegate: UIResponder, UIWindowSceneDelegate {
    var window: UIWindow?

    func scene(_ scene: UIScene, willConnectTo session: UISceneSession, options: UIScene.ConnectionOptions) {
        guard let scene = scene as? UIWindowScene else { return }
        let shop = Shop()
        let window = ShopWindow(windowScene: scene)
        window.shop = shop
        window.rootViewController = UIHostingController(rootView: Root(shop: shop))
        window.makeKeyAndVisible()
        self.window = window
    }
}

/// Hands every key of a hand scanner to the shop. iOS itself does so only sometimes, depending on what it thinks is focused.
/// Also sees every touch, so the parents' corner works above the shop without covering it.
private final class ShopWindow: UIWindow {
    weak var shop: Shop?
    private var held: UITouch?

    /// Three seconds in the top left corner. A finger drifts a little meanwhile, a normal long press would give up then.
    private func watchCorner(_ event: UIEvent) {
        for touch in event.allTouches ?? [] {
            let spot = touch.location(in: self)
            switch touch.phase {
            case .began where spot.x < 100 && spot.y < max(50, safeAreaInsets.top):
                letGo()
                held = touch
                perform(#selector(openMenu), with: nil, afterDelay: 3)
            case .ended where touch == held, .cancelled where touch == held, .moved where touch == held && (spot.x > 160 || spot.y > 110):
                letGo()
            default: break
            }
        }
    }

    private func letGo() {
        held = nil
        NSObject.cancelPreviousPerformRequests(withTarget: self, selector: #selector(openMenu), object: nil)
    }

    @objc private func openMenu() { shop?.askPin() }

    override func sendEvent(_ event: UIEvent) {
        if event.type == .touches { watchCorner(event) }
        let keys = (event as? UIPressesEvent)?.allPresses.filter { $0.key != nil } ?? []
        guard !keys.isEmpty, let shop, shop.takesKeys else { return super.sendEvent(event) }
        for key in keys where key.phase == .began { key.key.map(shop.type) }
    }
}

struct Root: View {
    @ObservedObject var shop: Shop

    var body: some View {
        ZStack(alignment: .topLeading) {
            Color.sky.ignoresSafeArea()
            if let webView = shop.webView, shop.page == nil {
                WebPage(view: webView).id(ObjectIdentifier(webView)).ignoresSafeArea()
            }
            if let page = shop.page { PageView(page: page).environmentObject(shop) } // the shop keeps its state meanwhile
            if shop.page == nil || shop.page == .offline {
                // For VoiceOver only, fingers are seen by ShopWindow
                Color.clear.frame(width: 72, height: 40).ignoresSafeArea().allowsHitTesting(false)
                    .accessibilityLabel("Eltern-Menü").accessibilityAddTraits(.isButton).accessibilityAction { shop.askPin() }
            }
        }
        .statusBarHidden()
        .persistentSystemOverlays(.hidden)
        .defersSystemGestures(on: .all) // one swipe from the edge is not enough to leave
        .preferredColorScheme(.light)
    }
}

private struct WebPage: UIViewRepresentable {
    let view: WKWebView
    func makeUIView(context: Context) -> WKWebView { view }
    func updateUIView(_ view: WKWebView, context: Context) {}
}
