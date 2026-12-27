package de.kindersupermarkt.app

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class ServerFinderTest {
    @Test
    fun addressesAsParentsTypeThem() {
        mapOf(
            "192.168.1.50" to "http://192.168.1.50",
            " 192.168.1.50:8080/ " to "http://192.168.1.50:8080",
            "http://192.168.1.50/terminal" to "http://192.168.1.50",
            "HTTPS://Supermarkt.local" to "https://supermarkt.local",
            "raspberrypi.local" to "http://raspberrypi.local",
        ).forEach { (typed, address) -> assertEquals(address, ServerFinder.normalize(typed)) }
    }

    @Test
    fun nonsenseIsRefused() = listOf("", "   ", "der laden", "ftp://192.168.1.50", "http://", "javascript:alert(1)")
        .forEach { assertNull(it, ServerFinder.normalize(it)) }

    @Test
    fun wholeNetwork() {
        val usual = ServerFinder.neighbours("192.168.1.50", 24)
        assertEquals(Triple(254, "192.168.1.1", "192.168.1.254"), Triple(usual.size, usual.first(), usual.last()))
        val wide = ServerFinder.neighbours("192.168.21.4", 23)
        assertEquals(510, wide.size)
        assertTrue(wide.take(255).all { it.startsWith("192.168.21.") } && "192.168.20.1" in wide)
        // Every private range, big ones up to 65534 addresses around our own
        for ((own, other) in listOf("10.1.2.3" to "10.1.255.254", "172.20.0.9" to "172.20.77.1", "192.168.5.5" to "192.168.200.10")) {
            val big = ServerFinder.neighbours(own, 8)
            assertEquals(65534, big.size)
            assertTrue(big.take(254).all { it.substringBeforeLast('.') == own.substringBeforeLast('.') } && other in big)
        }
    }
}
