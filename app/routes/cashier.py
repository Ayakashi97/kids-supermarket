from datetime import datetime, timezone

from flask import Blueprint, current_app, render_template, redirect, send_from_directory, url_for, request

from app.db import db
from app.models import Category, Product, Transaction
from app.services.qr_generator import generate_qr_code_base64
from app.settings import get_receipt_layout, get_setting
from app.utils import server_url, to_local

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
        "shop_name": get_setting("shop_name"),
        "shop_color": get_setting("shop_color"),
        "show_names": get_setting("show_names") == "true",
        "show_prices": get_setting("show_prices") == "true",
        "currency": get_setting("currency"),
        "products_per_page": int(get_setting("products_per_page")),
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
        shop_name=get_setting("shop_name"),
        shop_color=get_setting("shop_color"),
    )


@cashier_bp.route("/static/images/<any(products, cards, categories):kind>/<path:name>")
def uploaded_image(kind, name):
    """Photos may live outside the static folder (UPLOAD_FOLDER); the URL stays the same."""
    return send_from_directory(current_app.config["UPLOAD_FOLDER"] / kind, name, max_age=31536000)


def render_receipt(tx_id, created_at: datetime, items: list, card_name: str = "Gast", signature_data: str = None):
    return render_template(
        "receipt.html",
        tx_id=tx_id,
        created_at=to_local(created_at),
        items=items,
        total_cents=sum(item["price_cents"] * item["quantity"] for item in items),
        card_name=card_name,
        signature_data=signature_data,
        shop_name=get_setting("shop_name"),
        paper_width=get_setting("paper_width"),
        receipt_layout=get_receipt_layout(),
        qr_code_image=generate_qr_code_base64(f"{server_url()}/receipt/{tx_id}"),
    )


@cashier_bp.route("/receipt/<int:tx_id>")
def view_receipt(tx_id):
    tx = db.get_or_404(Transaction, tx_id)
    return render_receipt(
        tx.id,
        tx.created_at or datetime.now(timezone.utc),
        [item.to_dict() for item in tx.items],
        tx.card.name if tx.card else "Gast",
        tx.signature_data,
    )


@cashier_bp.route("/receipt/preview")
def preview_receipt():
    return render_receipt("preview", datetime.now(timezone.utc), [
        {"product_name": "Brezel", "quantity": 2, "price_cents": 80},
        {"product_name": "Apfel", "quantity": 1, "price_cents": 50},
        {"product_name": "Milch", "quantity": 1, "price_cents": 120},
    ])


@cashier_bp.route("/receipt/latest")
def latest_receipt():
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
