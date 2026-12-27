package de.kindersupermarkt.app

import android.content.Context
import android.net.ConnectivityManager
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.Inet4Address
import java.net.URI
import java.net.URL
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit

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

    /** All addresses of the home network around our own one. */
    fun neighbours(own: String): List<String> {
        val prefix = own.substringBeforeLast('.')
        // shortcut: only the last number changes, enough for every usual home router
        return (1..254).map { "$prefix.$it" }.filter { it != own }
    }

    /** Asks the whole network. onFound may come several times, from any thread. Returns when everybody was asked. */
    fun search(context: Context, onFound: (Server) -> Unit) {
        val manager = context.getSystemService(ConnectivityManager::class.java)
        val own = manager.getLinkProperties(manager.activeNetwork)?.linkAddresses
            ?.map { it.address }?.filterIsInstance<Inet4Address>()?.firstOrNull { it.isSiteLocalAddress }
            ?.hostAddress ?: return
        val pool = Executors.newFixedThreadPool(64)
        neighbours(own).forEach { host -> pool.execute { check("http://$host", 1500)?.let(onFound) } }
        pool.shutdown()
        pool.awaitTermination(30, TimeUnit.SECONDS)
    }
}
