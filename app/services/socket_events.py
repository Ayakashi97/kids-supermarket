"""Live connection between cashier, terminal and admin.

The server owns the payment state. Every change is sent to all screens as one
"state" event, and each screen gets it again when it connects, so a reload or a
phone waking up mid-payment always shows the right thing.
"""
import logging
from datetime import datetime, timezone
from flask import current_app, request
from flask_socketio import SocketIO, emit
from app.db import db
from app.models import Card, Product, Transaction, TransactionItem
from app.services.printer import print_receipt
from app.settings import get_setting
from app.utils import format_cents, image_url, product_id_from_code

logger = logging.getLogger(__name__)
socketio = SocketIO()

IDLE_STATE = {
    # idle, waiting_for_payment, waiting_for_pin, waiting_for_signature, waiting_for_registration
    "mode": "idle",
    "pending_cart": [],
    "pending_card_id": None,
    "registration_target": None,  # "card" or "product"
    "registration_sid": None,  # admin page that started the scan
}
server_state = dict(IDLE_STATE)

MAX_QUANTITY = 99
MAX_SIGNATURE_LENGTH = 500_000
MAX_CODE_LENGTH = 100


def normalize_uid(uid: str) -> str:
    """NFC readers format the same UID differently (colons, dashes, case)."""
    return (uid or "").replace(":", "").replace("-", "").replace(" ", "").strip().lower()


def _find_by_uid(query, model, uid: str):
    clean_uid = normalize_uid(uid)
    if not clean_uid:
        return None
    exact = query.filter(model.nfc_uid == uid).first()
    if exact:
        return exact
    return next((row for row in query.filter(model.nfc_uid.isnot(None)) if normalize_uid(row.nfc_uid) == clean_uid), None)


def find_card_by_uid(uid: str) -> Card:
    return _find_by_uid(Card.query, Card, uid)


def find_product_by_nfc_uid(uid: str, include_hidden: bool = False) -> Product:
    """By the NFC tag or the barcode stored with the product, otherwise by our own sticker."""
    query = Product.query if include_hidden else Product.query.filter_by(is_active=True)
    return _find_by_uid(query, Product, uid) or query.filter(Product.id == product_id_from_code(normalize_uid(uid))).first()


def cart_total(cart: list) -> int:
    return sum(item["price_cents"] * item["quantity"] for item in cart)


def build_cart(raw_cart) -> list:
    """Turn the client's [{id, quantity}] into a cart with names and prices from the database."""
    cart = []
    for item in raw_cart if isinstance(raw_cart, list) else []:
        try:
            product = db.session.get(Product, int(item["id"]))
            quantity = min(int(item["quantity"]), MAX_QUANTITY)
        except (TypeError, ValueError, KeyError):
            continue
        if product and quantity > 0:
            cart.append({"id": product.id, "name": product.name, "price_cents": product.price_cents, "quantity": quantity})
    return cart


def current_state() -> dict:
    mode = server_state["mode"]
    state = {
        "mode": mode,
        "nfc_mode": get_setting("nfc_mode"),
        "scanner_mode": get_setting("scanner_mode"),
        "scan_pause": int(get_setting("scan_pause")),
        "unknown_code": get_setting("unknown_code"),
        "screen_timeout": get_setting("screen_timeout"),
        "success_seconds": int(get_setting("success_seconds")),
        "sound": get_setting("sound"),
        "awake_minutes": int(get_setting("awake_minutes")),
        "shop_color": get_setting("shop_color"),
        "simulator": current_app.config["DEV_MODE"],
        "registration_target": server_state["registration_target"],
        "total_formatted": format_cents(cart_total(server_state["pending_cart"])),
    }
    if mode == "waiting_for_payment":
        state["cards"] = [
            {"id": c.id, "name": c.name, "image_url": image_url(c.image_path)}
            for c in Card.query.filter_by(is_active=True).order_by(Card.name)
        ]
    if server_state["pending_card_id"]:
        card = db.session.get(Card, server_state["pending_card_id"])
        if card:
            state["card"] = {"name": card.name, "image_url": image_url(card.image_path)}
    return state


