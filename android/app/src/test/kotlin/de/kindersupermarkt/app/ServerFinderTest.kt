package de.kindersupermarkt.app

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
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
    fun wholeNetworkWithoutOurselves() {
        val all = ServerFinder.neighbours("192.168.1.50")
        assertEquals(253, all.size)
        assertEquals("192.168.1.1", all.first())
        assertEquals("192.168.1.254", all.last())
    }
}
