"""Barcode scanner at the cashier and the stickers for it."""
import re

from app.db import db
from app.models import Card, Product
from app.services.socket_events import server_state, socketio
from app.utils import product_code, product_id_from_code
from tests.test_version2 import Version2Test

MILK = "4006381333931"


class TestScanner(Version2Test):
    def setUp(self):
        super().setUp()
        self.setting("barcode_scanner", "bluetooth")
        self.product = Product.query.first()
        self.cashier = socketio.test_client(self.app)

    def scan(self, code, client=None):
        return (client or self.cashier).emit("code_scanned", {"code": code}, callback=True)

    def test_sticker_number(self):
        self.assertEqual(product_code(12), "2000000000121")  # check digit confirmed with a barcode library
        for product_id in (1, 7, 99, 12345):
            self.assertEqual(product_id_from_code(product_code(product_id)), product_id)
        for wrong in ("", MILK, "2000000000122", "200000000012", "2000000000121x", "²000000000121", "0411223344"):
            self.assertIsNone(product_id_from_code(wrong), wrong)

    def test_sticker_puts_the_product_on_the_belt(self):
        other = socketio.test_client(self.app)
        other.get_received()
        self.assertEqual(self.scan(product_code(self.product.id)), {"result": "product", "id": self.product.id})
        self.assertNotIn("product_scanned", [e["name"] for e in other.get_received()])  # only for the scanning screen

    def test_real_packaging(self):
        self.assertEqual(self.scan(MILK), {"result": "unknown"})
        self.product.nfc_uid = MILK
        db.session.commit()
        self.assertEqual(self.scan(f" {MILK} ")["id"], self.product.id)
        self.assertEqual(self.scan(product_code(self.product.id))["id"], self.product.id)  # its sticker still works

    def test_unusable_codes(self):
        self.product.is_active = False
        db.session.commit()
        self.assertEqual(self.scan(product_code(self.product.id)), {"result": "unknown"})
        self.assertEqual(self.scan(product_code(99999)), {"result": "unknown"})
        self.assertEqual(self.scan("x" * 5000), {"result": "unknown"})
        self.assertEqual(self.scan("  "), {"result": "ignored"})
        self.assertEqual(self.cashier.emit("code_scanned", None, callback=True), {"result": "ignored"})

    def test_switched_off_still_answers_the_test(self):
        self.setting("barcode_scanner", "off")
        parents = socketio.test_client(self.app)
        parents.get_received()
        self.assertEqual(self.scan(product_code(self.product.id)), {"result": "ignored"})
        self.assertIn({"code": product_code(self.product.id), "product": self.product.name},
                      [e["args"][0] for e in parents.get_received() if e["name"] == "code_read"])

    def test_goods_never_disturb_a_payment(self):
        db.session.add(Card(nfc_uid=MILK, name="Lena", is_active=True))
        self.setting("nfc_mode", "web_nfc")
        self.cashier.emit("start_payment", {"cart": [{"id": self.product.id, "quantity": 1}]})
        self.cashier.get_received()
        self.assertEqual(self.scan(MILK), {"result": "ignored"})
        self.assertEqual(server_state["mode"], "waiting_for_payment")
        self.assertNotIn("payment_error", [e["name"] for e in self.cashier.get_received()])

    def test_parents_read_a_package_at_the_cashier(self):
        parents = socketio.test_client(self.app)
        parents.emit("start_registration", {"target": "product"})
        parents.get_received()
        self.assertEqual(self.scan(MILK), {"result": "captured"})
        self.assertEqual([e["args"][0] for e in parents.get_received() if e["name"] == "card_captured"], [{"uid": MILK}])
        self.assertEqual(server_state["mode"], "idle")
        # Goods must not become a customer card
        parents.emit("start_registration", {"target": "card"})
        self.assertEqual(self.scan(MILK), {"result": "ignored"})
        self.assertEqual(server_state["mode"], "waiting_for_registration")

    def test_code_belongs_to_one_product(self):
        for code in (MILK, product_code(self.product.id)):
            self.product.nfc_uid = MILK
            db.session.commit()
            page = self.web.post("/admin/products/new", data=self.product_form(nfc_uid=code)).get_data(as_text=True)
            self.assertIn(f"gehört schon zu „{self.product.name}“", page)
        # Its own number is allowed
        self.web.post(f"/admin/products/edit/{self.product.id}", data=self.product_form(nfc_uid=product_code(self.product.id)))
        self.assertEqual(db.session.get(Product, self.product.id).nfc_uid, product_code(self.product.id))


class TestStickers(Version2Test):
    def names(self, url="/admin/labels"):
        return re.findall(r'class="sticker" data-name="(.*?)"', self.web.get(url).get_data(as_text=True))

    def test_every_visible_product_or_just_one(self):
        hidden = Product.query.first()
        hidden.is_active = False
        db.session.commit()
        self.assertEqual(len(self.names()), Product.query.count() - 1)
        self.assertNotIn(hidden.name, self.names())
        self.assertEqual(self.names(f"/admin/labels?product={hidden.id}"), [hidden.name])
        self.assertEqual(self.web.get("/admin/labels?product=99999").status_code, 404)

    def test_look_is_remembered(self):
        self.web.post("/admin/settings", data={"label_code": "barcode"})
        self.web.post("/admin/settings", data={"label_size": "large"})
        self.web.post("/admin/settings", data={"label_text": "price"})
        page = self.web.get("/admin/labels").get_data(as_text=True)
        self.assertIn('data-code="barcode" data-size="large" data-text="price"', page)
        self.assertNotIn('class="flash', page)