def broadcast_state():
    socketio.emit("state", current_state())


def set_state(mode: str = "idle", **changes):
    """Replace the whole state; everything not given goes back to its idle value."""
    server_state.update({**IDLE_STATE, "mode": mode, **changes})
    broadcast_state()


def process_completed_payment(card, cart: list, signature_data: str = None):
    """Store the purchase, print the receipt if wanted and tell all screens.

    card is None when paying without a card (nfc_mode "direct").
    """
    total_cents = cart_total(cart)
    try:
        now = datetime.now(timezone.utc)
        transaction = Transaction(
            total_cents=total_cents,
            card_id=card.id if card else None,
            nfc_uid=card.nfc_uid if card else None,
            signature_data=signature_data,
            status="completed",
            created_at=now,
            items=[
                TransactionItem(
                    product_id=item["id"],
                    product_name=item["name"],
                    price_cents=item["price_cents"],
                    quantity=item["quantity"],
                )
                for item in cart
            ],
        )
        db.session.add(transaction)
        if card:
            card.last_used_at = now
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        logger.error("Failed to store transaction: %s", e, exc_info=True)
        set_state()
        socketio.emit("payment_error", {"message": "Fehler beim Speichern der Zahlung!"})
        return

    logger.info("Transaction #%d completed for %s (%d cents)", transaction.id, card.name if card else "Gast", total_cents)
    set_state()
    socketio.emit("payment_success", {
        "transaction_id": transaction.id,
        "total_cents": total_cents,
        "total_formatted": format_cents(total_cents),
        "card_name": card.name if card else None,
        "card_image_url": image_url(card.image_path) if card else None,
        "signature_data": signature_data,
        "can_print": get_setting("printer_enabled") == "true"
                     and get_setting("print_mode") == "ask_cashier",
    })
    if get_setting("print_mode") == "always":
        print_receipt(transaction.to_dict())


def _reject(message: str) -> str:
    socketio.emit("payment_error", {"message": message})
    return "rejected"


def pay_with_card(card: Card) -> str:
    """A customer card was held up or chosen while a payment is waiting."""
    if not card:
        return _reject("Unbekannte Karte")
    if not card.is_active:
        return _reject("Karte ist ausgeschaltet")

    cart = server_state["pending_cart"]
    pin_mode = get_setting("pin_mode")
    if pin_mode == "signature":
        set_state("waiting_for_signature", pending_cart=cart, pending_card_id=card.id)
        return "needs_signature"
    if pin_mode in ("any_4_digits", "exact_match"):
        set_state("waiting_for_pin", pending_cart=cart, pending_card_id=card.id)
        return "needs_pin"
    process_completed_payment(card, cart)
    return "paid"


def handle_tap(uid: str) -> str:
    """Single entry point for every NFC reader: terminal phone, admin phone and the /api/nfc_tap webhook.

    A new kind of reader only has to call this with the UID it read. Returns what happened.
    """
    mode = server_state["mode"]
    logger.info("NFC tap %s in mode %s", uid, mode)

    if mode == "waiting_for_registration":
        set_state()
        socketio.emit("card_captured", {"uid": uid})
        return "captured"

    if mode == "waiting_for_payment":
        return pay_with_card(find_card_by_uid(uid))

    if mode == "idle" and get_setting("scanner_mode") == "enabled":
        product = find_product_by_nfc_uid(uid)
        if product:
            socketio.emit("product_scanned", product.to_dict())
            return "product_scanned"

    return "ignored"


def handle_code(code: str) -> dict:
    """A barcode scanner read something. Unlike handle_tap this never pays, so goods can't be taken for a card."""
    code = code.strip()[:MAX_CODE_LENGTH]
    if not code:
        return {"result": "ignored"}
    if server_state["mode"] == "waiting_for_registration" and server_state["registration_target"] == "product":
        set_state()
        socketio.emit("card_captured", {"uid": code})
        return {"result": "captured"}

    product = find_product_by_nfc_uid(code)
    socketio.emit("code_read", {"code": code, "product": product.name if product else None})  # for the test in the admin area
    if server_state["mode"] != "idle" or get_setting("barcode_scanner") == "off":
        return {"result": "ignored"}
    return {"result": "product", "id": product.id} if product else {"result": "unknown"}


