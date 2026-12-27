from flask import Blueprint, jsonify, request
from app.models import Product, Card
from app.settings import get_setting

api_bp = Blueprint("api", __name__, url_prefix="/api")


@api_bp.route("/products", methods=["GET"])
def get_products():
    products = Product.query.filter_by(is_active=True).all()
    return jsonify([p.to_dict() for p in products])


@api_bp.route("/products/by_nfc/<uid>", methods=["GET"])
def product_by_nfc(uid):
    """Lookup a product by its assigned NFC tag UID (normalized match)."""
    from app.services.socket_events import find_product_by_nfc_uid
    if not uid:
        return jsonify({"found": False}), 400
    product = find_product_by_nfc_uid(uid)
    if not product:
        return jsonify({"found": False, "uid": uid}), 404
    return jsonify({"found": True, "product": product.to_dict()})


@api_bp.route("/cards", methods=["GET"])
def get_cards():
    cards = Card.query.filter_by(is_active=True).all()
    return jsonify([c.to_dict() for c in cards])


@api_bp.route("/catalog", methods=["GET"])
def catalog():
    """Everything the cashier shows; it fetches this again when the admin changed something."""
    from app.routes.cashier import build_catalog
    return jsonify(build_catalog())


@api_bp.route("/health", methods=["GET"])
def health_check():
    # The Android app finds its shop with this
    return jsonify({"status": "ok", "service": "kinder-supermarkt-backend", "shop_name": get_setting("shop_name")})


@api_bp.route("/nfc_tap", methods=["GET", "POST"])
def nfc_tap():
    """Webhook for readers without a browser (iOS Shortcuts, Home Assistant, PN532 script).

    Does the same as holding a tag to the terminal phone. "result" says what happened.
    """
    from app.services.socket_events import find_card_by_uid, handle_tap

    uid = request.args.get("uid") or request.form.get("uid") or (request.get_json(silent=True) or {}).get("uid")
    uid = str(uid or "").strip()
    if not uid:
        return jsonify({"success": False, "error": "Missing 'uid' parameter"}), 400

    card = find_card_by_uid(uid)
    result = handle_tap(uid)
    return jsonify({
        "success": result not in ("ignored", "rejected"),
        "result": result,
        "uid": uid,
        "card_found": card is not None,
        "card_name": card.name if card else "Unbekannt",
    })


@api_bp.route("/print_receipt/<int:tx_id>", methods=["POST"])
def print_receipt_api(tx_id):
    from app.models import Transaction
    from app.services.printer import print_receipt

    tx = Transaction.query.get(tx_id)
    if not tx:
        return jsonify({"success": False, "message": "Transaktion nicht gefunden!"}), 404

    success, message = print_receipt(tx.to_dict(), check_enabled=False)
    return jsonify({"success": success, "message": message})

