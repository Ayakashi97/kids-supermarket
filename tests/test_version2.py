import io
import shutil
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from app import create_app
from app.config import Config
from app.db import db
from app.models import Card, Category, Product, Setting, Transaction, TransactionItem
from app.services.socket_events import IDLE_STATE, server_state, socketio


def photo(size=(1200, 600), mode="RGBA", fmt="PNG", exif=None):
    data = io.BytesIO()
    Image.new(mode, size, (200, 30, 30, 0) if mode == "RGBA" else (200, 30, 30)).save(data, fmt, **({"exif": exif} if exif else {}))
    data.seek(0)
    return data


class Version2Test(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.uploads = self.tmp / "images"
        self.start_app("sqlite:///:memory:")

    def start_app(self, uri):
        config = type("TestConfig", (Config,), {
            "TESTING": True, "SECRET_KEY": "test", "SQLALCHEMY_DATABASE_URI": uri, "UPLOAD_FOLDER": self.uploads, "DATA_FOLDER": self.tmp / "data",
        })
        self.app = create_app(config)
        self.context = self.app.app_context()
        self.context.push()
        server_state.update(IDLE_STATE)
        self.web = self.app.test_client()
        with self.web.session_transaction() as session:
            session["admin_logged_in"] = True

    def tearDown(self):
        db.session.remove()
        db.engine.dispose()
        self.context.pop()
        shutil.rmtree(self.tmp)

    def setting(self, key, value):
        db.session.merge(Setting(key=key, value=value))
        db.session.commit()

    def product_form(self, **changes):
        return {"name": "Oma's Kuchen", "price": "1,50", "category_id": Category.query.first().id, "emoji": "🍰", "is_active": "1", **changes}

    def files(self, kind="products"):
        return list((self.uploads / kind).iterdir())


class TestAdmin(Version2Test):
    def test_every_page_needs_login(self):
        anonymous = self.app.test_client()
        for rule in self.app.url_map.iter_rules():
            if rule.endpoint.startswith("admin.") and rule.endpoint != "admin.login":
                url = rule.rule
                for arg in ("product_id", "cat_id", "card_id", "tx_id"):
                    url = url.replace(f"<int:{arg}>", "1")
                url = url.replace("<any(up, down):direction>", "up")
                method = "POST" if "POST" in rule.methods else "GET"
                response = anonymous.open(url, method=method)
                self.assertEqual((response.status_code, response.headers.get("Location")), (302, "/admin/login"), url)

    def test_errors_are_friendly_for_people_and_plain_for_programs(self):
        for url, link in (("/nix", 'href="/"'), ("/admin/nix", 'href="/admin"')):
            response = self.web.get(url)
            page = response.get_data(as_text=True)
            self.assertEqual(response.status_code, 404)
            self.assertIn("Diese Seite gibt es nicht.", page)
            self.assertIn(link, page)
        self.assertNotIn("<svg", self.web.get("/api/nix").get_data(as_text=True))
        self.assertNotIn("<svg", self.web.get("/static/nix.png").get_data(as_text=True))
        too_big = self.web.post("/admin/products/new", data=self.product_form(photo=(io.BytesIO(b"x" * 17 * 1024 * 1024), "x.png")))
        self.assertEqual(too_big.status_code, 413)
        self.assertIn("Die Datei ist zu groß.", too_big.get_data(as_text=True))
        self.app.config["PROPAGATE_EXCEPTIONS"] = False
        with patch("app.routes.cashier.build_catalog", side_effect=RuntimeError("secret detail")):
            response = self.web.get("/")
        self.assertEqual(response.status_code, 500)
        self.assertIn("Das hat nicht geklappt.", response.get_data(as_text=True))
        self.assertNotIn("secret detail", response.get_data(as_text=True))

    def test_all_pages_render(self):
        product, category, card = Product.query.first(), Category.query.first(), Card(nfc_uid="A1", name="Lena", is_active=True)
        db.session.add(card)
        db.session.add(Transaction(total_cents=80, card=card, items=[TransactionItem(product_name="Brezel", price_cents=80, quantity=1)]))
        db.session.commit()
        for url in ("products", "products?sort=1", "products/new", f"products/edit/{product.id}", "categories/new", f"categories/edit/{category.id}",
                    "cards", "cards/new", f"cards/edit/{card.id}", "transactions", "settings"):
            self.assertEqual(self.web.get(f"/admin/{url}").status_code, 200, url)
        for url in ("/", "/terminal", "/receipt/1", "/receipt/preview", "/manifest.json", "/manifest-terminal.json", "/manifest-admin.json", "/sw.js"):
            with self.web.get(url) as response:
                self.assertEqual(response.status_code, 200, url)

    def test_create_and_edit_product_with_photo(self):
        self.web.post("/admin/products/new", data=self.product_form(photo=(photo(), "../x.PNG")))
        product = Product.query.filter_by(name="Oma's Kuchen").one()
        self.assertEqual(product.price_cents, 150)
        with Image.open(self.files()[0]) as img:
            self.assertEqual((img.format, img.size, img.mode), ("WEBP", (800, 400), "RGBA"))  # transparency survives
        with self.web.get(f"/static/{product.image_path}") as response:
            self.assertEqual(response.status_code, 200)

        # A new photo replaces the file, removing it deletes the file
        old = product.image_path
        self.web.post(f"/admin/products/edit/{product.id}", data=self.product_form(photo=(photo(), "x.png")))
        self.assertNotEqual(product.image_path, old)
        self.assertEqual(len(self.files()), 1)
        self.web.post(f"/admin/products/edit/{product.id}", data=self.product_form(remove_photo="1"))
        self.assertIsNone(product.image_path)
        self.assertEqual(self.files(), [])

    def test_phone_photo_is_turned_upright(self):
        exif = Image.Exif()
        exif[0x0112] = 6  # rotated by 90 degrees
        self.web.post("/admin/products/new", data=self.product_form(photo=(photo((400, 200), "RGB", "JPEG", exif), "a.jpg")))
        with Image.open(self.files()[0]) as img:
            self.assertEqual(img.size, (200, 400))

    def test_bad_input_changes_nothing(self):
        before = Product.query.count()
        for changes in ({"price": "abc"}, {"price": "NaN"}, {"price": "-1"}, {"price": "Infinity"}, {"name": " "}, {"category_id": "999"},
                        {"photo": (io.BytesIO(b"<script>alert(1)</script>"), "x.html")}, {"photo": (io.BytesIO(photo().read()[:200]), "x.png")}):
            response = self.web.post("/admin/products/new", data=self.product_form(**changes))
            self.assertEqual(response.status_code, 200, changes)
            self.assertIn("flash danger", response.get_data(as_text=True))
        self.assertEqual(Product.query.count(), before)
        self.assertEqual(self.files(), [])

    def test_photo_shared_in_version_1_is_kept(self):
        self.uploads.joinpath("products/apfel.jpg").write_bytes(b"x")
        first, second = Product.query.limit(2)
        first.image_path = second.image_path = "images/products/apfel.jpg"
        db.session.commit()
        self.web.post(f"/admin/products/delete/{first.id}")
        self.assertEqual(len(self.files()), 1)
        self.web.post(f"/admin/products/delete/{second.id}")
        self.assertEqual(self.files(), [])

    def test_nfc_tag_can_only_belong_to_one_thing(self):
        Product.query.first().nfc_uid = "04:AA:BB"
        db.session.commit()
        response = self.web.post("/admin/cards/new", data={"name": "Lena", "nfc_uid": "04aabb", "is_active": "1"})
        self.assertIn("gehört schon zu", response.get_data(as_text=True))
        self.assertIsNone(Card.query.filter_by(name="Lena").first())

    def test_card_without_nfc_and_pin_rules(self):
        self.web.post("/admin/cards/new", data={"name": "Oma", "pin": "12", "is_active": "1"})
        self.assertIsNone(Card.query.filter_by(name="Oma").first())
        self.web.post("/admin/cards/new", data={"name": "Oma", "pin": "4711", "is_active": "1"})
        self.assertTrue(Card.query.filter_by(name="Oma").one().nfc_uid.startswith("TOUCH-"))
        self.assertNotIn("4711", self.web.get("/api/cards").get_data(as_text=True))

    def test_purchases_survive_deleting_the_card(self):
        card = Card.query.first()
        db.session.add(Transaction(id=5, total_cents=80, card=card, items=[TransactionItem(product_name="Brezel", price_cents=80, quantity=1)]))
        db.session.commit()
        self.web.post(f"/admin/cards/delete/{card.id}")
        self.assertIsNotNone(db.session.get(Transaction, 5))
        self.assertIn("Gast", self.web.get("/admin/transactions").get_data(as_text=True))
        self.assertEqual(self.web.get("/receipt/5").status_code, 200)

    def test_shelf_rename_hide_and_delete(self):
        category = Category.query.order_by(Category.sort_order).first()
        names = {p.name for p in Product.query.filter_by(category=category.name)}
        form = {"name": "Markt", "emoji": "🥕", "color": category.color, "is_active": "1"}
        self.web.post(f"/admin/categories/edit/{category.id}", data=form)
        self.assertEqual({p.name for p in Product.query.filter_by(category="Markt")}, names)
        self.assertIn("Markt", [s["name"] for s in self.web.get("/api/catalog").json["shelves"]])

        form.pop("is_active")
        self.web.post(f"/admin/categories/edit/{category.id}", data=form)
        self.assertNotIn("Markt", [s["name"] for s in self.web.get("/api/catalog").json["shelves"]])
        # Editing a product must not move it out of a hidden shelf
        self.assertIn(f'value="{category.id}" selected', self.web.get(f"/admin/products/edit/{Product.query.filter_by(category='Markt').first().id}").get_data(as_text=True))

        self.web.post(f"/admin/categories/delete/{category.id}")
        self.assertIsNotNone(db.session.get(Category, category.id))  # not empty

    def test_sorting(self):
        category = Category.query.order_by(Category.sort_order).first()
        order = lambda: [p["id"] for p in self.web.get("/api/catalog").json["shelves"][0]["products"]]
        first, second = order()[:2]
        self.web.post(f"/admin/products/move/{second}/up")
        self.assertEqual(order()[:2], [second, first])
        self.web.post(f"/admin/products/move/{second}/up")  # already first
        self.assertEqual(order()[:2], [second, first])
        self.web.post(f"/admin/categories/move/{category.id}/down")
        self.assertEqual(self.web.get("/api/catalog").json["shelves"][1]["id"], category.id)

    def test_settings_validation(self):
        self.web.post("/admin/settings", data={"admin_pin": "abc"})
        self.assertEqual(db.session.get(Setting, "admin_pin").value, "1234")
        self.web.post("/admin/settings", data={"admin_pin": "98765", "nfc_mode": "evil", "show_names": "true"})
        self.assertEqual(db.session.get(Setting, "admin_pin").value, "98765")
        self.assertIsNone(db.session.get(Setting, "nfc_mode"))
        self.assertTrue(self.web.get("/api/catalog").json["show_names"])

    def test_changes_reach_the_cashier(self):
        cashier = socketio.test_client(self.app)
        cashier.get_received()
        self.web.post("/admin/products/new", data=self.product_form())
        self.assertIn("catalog_changed", [e["name"] for e in cashier.get_received()])

    def test_clear_purchases_removes_items(self):
        db.session.add(Transaction(total_cents=80, items=[TransactionItem(product_name="Brezel", price_cents=80, quantity=1)]))
        db.session.commit()
        self.web.post("/admin/transactions/clear")
        self.assertEqual((Transaction.query.count(), TransactionItem.query.count()), (0, 0))


class TestPayment(Version2Test):
    def setUp(self):
        super().setUp()
        self.card = Card(nfc_uid="04:11:22", name="Lena", pin="4711", is_active=True)
        db.session.add(self.card)
        self.setting("nfc_mode", "web_nfc")
        self.cashier = socketio.test_client(self.app)
        self.cart = {"cart": [{"id": Product.query.first().id, "quantity": 2, "price_cents": 1}]}

    def events(self, client=None):
        return {e["name"]: (e["args"] or [None])[0] for e in (client or self.cashier).get_received()}

    def test_price_comes_from_the_server(self):
        self.setting("nfc_mode", "direct")
        self.cashier.emit("start_payment", self.cart)
        self.assertEqual(Transaction.query.one().total_cents, 2 * Product.query.first().price_cents)

    def test_exact_pin(self):
        self.setting("pin_mode", "exact_match")
        self.cashier.emit("start_payment", self.cart)
        self.cashier.emit("card_tapped", {"uid": "041122"})
        self.assertEqual(server_state["mode"], "waiting_for_pin")
        self.cashier.emit("submit_pin", {"pin": "0000"})
        self.assertIn("pin_error", self.events())
        self.assertEqual(Transaction.query.count(), 0)
        self.cashier.emit("submit_pin", {"pin": "4711"})
        self.assertEqual(Transaction.query.one().card_id, self.card.id)
        self.assertEqual(server_state["mode"], "idle")

    def test_signature_accepts_only_images(self):
        self.setting("pin_mode", "signature")
        for sent, stored in (("data:image/png;base64,AAAA", "data:image/png;base64,AAAA"), ('x" onerror="alert(1)', None)):
            self.cashier.emit("start_payment", self.cart)
            self.cashier.emit("card_selected", {"id": self.card.id})
            self.cashier.emit("submit_signature", {"signature": sent})
            self.assertEqual(Transaction.query.order_by(Transaction.id.desc()).first().signature_data, stored)

    def test_screen_that_connects_late_gets_the_running_payment(self):
        self.cashier.emit("start_payment", self.cart)
        state = self.events(socketio.test_client(self.app))["state"]
        self.assertEqual(state["mode"], "waiting_for_payment")
        self.assertIn("Lena", [c["name"] for c in state["cards"]])
        self.assertNotIn("pin", state["cards"][0])

    def test_cancel_and_inactive_card(self):
        self.card.is_active = False
        db.session.commit()
        self.cashier.emit("start_payment", self.cart)
        self.cashier.emit("card_tapped", {"uid": self.card.nfc_uid})
        self.assertIn("payment_error", self.events())
        self.cashier.emit("cancel_payment")
        self.assertEqual(self.events()["state"]["mode"], "idle")
        self.assertEqual(Transaction.query.count(), 0)

    def test_webhook_pays_and_reports_the_truth(self):
        self.assertEqual(self.web.get("/api/nfc_tap?uid=041122").json["result"], "ignored")
        self.cashier.emit("start_payment", self.cart)
        self.assertEqual(self.web.post("/api/nfc_tap", json={"uid": "nope"}).json["result"], "rejected")
        self.assertEqual(self.web.post("/api/nfc_tap", json={"uid": "041122"}).json["result"], "paid")
        self.assertEqual(Transaction.query.count(), 1)

    def test_registration_ends_when_the_admin_page_closes(self):
        admin = socketio.test_client(self.app)
        admin.emit("start_registration", {"target": "product"})
        self.assertEqual(server_state["mode"], "waiting_for_registration")
        admin.disconnect()
        self.assertEqual(server_state["mode"], "idle")

    def test_registration_does_not_interrupt_a_payment(self):
        self.cashier.emit("start_payment", self.cart)
        admin = socketio.test_client(self.app)
        admin.emit("start_registration", {"target": "card"})
        self.assertIn("registration_refused", self.events(admin))
        self.assertEqual(server_state["mode"], "waiting_for_payment")

    def test_hand_scanner(self):
        product = Product.query.first()
        product.nfc_uid = "04:AA"
        self.setting("scanner_mode", "enabled")
        self.cashier.emit("card_tapped", {"uid": "04aa"})
        self.assertEqual(self.events()["product_scanned"]["id"], product.id)


class TestUpgrade(Version2Test):
    def test_version_1_database_is_upgraded_and_still_works_there(self):
        db.session.remove()
        self.context.pop()
        path = self.tmp / "old.db"
        old = sqlite3.connect(path)
        old.executescript("""
            CREATE TABLE categories (id INTEGER PRIMARY KEY, name VARCHAR(50) NOT NULL UNIQUE, emoji VARCHAR(10), sort_order INTEGER NOT NULL, is_active BOOLEAN NOT NULL);
            CREATE TABLE products (id INTEGER PRIMARY KEY, name VARCHAR(100) NOT NULL, price_cents INTEGER NOT NULL, emoji VARCHAR(10), image_path VARCHAR(255), category VARCHAR(50), is_active BOOLEAN NOT NULL, created_at DATETIME);
            CREATE TABLE cards (id INTEGER PRIMARY KEY, nfc_uid VARCHAR(50) NOT NULL UNIQUE, name VARCHAR(100) NOT NULL, image_path VARCHAR(255), is_active BOOLEAN NOT NULL, created_at DATETIME, last_used_at DATETIME);
            CREATE TABLE transactions (id INTEGER PRIMARY KEY, total_cents INTEGER NOT NULL, card_id INTEGER, nfc_uid VARCHAR(50), status VARCHAR(20), created_at DATETIME);
            CREATE TABLE transaction_items (id INTEGER PRIMARY KEY, transaction_id INTEGER NOT NULL, product_id INTEGER, product_name VARCHAR(100) NOT NULL, price_cents INTEGER NOT NULL, quantity INTEGER NOT NULL);
            CREATE TABLE settings (key VARCHAR(50) PRIMARY KEY, value TEXT NOT NULL);
            INSERT INTO categories VALUES (1, 'Obst', '🍎', 0, 1);
            INSERT INTO products VALUES (1, 'Apfel', 50, '🍎', NULL, 'Obst', 1, NULL);
            INSERT INTO settings VALUES ('nfc_mode', 'hardware');
            INSERT INTO transaction_items VALUES (1, 99, 1, 'Waise', 50, 1);
        """)
        old.close()
        self.start_app(f"sqlite:///{path}")
        shelf = self.web.get("/api/catalog").json["shelves"][0]
        self.assertEqual((shelf["name"], [p["name"] for p in shelf["products"]]), ("Obst", ["Apfel"]))
        self.assertTrue(shelf["color"])
        self.assertEqual(db.session.get(Product, 1).category_id, 1)
        self.assertEqual(db.session.get(Setting, "nfc_mode").value, "web_nfc")
        self.assertEqual(TransactionItem.query.count(), 0)

        # Version 1 does not know the new columns
        with sqlite3.connect(path) as v1:
            v1.execute("INSERT INTO products (name, price_cents, category, is_active) VALUES ('Birne', 60, 'Obst', 1)")
        v1.close()
        db.session.expire_all()
        self.assertEqual(len(self.web.get("/api/catalog").json["shelves"][0]["products"]), 2)


if __name__ == "__main__":
    unittest.main()