def register_socket_events(socket_io: SocketIO):
    def pending_card():
        """Card of the running PIN/signature step. Cancels the payment if it was deleted meanwhile."""
        card = db.session.get(Card, server_state["pending_card_id"]) if server_state["pending_card_id"] else None
        if not card:
            set_state()
            _reject("Kartenfehler! Bitte erneut versuchen.")
        return card

    @socket_io.on("connect")
    def handle_connect():
        emit("state", current_state())

    @socket_io.on("disconnect")
    def handle_disconnect(*_):
        # Otherwise closing the admin page mid-scan would block the terminal
        if server_state["registration_sid"] == request.sid:
            set_state()

    @socket_io.on("request_print_receipt")
    def handle_request_print_receipt(data):
        tx = db.session.get(Transaction, (data or {}).get("transaction_id") or 0)
        if not tx:
            emit("print_result", {"success": False, "message": "Einkauf nicht gefunden!"})
            return
        success, message = print_receipt(tx.to_dict(), check_enabled=False)
        emit("print_result", {"success": success, "message": message})

    @socket_io.on("start_payment")
    def handle_start_payment(data):
        cart = build_cart((data or {}).get("cart"))
        if not cart:
            emit("payment_error", {"message": "Das Band ist leer!"})
            return
        if get_setting("nfc_mode") == "direct":
            process_completed_payment(None, cart)
            return
        set_state("waiting_for_payment", pending_cart=cart)

    @socket_io.on("cancel_payment")
    def handle_cancel_payment(*_):
        if server_state["mode"] in ("waiting_for_payment", "waiting_for_pin", "waiting_for_signature"):
            set_state()

    @socket_io.on("card_tapped")
    def handle_card_tapped(data):
        uid = str((data or {}).get("uid") or "").strip()
        if uid:
            handle_tap(uid)

    @socket_io.on("code_scanned")
    def handle_code_scanned(data):
        """The answer goes back to the screen the scanner is connected to, so only that one gets the goods."""
        return handle_code(str((data or {}).get("code") or ""))

    @socket_io.on("card_selected")
    def handle_card_selected(data):
        """Card picked on the touchscreen instead of read by NFC."""
        if server_state["mode"] == "waiting_for_payment":
            pay_with_card(db.session.get(Card, (data or {}).get("id") or 0))

    @socket_io.on("submit_pin")
    def handle_submit_pin(data):
        if server_state["mode"] != "waiting_for_pin":
            return
        card = pending_card()
        if not card:
            return
        pin = str((data or {}).get("pin") or "").strip()
        if len(pin) != 4 or not pin.isdigit():
            socketio.emit("pin_error", {"message": "Bitte 4 Zahlen eingeben!"})
            return
        if get_setting("pin_mode") == "exact_match" and pin != (card.pin or "1234"):
            socketio.emit("pin_error", {"message": "Falsche Geheimzahl!"})
            return
        process_completed_payment(card, server_state["pending_cart"])

    @socket_io.on("submit_signature")
    def handle_submit_signature(data):
        if server_state["mode"] != "waiting_for_signature":
            return
        card = pending_card()
        if not card:
            return
        signature = str((data or {}).get("signature") or "")
        if not signature.startswith("data:image/png;base64,") or len(signature) > MAX_SIGNATURE_LENGTH:
            signature = None
        process_completed_payment(card, server_state["pending_cart"], signature_data=signature)

    @socket_io.on("start_registration")
    def handle_start_registration(data=None):
        if server_state["mode"] not in ("idle", "waiting_for_registration"):
            emit("registration_refused", {"message": "An der Kasse wird gerade bezahlt. Bitte gleich nochmal."})
            return
        target = "product" if (data or {}).get("target") == "product" else "card"
        set_state("waiting_for_registration", registration_target=target, registration_sid=request.sid)

    @socket_io.on("cancel_registration")
    def handle_cancel_registration(*_):
        if server_state["mode"] == "waiting_for_registration":
            set_state()
