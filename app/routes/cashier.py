import json
from flask import Blueprint, current_app, render_template, redirect, send_from_directory, url_for, request
from app.config import Config
from app.models import Product, Category
from app.seed import DEFAULT_RECEIPT_LAYOUT, SHOP_COLOR
from app.services.qr_generator import generate_qr_code_base64
from app.utils import get_setting, to_local

cashier_bp = Blueprint("cashier", __name__)


def build_catalog() -> dict:
    """Shop look and all visible shelves with their products."""
    products = Product.query.filter_by(is_active=True).order_by(Product.sort_order, Product.id).all()
    shelves = []
    for category in Category.query.filter_by(is_active=True).order_by(Category.sort_order, Category.id):
        shelf = [p.to_dict() for p in products if p.category == category.name]
        if shelf:
            shelves.append({**category.to_dict(), "products": shelf})
    return {
        "shop_name": get_setting("shop_name", Config.SHOP_NAME),
        "shop_color": get_setting("shop_color", SHOP_COLOR),
        "show_names": get_setting("show_names", "false") == "true",
        "show_prices": get_setting("show_prices", "true") == "true",
        "shelves": shelves,
    }


@cashier_bp.route("/")
def index():
    return render_template("cashier.html", catalog=build_catalog())


@cashier_bp.route("/terminal")
def terminal():
    """Payment terminal for a phone: reads NFC cards or shows them for tapping."""
    return render_template(
        "terminal.html",
        shop_name=get_setting("shop_name", Config.SHOP_NAME),
        shop_color=get_setting("shop_color", SHOP_COLOR),
    )


@cashier_bp.route("/static/images/<any(products, cards):kind>/<path:name>")
def uploaded_image(kind, name):
    """Photos may live outside the static folder (UPLOAD_FOLDER); the URL stays the same."""
    return send_from_directory(current_app.config["UPLOAD_FOLDER"] / kind, name, max_age=31536000)


@cashier_bp.route("/receipt/<int:tx_id>")
def view_receipt(tx_id):
    from app.models import Transaction
    from datetime import datetime, timezone

    tx = Transaction.query.get_or_404(tx_id)

    shop_name = get_setting("shop_name", "Kinder-Markt")
    receipt_header = get_setting("receipt_header", f"🛒 {shop_name.upper()} 🛒")
    receipt_footer = get_setting("receipt_footer", "Vielen Dank für deinen Einkauf! 😊")
    show_card_name = get_setting("show_card_name", "true")
    show_date_time = get_setting("show_date_time", "true")
    paper_width = get_setting("paper_width", "58mm")

    base_url = get_setting("base_url", "").strip()
    if not base_url:
        base_url = request.host_url.rstrip("/")

    qr_target_url = f"{base_url}/receipt/{tx.id}"
    qr_code_image = generate_qr_code_base64(qr_target_url)

    dt = to_local(tx.created_at or datetime.now(timezone.utc))
    date_str = dt.strftime("%d.%m.%Y")
    time_str = dt.strftime("%H:%M Uhr")

    raw_layout = get_setting("receipt_layout_json", "")
    try:
        receipt_layout = json.loads(raw_layout) if raw_layout else DEFAULT_RECEIPT_LAYOUT
    except Exception:
        receipt_layout = DEFAULT_RECEIPT_LAYOUT

    items = [item.to_dict() for item in tx.items]
    card_name = tx.card.name if tx.card else "Gast"
    total_formatted = f"{tx.total_cents / 100:.2f}".replace(".", ",") + " €"

    return render_template(
        "receipt.html",
        tx=tx,
        tx_id=tx.id,
        shop_name=shop_name,
        receipt_header=receipt_header,
        receipt_footer=receipt_footer,
        show_card_name=show_card_name,
        show_date_time=show_date_time,
        paper_width=paper_width,
        date_str=date_str,
        time_str=time_str,
        card_name=card_name,
        items=items,
        total_formatted=total_formatted,
        signature_data=tx.signature_data,
        receipt_layout=receipt_layout,
        qr_code_image=qr_code_image,
        qr_target_url=qr_target_url,
    )


@cashier_bp.route("/receipt/preview")
def preview_receipt():
    from datetime import datetime

    shop_name = get_setting("shop_name", "Kinder-Markt")
    receipt_header = get_setting("receipt_header", f"🛒 {shop_name.upper()} 🛒")
    receipt_footer = get_setting("receipt_footer", "Vielen Dank für deinen Einkauf! 😊")
    show_card_name = get_setting("show_card_name", "true")
    show_date_time = get_setting("show_date_time", "true")
    paper_width = get_setting("paper_width", "58mm")

    base_url = get_setting("base_url", "").strip()
    if not base_url:
        base_url = request.host_url.rstrip("/")

    qr_target_url = f"{base_url}/receipt/preview"
    qr_code_image = generate_qr_code_base64(qr_target_url)

    raw_layout = get_setting("receipt_layout_json", "")
    try:
        receipt_layout = json.loads(raw_layout) if raw_layout else DEFAULT_RECEIPT_LAYOUT
    except Exception:
        receipt_layout = DEFAULT_RECEIPT_LAYOUT

    dt = datetime.now()
    date_str = dt.strftime("%d.%m.%Y")
    time_str = dt.strftime("%H:%M Uhr")

    dummy_items = [
        {"product_name": "Brezel", "quantity": 2, "price_cents": 80},
        {"product_name": "Apfel", "quantity": 1, "price_cents": 50},
        {"product_name": "Milch", "quantity": 1, "price_cents": 120},
    ]
    total_formatted = "2,90 €"

    return render_template(
        "receipt.html",
        tx_id="MUSTER-123",
        shop_name=shop_name,
        receipt_header=receipt_header,
        receipt_footer=receipt_footer,
        show_card_name=show_card_name,
        show_date_time=show_date_time,
        paper_width=paper_width,
        date_str=date_str,
        time_str=time_str,
        card_name="Lena 👧",
        items=dummy_items,
        total_formatted=total_formatted,
        receipt_layout=receipt_layout,
        qr_code_image=qr_code_image,
        qr_target_url=qr_target_url,
    )


@cashier_bp.route("/receipt/latest")
def latest_receipt():
    from app.models import Transaction
    tx = Transaction.query.order_by(Transaction.created_at.desc()).first()
    if tx:
        return redirect(url_for("cashier.view_receipt", tx_id=tx.id))
    return redirect(url_for("cashier.preview_receipt"))


@cashier_bp.route("/manifest.json")
@cashier_bp.route("/manifest-terminal.json")
@cashier_bp.route("/manifest-admin.json")
def manifest():
    return send_from_directory(current_app.static_folder, request.path.lstrip("/"), mimetype="application/manifest+json")


@cashier_bp.route("/sw.js")
def service_worker():
    return send_from_directory(current_app.static_folder, "sw.js", mimetype="application/javascript", max_age=0)
