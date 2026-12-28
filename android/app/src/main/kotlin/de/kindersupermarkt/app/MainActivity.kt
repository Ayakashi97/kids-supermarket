package de.kindersupermarkt.app

import android.annotation.SuppressLint
import android.app.Activity
import android.app.ActivityManager
import android.content.pm.ActivityInfo
import android.graphics.Color
import android.os.Build
import android.os.Bundle
import android.os.SystemClock
import android.view.KeyEvent
import android.view.MotionEvent
import android.view.View
import android.view.WindowInsets
import android.view.WindowInsetsController
import android.view.WindowManager
import android.webkit.JavascriptInterface
import android.webkit.RenderProcessGoneDetail
import android.webkit.WebResourceError
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.FrameLayout
import android.window.OnBackInvokedDispatcher
import kotlin.concurrent.thread

/** One window: the shop from the server, and above it the few pages of the app itself. */
class MainActivity : Activity() {
    private lateinit var settings: Settings
    private lateinit var root: FrameLayout
    private var shop: WebView? = null
    private var page: View? = null
    private var broken = false // the shop could not be loaded. Once it was, it reconnects by itself

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        settings = Settings(this)
        root = FrameLayout(this)
        setContentView(root)
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        if (Build.VERSION.SDK_INT >= 28) window.attributes = window.attributes.apply {
            layoutInDisplayCutoutMode = WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES
        }
        if (Build.VERSION.SDK_INT >= 30) {
            window.setDecorFitsSystemWindows(false)
            // The keyboard must not cover the field for the address
            root.setOnApplyWindowInsetsListener { view, insets ->
                view.setPadding(0, 0, 0, insets.getInsets(WindowInsets.Type.ime()).bottom)
                insets
            }
        }
        if (Build.VERSION.SDK_INT >= 33) onBackInvokedDispatcher.registerOnBackInvokedCallback(OnBackInvokedDispatcher.PRIORITY_DEFAULT) {}
        next()
    }

    override fun onResume() {
        super.onResume()
        hideBars()
        root.post(watch)
        if (shop != null && page == null) pin()
    }

    override fun onPause() {
        root.removeCallbacks(watch)
        super.onPause()
    }

    override fun onDestroy() {
        shop?.destroy()
        super.onDestroy()
    }

    override fun onWindowFocusChanged(hasFocus: Boolean) {
        super.onWindowFocusChanged(hasFocus)
        if (hasFocus) hideBars()
    }

    @Suppress("DEPRECATION")
    private fun hideBars() {
        if (Build.VERSION.SDK_INT >= 30) window.insetsController?.apply {
            systemBarsBehavior = WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
            hide(WindowInsets.Type.systemBars())
        } else window.decorView.systemUiVisibility = if (page?.tag == INPUT) 0 /* before Android 11 the keyboard covers the field in full screen */ else View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY or View.SYSTEM_UI_FLAG_FULLSCREEN or
            View.SYSTEM_UI_FLAG_HIDE_NAVIGATION or View.SYSTEM_UI_FLAG_LAYOUT_STABLE or
            View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN or View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
    }

    // --- First start: server, role, PIN, then the shop ---
    private fun next() {
        when {
            settings.server == null -> chooseServer()
            settings.role == null -> chooseRole()
            settings.pin == null -> choosePin()
            else -> openShop()
        }
    }

    private fun show(view: View?) {
        page?.let(root::removeView)
        page = view
        view?.let { root.addView(it) }
        shop?.importantForAccessibility = if (view == null) View.IMPORTANT_FOR_ACCESSIBILITY_AUTO else View.IMPORTANT_FOR_ACCESSIBILITY_NO_HIDE_DESCENDANTS
        if (view == null) shop?.requestFocus() // a hand scanner types into the shop
        hideBars()
    }

    private fun chooseServer() {
        val view = Page(this, "Wo ist der Laden?").apply { tag = INPUT }
        val note = view.note("Suche im WLAN …")
        val list = view.list()
        val busy = view.busy()
        lateinit var again: View
        val found = mutableSetOf<String>()
        fun use(server: Server) { settings.server = server; closeShop(); next() }
        fun search() {
            busy.visibility = View.VISIBLE
            again.visibility = View.GONE
            note.text = "Suche im WLAN …"
            thread {
                ServerFinder.search(this, wanted = { page === view }) { server -> runOnUiThread {
                    if (page === view && found.add(server.address)) view.addTo(list, "${server.name}\n${server.address.substringAfter("://")}") { use(server) }
                } }
                runOnUiThread {
                    busy.visibility = View.GONE
                    again.visibility = View.VISIBLE
                    note.text = if (found.isEmpty()) "Nichts gefunden. Läuft der Server, und ist das Tablet im selben WLAN?" else "Antippen, dann geht es weiter."
                }
            }
        }
        again = view.button("Nochmal suchen") { search() }
        view.note("Oder die Adresse eingeben, zum Beispiel 192.168.1.50")
        val error = view.error()
        fun fail(text: String) { error.text = text; error.visibility = View.VISIBLE }
        lateinit var connect: () -> Unit
        val input = view.input("Adresse des Servers") { connect() }
        connect = {
            val address = ServerFinder.normalize(input.text.toString())
            if (address == null) fail("Das ist keine Adresse.") else {
                error.visibility = View.GONE
                thread {
                    val server = ServerFinder.check(address)
                    runOnUiThread { if (page === view) { if (server != null) use(server) else fail("Unter $address antwortet kein Laden.") } }
                }
            }
        }
        view.button("Verbinden") { connect() }
        if (settings.server != null) view.button("Zurück") { next() }
        show(view)
        search()
    }

    private fun chooseRole() = show(Page(this, "Was ist dieses Gerät?").apply {
        note("Das Tablet ist meist die Kasse, ein Handy das Terminal zum Bezahlen.")
        Role.entries.forEach { role -> mainButton(role.title) { settings.role = role; closeShop(); next() } }
    })

    private fun choosePin() = show(Page(this, "PIN für diese App").apply {
        note("Damit kommen nur Eltern aus der App. Später drei Sekunden oben links auf die Markise drücken.")
        pinPad(visible = true) { settings.pin = it; next() }
    })

    // --- The shop ---
    @SuppressLint("SetJavaScriptEnabled", "SourceLockedOrientationActivity")
    private fun openShop() {
        val server = settings.server ?: return next()
        val role = settings.role ?: return next()
        // Tablets do not turn, they shrink the app to a stripe. The pages fit both ways there
        requestedOrientation = when {
            resources.configuration.smallestScreenWidthDp >= 600 -> ActivityInfo.SCREEN_ORIENTATION_UNSPECIFIED
            role == Role.CASHIER -> ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE
            else -> ActivityInfo.SCREEN_ORIENTATION_SENSOR_PORTRAIT
        }
        if (shop == null) {
            WebView.setWebContentsDebuggingEnabled(BuildConfig.DEBUG)
            broken = false
            shop = WebView(this).apply {
                setBackgroundColor(Color.TRANSPARENT)
                overScrollMode = View.OVER_SCROLL_NEVER
                isVerticalScrollBarEnabled = false
                isLongClickable = false
                setOnLongClickListener { true }
                @Suppress("DEPRECATION")
                getSettings().apply {
                    javaScriptEnabled = true
                    domStorageEnabled = true
                    mediaPlaybackRequiresUserGesture = false // sounds without a first tap
                    textZoom = 100 // a big system font would break the shelf
                    allowFileAccess = false
                    setSupportZoom(false)
                }
                addJavascriptInterface(Bridge(), "SupermarktApp")
                webViewClient = ShopClient(server.address + role.path)
                loadUrl(server.address + role.path)
            }
            root.addView(shop, 0)
        }
        show(null)
        pin()
    }

    private fun closeShop() {
        shop?.let { root.removeView(it); it.destroy() }
        shop = null
    }

    /** What the pages of the server may ask the app for. */
    private inner class Bridge {
        @JavascriptInterface
        fun keepAwake(on: Boolean) = runOnUiThread {
            if (on) window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
            else window.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        }
    }

    private inner class ShopClient(private val home: String) : WebViewClient() {
        // The app shows this page and nothing else, there is no way back from others
        override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest) = request.url.toString() != home

        override fun onReceivedError(view: WebView, request: WebResourceRequest, error: WebResourceError) {
            if (request.isForMainFrame) fail()
        }

        override fun onReceivedHttpError(view: WebView, request: WebResourceRequest, response: WebResourceResponse) {
            if (request.isForMainFrame) fail()
        }

        private fun fail() { broken = true; showOffline() }

        override fun onRenderProcessGone(view: WebView, detail: RenderProcessGoneDetail): Boolean {
            closeShop()
            if (page == null) openShop()
            return true
        }
    }

    // --- No connection: the page shows a sign itself, but it cannot know a new address of the server ---
    private var misses = 0
    private var checking = false
    private val offline get() = page?.tag == OFFLINE

    private val watch = object : Runnable {
        override fun run() {
            root.removeCallbacks(this)
            root.postDelayed(this, if (offline) 4000L else 15000L)
            val server = settings.server
            if (checking || server == null || shop == null || (page != null && !offline)) return
            checking = true
            val lost = offline
            thread {
                val answer = ServerFinder.check(server.address) ?: if (lost) searchAgain(server) else null
                runOnUiThread { checking = false; if (settings.server == server) onAnswer(server, answer) }
            }
        }
    }

    /** Routers hand out new addresses. The shop with the same name is ours, but only if there is just one. */
    private fun searchAgain(server: Server): Server? {
        val found = java.util.Collections.synchronizedSet(mutableSetOf<Server>())
        ServerFinder.search(this, limit = 1000) { if (it.name == server.name) found.add(it) }
        return found.singleOrNull()
    }

    private fun onAnswer(server: Server, answer: Server?) {
        if (answer == null) {
            if (++misses >= 2 && page == null) showOffline()
            return
        }
        misses = 0
        settings.server = answer
        if (answer.address != server.address || broken) closeShop()
        if (offline || shop == null) openShop()
    }

    private fun showOffline() {
        if (page != null) return
        show(Page(this, "Der Laden ist gerade zu").apply {
            tag = OFFLINE
            busy()
            note("Es geht von allein weiter, sobald der Server wieder da ist.\n\nFür Eltern: Läuft der Server, und ist das WLAN an? Drei Sekunden oben links drücken öffnet das Menü.")
        })
        root.removeCallbacks(watch)
        root.postDelayed(watch, 2000)
    }

    // --- Pinning and the way out for parents ---
    private val isPinned get() = getSystemService(ActivityManager::class.java).lockTaskModeState != ActivityManager.LOCK_TASK_MODE_NONE

    private fun pin() { if (settings.pinned && !isPinned) runCatching { startLockTask() } }

    private fun unpin() { if (isPinned) runCatching { stopLockTask() } }

    private val openMenu = Runnable { if (shop != null && (page == null || offline)) askPin() }

    // Listens along, so the shop still gets every touch
    override fun dispatchTouchEvent(event: MotionEvent): Boolean {
        val corner = 72 * resources.displayMetrics.density
        val inside = event.x < corner && event.y < corner * .7f && event.pointerCount == 1
        when (event.actionMasked) {
            MotionEvent.ACTION_DOWN -> if (inside) root.postDelayed(openMenu, 3000)
            MotionEvent.ACTION_MOVE -> if (!inside) root.removeCallbacks(openMenu)
            else -> root.removeCallbacks(openMenu)
        }
        return super.dispatchTouchEvent(event)
    }

    private var wrongPins = 0
    private var lockedUntil = 0L

    private fun askPin() = show(Page(this, "Für Eltern").apply {
        note("PIN dieser App eingeben")
        val error = error()
        pinPad(visible = false) { pin ->
            val wait = lockedUntil - SystemClock.elapsedRealtime()
            when {
                wait > 0 -> error.text = "Zu oft falsch. Bitte ${wait / 1000 + 1} Sekunden warten."
                pin == settings.pin -> { wrongPins = 0; showMenu(); return@pinPad }
                ++wrongPins % 5 == 0 -> { lockedUntil = SystemClock.elapsedRealtime() + 60_000; error.text = "Zu oft falsch. Bitte eine Minute warten." }
                else -> error.text = "Falsche PIN."
            }
            error.visibility = View.VISIBLE
        }
        button("Zurück") { openShop() }
        closeLater()
    })

    // Forgotten, or opened by a child
    private fun Page.closeLater() = postDelayed({ if (page === this) openShop() }, 60_000)

    private fun showMenu(): Unit = show(Page(this, "Für Eltern").apply {
        note("Verbunden mit ${settings.server?.address?.substringAfter("://")}")
        mainButton("Zurück zum Laden") { openShop() }
        button("Anderer Server") { chooseServer() }
        button("Kasse oder Terminal (jetzt ${settings.role?.title})") { chooseRole() }
        button(if (settings.pinned) "Anpinnen ausschalten" else "Anpinnen einschalten") {
            settings.pinned = !settings.pinned
            if (!settings.pinned) unpin()
            showMenu()
        }
        button("PIN ändern") { choosePin() }
        button("App beenden") { unpin(); finishAndRemoveTask() }
        closeLater()
    })

    // Back would leave the shop. Newer versions of Android report it in onCreate
    override fun onKeyDown(keyCode: Int, event: KeyEvent) = keyCode == KeyEvent.KEYCODE_BACK || super.onKeyDown(keyCode, event)

    private companion object {
        const val OFFLINE = "offline"
        const val INPUT = "input"
    }
}
