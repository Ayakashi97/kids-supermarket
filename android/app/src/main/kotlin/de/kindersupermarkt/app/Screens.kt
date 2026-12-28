package de.kindersupermarkt.app

import android.annotation.SuppressLint
import android.content.Context
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.graphics.drawable.RippleDrawable
import android.content.res.ColorStateList
import android.text.InputType
import android.view.Gravity
import android.view.View
import android.view.ViewGroup.LayoutParams.MATCH_PARENT
import android.view.ViewGroup.LayoutParams.WRAP_CONTENT
import android.view.inputmethod.EditorInfo
import android.widget.Button
import android.widget.EditText
import android.widget.FrameLayout
import android.widget.GridLayout
import android.widget.LinearLayout
import android.widget.ProgressBar
import android.widget.ScrollView
import android.widget.TextView

// Same colors as the parents' pages of the server
private const val SKY = 0xFFD9E8EE.toInt()
private const val INK = 0xFF22282C.toInt()
private const val GREY = 0xFF55636C.toInt()
private const val PLAIN = 0xFFDDE6EA.toInt()
private const val GREEN = 0xFF1D8A40.toInt()
private const val RED = 0xFFB3241F.toInt()

/** The striped roof of the shop, on top of every page. */
private class Awning(context: Context) : View(context) {
    private val paint = Paint()
    override fun onDraw(canvas: Canvas) {
        val stripe = 48 * resources.displayMetrics.density
        for (i in 0..(width / stripe).toInt()) {
            paint.color = if (i % 2 == 0) 0xFFD8322F.toInt() else Color.WHITE
            canvas.drawRect(i * stripe, 0f, (i + 1) * stripe, height.toFloat(), paint)
        }
        paint.color = 0x38000000
        canvas.drawRect(0f, height * .85f, width.toFloat(), height.toFloat(), paint)
    }
}

/** A white card on the colors of the shop. All pages of the app are made of it. */
@SuppressLint("SetTextI18n", "ViewConstructor") // the app speaks German only, like the server
class Page(context: Context, title: String) : FrameLayout(context) {
    private val dp = resources.displayMetrics.density
    private fun Int.dp() = (this * dp).toInt()
    private val card = LinearLayout(context).apply {
        orientation = LinearLayout.VERTICAL
        background = GradientDrawable().apply { setColor(Color.WHITE); cornerRadius = 20 * dp }
        setPadding(24.dp(), 20.dp(), 24.dp(), 24.dp())
    }

    init {
        setBackgroundColor(SKY)
        isClickable = true // nothing reaches the shop below
        val column = LinearLayout(context).apply { gravity = Gravity.CENTER; setPadding(16.dp(), 56.dp(), 16.dp(), 16.dp()) }
        column.addView(card, LinearLayout.LayoutParams(minOf(460.dp(), resources.displayMetrics.widthPixels - 32.dp()), WRAP_CONTENT))
        addView(ScrollView(context).apply { isFillViewport = true; addView(column) }, LayoutParams(MATCH_PARENT, MATCH_PARENT))
        addView(Awning(context), LayoutParams(MATCH_PARENT, 40.dp()))
        card.addView(TextView(context).apply { text = title; textSize = 25f; setTextColor(INK); typeface = Typeface.DEFAULT_BOLD })
    }

    private fun <T : View> add(view: T, top: Int = 12, height: Int = WRAP_CONTENT): T {
        card.addView(view, LinearLayout.LayoutParams(MATCH_PARENT, height).apply { topMargin = top.dp() })
        return view
    }

    fun note(text: String) = add(TextView(context).apply { this.text = text; textSize = 16f; setTextColor(GREY) }, 8)

    fun error() = add(TextView(context).apply { textSize = 16f; setTextColor(RED); typeface = Typeface.DEFAULT_BOLD; visibility = GONE }, 8)

    fun busy() = add(ProgressBar(context), 16)

    fun button(text: String, color: Int = PLAIN, onClick: () -> Unit) = add(styled(text, color, onClick), 12)

    fun mainButton(text: String, onClick: () -> Unit) = button(text, GREEN, onClick)

    /** Place for buttons that arrive later. */
    fun list() = add(LinearLayout(context).apply { orientation = LinearLayout.VERTICAL }, 0)

    fun addTo(list: LinearLayout, text: String, onClick: () -> Unit) =
        list.addView(styled(text, GREEN, onClick), LinearLayout.LayoutParams(MATCH_PARENT, WRAP_CONTENT).apply { topMargin = 12.dp() })

    fun input(hint: String, onDone: () -> Unit) = add(EditText(context).apply {
        this.hint = hint
        isSingleLine = true
        inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_URI
        imeOptions = EditorInfo.IME_ACTION_GO or EditorInfo.IME_FLAG_NO_EXTRACT_UI
        setOnEditorActionListener { _, _, _ -> onDone(); true }
    })

    private fun styled(text: String, color: Int, onClick: () -> Unit) = Button(context).apply {
        this.text = text
        isAllCaps = false
        textSize = 18f
        typeface = Typeface.DEFAULT_BOLD
        minHeight = 60.dp()
        stateListAnimator = null
        setTextColor(if (color == PLAIN) INK else Color.WHITE)
        background = RippleDrawable(ColorStateList.valueOf(0x33000000), GradientDrawable().apply { setColor(color); cornerRadius = 14 * dp }, null)
        setOnClickListener { onClick() }
    }

    /** Four digits. The page keeps itself up to date, onPin gets the finished number. */
    fun pinPad(visible: Boolean, onPin: (String) -> Unit) {
        var pin = ""
        val shown = add(TextView(context).apply { textSize = 34f; gravity = Gravity.CENTER; setTextColor(INK); letterSpacing = .3f }, 8)
        fun show() { shown.text = (0 until 4).joinToString("") { if (it >= pin.length) "○" else if (visible) pin[it].toString() else "●" } }
        show()
        val pad = add(GridLayout(context).apply { columnCount = 3 }, 4)
        (listOf("1", "2", "3", "4", "5", "6", "7", "8", "9", "", "0", "⌫")).forEach { key ->
            val view = if (key.isEmpty()) View(context) else styled(key, PLAIN) {
                pin = if (key == "⌫") pin.dropLast(1) else (pin + key).take(4)
                show()
                if (pin.length == 4) { val done = pin; pin = ""; postDelayed({ show(); onPin(done) }, 150) }
            }.apply { if (key == "⌫") contentDescription = "Löschen" }
            pad.addView(view, GridLayout.LayoutParams(GridLayout.spec(GridLayout.UNDEFINED), GridLayout.spec(GridLayout.UNDEFINED, 1f)).apply {
                width = 0; height = 60.dp(); setMargins(4.dp(), 4.dp(), 4.dp(), 4.dp())
            })
        }
    }
}
