import Foundation

struct Server: Codable, Hashable {
    var address: String
    var name: String
}

/// Finds the shop in the home network. Same rules as ServerFinder.kt of the Android app.
enum ServerFinder {
    /// What parents type, as a base address: "192.168.1.50", "pi.local:8080", "http://…/terminal". Nil if it cannot be one.
    static func normalize(_ input: String) -> String? {
        let text = input.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !text.contains(" "), let parts = URLComponents(string: text.contains("://") ? text : "http://\(text)"),
              let scheme = parts.scheme?.lowercased(), ["http", "https"].contains(scheme),
              let host = parts.host?.lowercased(), !host.isEmpty else { return nil }
        return "\(scheme)://\(host)\(parts.port.map { ":\($0)" } ?? "")"
    }

    /// Asks an address whether it is a shop.
    static func check(_ address: String, timeout: TimeInterval = 3) async -> Server? {
        struct Answer: Decodable { let service: String; let shop_name: String? }
        guard let url = URL(string: "\(address)/api/health") else { return nil }
        let request = URLRequest(url: url, cachePolicy: .reloadIgnoringLocalCacheData, timeoutInterval: timeout)
        guard let (data, response) = try? await URLSession.shared.data(for: request),
              let answer = try? JSONDecoder().decode(Answer.self, from: data), answer.service == "kinder-supermarkt-backend",
              // With HTTPS switched on, the server sent us to its other address
              let final = response.url.flatMap({ normalize($0.absoluteString) }) else { return nil }
        return Server(address: final, name: answer.shop_name ?? "Kinder-Supermarkt")
    }

    /// All addresses of the network we are in, the closest ones first. Works in every private range,
    /// because it starts from our own address and the size of the network the router told us.
    static func neighbours(of own: String, bits: Int) -> [String] {
        let number = own.split(separator: ".").compactMap { UInt32($0) }.reduce(0) { $0 << 8 | $1 }
        // shortcut: 65534 addresses at most, more would take hours. Whoever has such a network types the address
        let size = UInt32(1) << (32 - min(max(bits, 16), 30))
        let first = number & ~(size - 1)
        func distance(_ n: UInt32) -> Int { abs(Int(n >> 8) - Int(number >> 8)) }
        return (first + 1 ..< first + size - 1).sorted { (distance($0), $0) < (distance($1), $1) }
            .map { "\($0 >> 24).\($0 >> 16 & 255).\($0 >> 8 & 255).\($0 & 255)" }
    }

    /// Asks the network we are in and reports every shop as soon as it answers.
    /// Ends when everybody was asked, or after the closest thousand if one of them was a shop.
    static func search(limit: Int = .max) -> AsyncStream<Server> {
        AsyncStream { stream in
            let work = Task {
                await withTaskGroup(of: Server?.self) { group in
                    var waiting = ownNetworks().flatMap { neighbours(of: $0.address, bits: $0.bits).prefix(limit) }[...]
                    var asked = 0
                    var found = false
                    func askNext() {
                        guard !(found && asked > 1000), let host = waiting.popFirst() else { return }
                        asked += 1
                        group.addTask { await check("http://\(host)", timeout: 2.5) }
                    }
                    for _ in 0..<128 { askNext() }
                    for await server in group {
                        if Task.isCancelled { return group.cancelAll() }
                        if let server { found = true; stream.yield(server) }
                        askNext()
                    }
                }
                stream.finish()
            }
            stream.onTermination = { _ in work.cancel() }
        }
    }

    /// Our addresses in the WLAN or at the cable, and how many bits of each name the network.
    private static func ownNetworks() -> [(address: String, bits: Int)] {
        var list: UnsafeMutablePointer<ifaddrs>?
        guard getifaddrs(&list) == 0 else { return [] }
        defer { freeifaddrs(list) }
        return sequence(first: list, next: { $0?.pointee.ifa_next }).compactMap { entry in
            guard let interface = entry?.pointee, let address = interface.ifa_addr, address.pointee.sa_family == UInt8(AF_INET),
                  let mask = interface.ifa_netmask, String(cString: interface.ifa_name).hasPrefix("en") else { return nil }
            var name = [CChar](repeating: 0, count: Int(NI_MAXHOST))
            guard getnameinfo(address, socklen_t(address.pointee.sa_len), &name, socklen_t(name.count), nil, 0, NI_NUMERICHOST) == 0 else { return nil }
            let own = String(cString: name)
            let bits = mask.withMemoryRebound(to: sockaddr_in.self, capacity: 1) { $0.pointee.sin_addr.s_addr.nonzeroBitCount }
            return own.hasPrefix("169.254.") ? nil : (own, bits) // no router there
        }
    }
}
