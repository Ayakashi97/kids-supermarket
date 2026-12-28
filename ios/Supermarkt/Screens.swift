import SwiftUI

// Same colors as the parents' pages of the server
extension Color {
    static let sky = Color(red: 0.851, green: 0.910, blue: 0.933)
    fileprivate static let ink = Color(red: 0.133, green: 0.157, blue: 0.173)
    fileprivate static let grey = Color(red: 0.333, green: 0.388, blue: 0.424)
    fileprivate static let plain = Color(red: 0.867, green: 0.902, blue: 0.918)
    fileprivate static let green = Color(red: 0.114, green: 0.541, blue: 0.251)
    fileprivate static let warning = Color(red: 0.702, green: 0.141, blue: 0.122)
    fileprivate static let roof = Color(red: 0.847, green: 0.196, blue: 0.184)
}

struct PageView: View {
    @EnvironmentObject private var shop: Shop
    let page: Page

    var body: some View {
        ZStack(alignment: .top) {
            Color.sky.ignoresSafeArea()
            GeometryReader { space in
                ScrollView {
                    VStack(alignment: .leading, spacing: 12) { content }
                        .padding(24)
                        .frame(maxWidth: 460, alignment: .leading)
                        .background(.white, in: .rect(cornerRadius: 20))
                        .padding(16)
                        .padding(.top, 32)
                        .frame(maxWidth: .infinity, minHeight: space.size.height)
                }
                .scrollBounceBehavior(.basedOnSize)
            }
            Awning().frame(height: 40).ignoresSafeArea()
        }
        .foregroundStyle(Color.ink)
        .task(id: page) {
            // Forgotten, or opened by a child
            guard page == .askPin || page == .menu else { return }
            try? await Task.sleep(for: .seconds(60))
            if !Task.isCancelled { shop.open() }
        }
    }

    @ViewBuilder private var content: some View {
        switch page {
        case .server: ChooseServer()
        case .role:
            Title("Was ist dieses Gerät?")
            Note("Das Tablet ist meist die Kasse, ein Handy das Terminal zum Bezahlen.")
            ForEach(Role.allCases, id: \.self) { role in Button(role.title) { shop.use(role) }.buttonStyle(.shop(main: true)) }
        case .pin:
            Title("PIN für diese App")
            Note("Damit öffnen nur Eltern das Menü der App. Dazu später drei Sekunden oben links auf die Markise drücken.")
            PinPad(visible: true) { shop.use(pin: $0) }
        case .locking: Locking()
        case .offline:
            Title("Der Laden ist gerade zu")
            ProgressView().controlSize(.large).frame(maxWidth: .infinity)
            Note("Es geht von allein weiter, sobald der Server wieder da ist.")
            Note("Für Eltern: Läuft der Server, und ist das WLAN an? Drei Sekunden oben links drücken öffnet das Menü.")
        case .askPin: AskPin()
        case .menu:
            Title("Für Eltern")
            Note("Verbunden mit \(shop.server?.address.components(separatedBy: "://").last ?? "")")
            Button("Zurück zum Laden") { shop.open() }.buttonStyle(.shop(main: true))
            Button("Anderer Server") { shop.show(.server) }.buttonStyle(.shop())
            Button("Kasse oder Terminal (jetzt \(shop.role?.title ?? ""))") { shop.show(.role) }.buttonStyle(.shop())
            Button("Kind in der App halten") { shop.show(.locking) }.buttonStyle(.shop())
            Button("PIN ändern") { shop.show(.pin) }.buttonStyle(.shop())
        }
    }
}

private struct ChooseServer: View {
    @EnvironmentObject private var shop: Shop
    @Environment(\.scenePhase) private var phase
    @State private var found: [Server] = []
    @State private var searching = true
    @State private var round = 0
    @State private var input = ""
    @State private var error: String?

    var body: some View {
        Title("Wo ist der Laden?")
        Note(searching ? "Suche im WLAN …" : found.isEmpty ? "Nichts gefunden. Läuft der Server, und ist das Gerät im selben WLAN?" : "Antippen, dann geht es weiter.")
            .task(id: round) {
                searching = true
                for await server in ServerFinder.search() where !found.contains(server) { found.append(server) }
                if !Task.isCancelled { searching = false }
            }
            // iOS asks for the local network during the first search, which finds nothing until then
            .onChange(of: phase) { _, now in if now == .active, found.isEmpty { round += 1 } }
        ForEach(found, id: \.self) { server in
            Button("\(server.name)\n\(server.address.components(separatedBy: "://").last ?? "")") { shop.use(server) }.buttonStyle(.shop(main: true))
        }
        if searching { ProgressView().controlSize(.large).frame(maxWidth: .infinity) } else {
            Button("Nochmal suchen") { round += 1 }.buttonStyle(.shop())
            if found.isEmpty {
                Note("Darf die App das lokale Netzwerk nutzen?")
                Button("iOS-Einstellungen öffnen") { UIApplication.shared.open(URL(string: UIApplication.openSettingsURLString)!) }.buttonStyle(.shop())
            }
        }
        Note("Oder die Adresse eingeben, zum Beispiel 192.168.1.50")
        if let error { Text(error).font(.callout.bold()).foregroundStyle(Color.warning) }
        TextField("Adresse des Servers", text: $input)
            .textInputAutocapitalization(.never).autocorrectionDisabled().keyboardType(.URL).submitLabel(.go)
            .padding(14).background(RoundedRectangle(cornerRadius: 12).stroke(Color.plain, lineWidth: 2))
            .onSubmit(connect)
        Button("Verbinden", action: connect).buttonStyle(.shop())
        if shop.server != nil { Button("Zurück") { shop.next() }.buttonStyle(.shop()) }
    }

    private func connect() {
        error = nil
        guard let address = ServerFinder.normalize(input) else { error = "Das ist keine Adresse."; return }
        Task {
            if let server = await ServerFinder.check(address) { shop.use(server) } else { error = "Unter \(address) antwortet kein Laden." }
        }
    }
}

/// Apps cannot lock an iPad themselves, only parents can.
private struct Locking: View {
    @EnvironmentObject private var shop: Shop
    @State private var locked = UIAccessibility.isGuidedAccessEnabled

