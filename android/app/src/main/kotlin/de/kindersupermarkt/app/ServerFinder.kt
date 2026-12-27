package de.kindersupermarkt.app

import android.content.Context
import android.net.ConnectivityManager
import android.net.LinkAddress
import android.net.NetworkCapabilities
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.Inet4Address
import java.net.URI
import java.net.URL
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit
import kotlin.math.abs

data class Server(val address: String, val name: String)

object ServerFinder {
    private const val SERVICE = "kinder-supermarkt-backend"

    /** What parents type, as a base address: "192.168.1.50", "pi.local:8080", "http://…/terminal". Null if it cannot be one. */
    fun normalize(input: String): String? {
        val text = input.trim()
        val uri = runCatching { URI(if ("://" in text) text else "http://$text") }.getOrNull() ?: return null
        val scheme = uri.scheme.lowercase()
        val host = uri.host ?: return null
        if (scheme != "http" && scheme != "https") return null
        return "$scheme://${host.lowercase()}${if (uri.port > 0) ":${uri.port}" else ""}"
    }

    /** Asks an address whether it is a shop. Slow, never on the main thread. */
    fun check(address: String, timeout: Int = 3000): Server? = runCatching {
        val connection = URL("$address/api/health").openConnection() as HttpURLConnection
        connection.connectTimeout = timeout
        connection.readTimeout = timeout
        connection.instanceFollowRedirects = false
        try {
            when (connection.responseCode) {
                200 -> {
                    val answer = JSONObject(connection.inputStream.bufferedReader().readText())
                    if (answer.optString("service") != SERVICE) null
                    else Server(address, answer.optString("shop_name", "Kinder-Supermarkt"))
                }
                // With HTTPS switched on, the server sends everybody to its other address
                301, 302, 307, 308 -> normalize(connection.getHeaderField("Location").orEmpty())
                    ?.takeIf { address.startsWith("http://") && it.startsWith("https://") }
                    ?.let { check(it, timeout) }
                else -> null
            }
        } finally {
            connection.disconnect()
        }
    }.getOrNull()

    /**
     * All addresses of the network we are in, the closest ones first. Works in every private range,
     * because it starts from our own address and the size of the network the router told us.
     */
    fun neighbours(own: String, bits: Int): List<String> {
        val number = own.split('.').fold(0L) { sum, part -> sum * 256 + part.toLong() }
        // shortcut: 65534 addresses at most, more would take hours. Whoever has such a network types the address
        val size = 1L shl (32 - bits.coerceIn(16, 30))
        val first = number / size * size
        return (first + 1..<first + size - 1).sortedBy { abs(it / 256 - number / 256) }
            .map { n -> listOf(24, 16, 8, 0).joinToString(".") { (n shr it and 255).toString() } }
    }

    /**
     * Asks the network we are in. onFound may come several times, from any thread. Returns when everybody was asked,
     * after the closest thousand if one of them was a shop, or when wanted() says no.
     */
    fun search(context: Context, limit: Int = Int.MAX_VALUE, wanted: () -> Boolean = { true }, onFound: (Server) -> Unit) {
        val hosts = ownNetworks(context).flatMap { neighbours(it.address.hostAddress!!, it.prefixLength).take(limit) }.distinct().iterator()
        var asked = 0
        var found = false
        val pool = Executors.newFixedThreadPool(128)
        repeat(128) {
            pool.execute {
                while (wanted()) {
                    val host = synchronized(hosts) { asked++; if (hosts.hasNext() && !(found && asked > 1000)) hosts.next() else null } ?: break
                    check("http://$host", 2500)?.let { synchronized(hosts) { found = true }; onFound(it) }
                }
            }
        }
        pool.shutdown()
        pool.awaitTermination(1, TimeUnit.HOURS)
    }

    /** Our addresses at home. A VPN would lead the search somewhere else. */
    @Suppress("DEPRECATION") // the replacement reports networks one by one, later
    private fun ownNetworks(context: Context): List<LinkAddress> {
        val manager = context.getSystemService(ConnectivityManager::class.java)
        return manager.allNetworks
            .filter { manager.getNetworkCapabilities(it)?.hasTransport(NetworkCapabilities.TRANSPORT_VPN) == false }
            .flatMap { manager.getLinkProperties(it)?.linkAddresses.orEmpty() }
            .filter { (it.address as? Inet4Address)?.isSiteLocalAddress == true } // 10.x, 172.16.x to 172.31.x, 192.168.x
    }
}
