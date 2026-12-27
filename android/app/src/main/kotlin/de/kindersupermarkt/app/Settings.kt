package de.kindersupermarkt.app

import android.content.Context

enum class Role(val path: String, val title: String) { CASHIER("/", "Kasse"), TERMINAL("/terminal", "Terminal") }

/** What the parents chose on this device. */
class Settings(context: Context) {
    private val store = context.getSharedPreferences("settings", Context.MODE_PRIVATE)

    var server: Server?
        get() = store.getString("address", null)?.let { Server(it, store.getString("name", null).orEmpty()) }
        set(value) = store.edit().putString("address", value?.address).putString("name", value?.name).apply()

    var role: Role?
        get() = Role.entries.find { it.name == store.getString("role", null) }
        set(value) = store.edit().putString("role", value?.name).apply()

    var pin: String?
        get() = store.getString("pin", null)
        set(value) = store.edit().putString("pin", value).apply()

    var pinned: Boolean
        get() = store.getBoolean("pinned", true)
        set(value) = store.edit().putBoolean("pinned", value).apply()
}