    var body: some View {
        Title("Kind in der App halten")
        Note(locked ? "Der Geführte Zugriff läuft. Das Kind kommt nicht hinaus." : "Das macht iOS mit dem „Geführten Zugriff“. Einmal einrichten:")
            .onReceive(NotificationCenter.default.publisher(for: UIAccessibility.guidedAccessStatusDidChangeNotification)) { _ in
                locked = UIAccessibility.isGuidedAccessEnabled
            }
        if !locked {
            Text("1. **Einstellungen → Bedienungshilfen → Geführter Zugriff** einschalten.\n2. Dort unter **Codeeinstellungen** einen Code festlegen.")
            Note("Dann jedes Mal vor dem Spielen:")
            Text("3. Im Laden die obere Taste oder die Home-Taste **dreimal schnell drücken** und **Starten** antippen.")
            Note("Zum Beenden wieder dreimal drücken und den Code eingeben.")
        }
        Button("Zum Laden") { shop.open() }.buttonStyle(.shop(main: true))
    }
}

private struct AskPin: View {
    @EnvironmentObject private var shop: Shop
    @State private var error: String?

    var body: some View {
        Title("Für Eltern")
        Note("PIN dieser App eingeben")
        if let error { Text(error).font(.callout.bold()).foregroundStyle(Color.warning) }
        PinPad(visible: false) { error = shop.enter(pin: $0) }
        Button("Zurück") { shop.open() }.buttonStyle(.shop())
    }
}

/// Four digits, onPin gets the finished number.
private struct PinPad: View {
    let visible: Bool
    let onPin: (String) -> Void
    @State private var pin = ""

    var body: some View {
        Text((0..<4).map { $0 >= pin.count ? "○" : visible ? String(Array(pin)[$0]) : "●" }.joined(separator: " "))
            .font(.largeTitle).frame(maxWidth: .infinity).accessibilityLabel("\(pin.count) von 4 Ziffern")
        LazyVGrid(columns: Array(repeating: GridItem(spacing: 8), count: 3), spacing: 8) {
            ForEach(["1", "2", "3", "4", "5", "6", "7", "8", "9", "", "0", "⌫"], id: \.self) { key in
                if key.isEmpty { Color.clear } else {
                    Button(key) { press(key) }.buttonStyle(.shop()).accessibilityLabel(key == "⌫" ? "Löschen" : key)
                }
            }
        }
    }

    private func press(_ key: String) {
        if key == "⌫" { pin = String(pin.dropLast()); return }
        guard pin.count < 4 else { return }
        pin += key
        guard pin.count == 4 else { return }
        Task {
            try? await Task.sleep(for: .milliseconds(150)) // the last digit stays visible for a moment
            let done = pin
            pin = ""
            onPin(done)
        }
    }
}

/// The striped roof of the shop, on top of every page.
private struct Awning: View {
    var body: some View {
        Canvas { canvas, size in
            for (i, x) in stride(from: 0, to: size.width, by: 59).enumerated() {
                canvas.fill(Path(CGRect(x: x, y: 0, width: 59, height: size.height)), with: .color(i % 2 == 0 ? .roof : .white))
            }
            canvas.fill(Path(CGRect(x: 0, y: size.height * 0.85, width: size.width, height: size.height * 0.15)), with: .color(.black.opacity(0.22)))
        }
        .accessibilityHidden(true)
    }
}

private struct Title: View {
    let text: String
    init(_ text: String) { self.text = text }
    var body: some View { Text(text).font(.title2.bold()).accessibilityAddTraits(.isHeader) }
}

private struct Note: View {
    let text: String
    init(_ text: String) { self.text = text }
    var body: some View { Text(text).font(.callout).foregroundStyle(Color.grey).fixedSize(horizontal: false, vertical: true) }
}

private struct ShopButton: ButtonStyle {
    let main: Bool
    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .font(.title3.bold()).multilineTextAlignment(.center).fixedSize(horizontal: false, vertical: true)
            .foregroundStyle(main ? Color.white : .ink)
            .padding(.horizontal, 8).padding(.vertical, 6)
            .frame(maxWidth: .infinity, minHeight: 56)
            .background(main ? Color.green : .plain, in: .rect(cornerRadius: 14))
            .opacity(configuration.isPressed ? 0.7 : 1)
    }
}

extension ButtonStyle where Self == ShopButton {
    fileprivate static func shop(main: Bool = false) -> ShopButton { ShopButton(main: main) }
}
