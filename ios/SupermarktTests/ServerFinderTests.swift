import Testing
@testable import Supermarkt

struct ServerFinderTests {
    @Test(arguments: [
        ("192.168.1.50", "http://192.168.1.50"),
        (" 192.168.1.50:8080/ ", "http://192.168.1.50:8080"),
        ("http://192.168.1.50/terminal", "http://192.168.1.50"),
        ("HTTPS://Supermarkt.local", "https://supermarkt.local"),
        ("raspberrypi.local", "http://raspberrypi.local"),
    ])
    func addressesAsParentsTypeThem(typed: String, address: String) {
        #expect(ServerFinder.normalize(typed) == address)
    }

    @Test(arguments: ["", "   ", "der laden", "ftp://192.168.1.50", "http://", "javascript:alert(1)"])
    func nonsenseIsRefused(typed: String) {
        #expect(ServerFinder.normalize(typed) == nil)
    }

    @Test func wholeNetwork() {
        let usual = ServerFinder.neighbours(of: "192.168.1.50", bits: 24)
        #expect(usual.count == 254 && usual.first == "192.168.1.1" && usual.last == "192.168.1.254")
        let wide = ServerFinder.neighbours(of: "192.168.21.4", bits: 23)
        #expect(wide.count == 510 && wide.prefix(255).allSatisfy { $0.hasPrefix("192.168.21.") } && wide.contains("192.168.20.1"))
    }

    @Test(arguments: [("10.1.2.3", "10.1.2.", "10.1.255.254"), ("172.20.0.9", "172.20.0.", "172.20.77.1"), ("192.168.5.5", "192.168.5.", "192.168.200.10")])
    func everyPrivateRange(own: String, close: String, other: String) {
        let big = ServerFinder.neighbours(of: own, bits: 8)
        #expect(big.count == 65534 && big.prefix(254).allSatisfy { $0.hasPrefix(close) } && big.contains(other))
    }
}
