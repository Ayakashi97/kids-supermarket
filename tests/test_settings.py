"""Everything adjustable must be offered, stored, used and explained."""
import datetime
import io
import json
import os
import re
import shutil
import unittest
from html import unescape
from pathlib import Path
from unittest.mock import patch

import gevent

from app.db import db
from app.models import Category
from app.services.printer import COLUMNS, print_receipt, send_to_printer
from app.services.socket_events import socketio
from app.settings import CHOICES, DEFAULT_RECEIPT_LAYOUT, DEFAULTS, TEXTS, get_setting
from tests.test_version2 import Version2Test, photo

ROOT = Path(__file__).parent.parent
OTHER_VALUES = {
    "shop_name": "Emmas Laden", "shop_color": "#123abc", "currency": "Taler", "admin_pin": "987654",
    "max_prints_per_hour": "7", "printer_device": "/dev/usb/lp1", "base_url": "http://laden.local",
    "receipt_layout_json": json.dumps(DEFAULT_RECEIPT_LAYOUT[:3]),
}


class TestEverySetting(Version2Test):
    def page(self):
        return self.web.get("/admin/settings").get_data(as_text=True) + self.web.get("/admin/labels").get_data(as_text=True)

    def test_is_validated_offered_and_stored(self):
        self.assertEqual(set(DEFAULTS), set(CHOICES) | set(TEXTS) | {"ssl_enabled"})
        for key in set(DEFAULTS) - {"ssl_enabled"}:  # HTTPS needs a certificate first
            self.assertIn(f'name="{key}"', self.page(), key)
            for value in CHOICES.get(key) or [OTHER_VALUES[key]]:
                self.web.post("/admin/settings", data={key: value})
                self.assertEqual(get_setting(key), value, key)
                if key in CHOICES:
                    self.assertRegex(self.page(), rf'name="{key}" value="{re.escape(value)}" checked', key)
                elif key != "admin_pin":  # the PIN is not shown
                    self.assertIn(value, unescape(self.page()), key)

    def test_is_used_outside_of_the_settings_page(self):
        code = "".join(p.read_text() for p in (ROOT / "app").rglob("*.py") if p.name not in ("admin.py", "settings.py", "seed.py"))
        # login is in admin.py, the others have their own tests
        for key in set(DEFAULTS) - {"admin_pin", "receipt_layout_json", "dev_mode", "label_code", "label_size", "label_text"}:
            self.assertTrue(f'"{key}"' in code or f"'{key}'" in code, f"{key} has no effect")

    def test_is_explained_in_the_manual(self):
        manual = (ROOT / "docs" / "handbuch.md").read_text()
        page = unescape(self.page())
        for key in set(DEFAULTS) - {"receipt_layout_json"}:
            before = page[:page.index(f'name="{key}"')]
            label = re.findall(r"<legend>(.*?)</legend>|<label for=\"\w+\">(.*?)</label>", before)[-1]
            self.assertIn("".join(label), manual, key)
            for option in re.findall(rf'name="{key}"[^>]*><span>(.+?)</span>', page):
                self.assertIn(option, manual, key)

    def test_bad_values_are_refused(self):
        for key, value in {"shop_color": "red;background:url(//x)", "currency": "123456789", "base_url": "laden", "sound": "loud",
                           "products_per_page": "9999", "printer_device": "lp0", "receipt_layout_json": "{"}.items():
            before = get_setting(key)
            self.web.post("/admin/settings", data={key: value})
            self.assertEqual(get_setting(key), before, key)


    def test_fields_that_save_themselves_get_an_answer(self):
        save = lambda **data: self.web.post("/admin/settings", data=data)
        self.assertEqual(save(sound="off").status_code, 204)
        refused = save(currency="123456789")
        self.assertEqual((refused.status_code, refused.get_data(as_text=True)), (400, "Die Währung darf höchstens 8 Zeichen haben."))
        self.assertRegex(self.page(), r'<div id="messages" role="status">\s*</div>', "nothing may turn up later")
        self.assertIn("Gespeichert", self.web.post("/admin/settings", data={"section": "pin", "admin_pin": "4711"}, follow_redirects=True).get_data(as_text=True))
        # Every other setting needs a button, otherwise a change would be lost
        page = self.web.get("/admin/settings").get_data(as_text=True)
        for form in re.findall(r"<form.*?</form>", page, re.S):
            self.assertNotEqual("data-autosave" in form.split(">")[0], "<button class=\"button" in form, form[:80])

    def test_cards_page_tells_when_cards_are_not_used(self):
        self.assertIn("ohne Karte bezahlt", self.web.get("/admin/cards").get_data(as_text=True))
        self.web.post("/admin/settings", data={"nfc_mode": "touchscreen_simulation"})
        self.assertNotIn("ohne Karte bezahlt", self.web.get("/admin/cards").get_data(as_text=True))

    def test_code_for_the_terminal(self):
        self.assertIn("statt mit „localhost“", self.page())
        self.web.post("/admin/settings", data={"base_url": "http://192.168.1.50"})
        self.assertIn("http://192.168.1.50/terminal</a>", self.page())
        self.assertNotIn("localhost", self.page())


class TestEffects(Version2Test):
    def test_app_finds_the_shop_by_its_name(self):
        self.web.post("/admin/settings", data={"shop_name": "Lenas Laden"})
        answer = self.app.test_client().get("/api/health").json
        self.assertEqual((answer["service"], answer["shop_name"]), ("kinder-supermarkt-backend", "Lenas Laden"))

    def test_screens_get_changes_without_reload(self):
        screen = socketio.test_client(self.app)
        screen.get_received()
        self.web.post("/admin/settings", data={"sound": "off", "success_seconds": "20", "awake_minutes": "0", "shop_color": "#123abc",
                                               "dev_mode": "true", "products_per_page": "20", "currency": "Taler"})
        events = {e["name"]: e["args"] for e in screen.get_received()}
        self.assertIn("catalog_changed", events)
        state = events["state"][0]
        self.assertEqual([state[k] for k in ("sound", "success_seconds", "awake_minutes", "shop_color", "simulator")], ["off", 20, 0, "#123abc", True])
        catalog = self.web.get("/api/catalog").json
        self.assertEqual((catalog["products_per_page"], catalog["currency"]), (20, "Taler"))
        self.assertIn("Taler", catalog["shelves"][0]["products"][0]["price_formatted"])

    def test_shelf_photo_and_own_color(self):
        category = Category.query.first()
        form = {"name": "Markt", "emoji": "🥕", "color": "#abcdef", "is_active": "1"}
        self.web.post(f"/admin/categories/edit/{category.id}", data={**form, "photo": (photo(), "x.png")})
        shelf = next(s for s in self.web.get("/api/catalog").json["shelves"] if s["name"] == "Markt")
        self.assertEqual(shelf["color"], "#abcdef")
        with self.web.get(shelf["image_url"]) as response:
            self.assertEqual(response.status_code, 200)
        self.web.post(f"/admin/categories/edit/{category.id}", data={**form, "remove_photo": "1"})
        self.assertEqual(self.files("categories"), [])

    def print_test(self, **settings):
        device = self.tmp / "printer"
        device.write_bytes(b"")
        self.web.post("/admin/settings", data={"printer_device": str(device), "max_prints_per_hour": "500", **settings})
        ok, message = print_receipt({
            "id": 7, "total_cents": 12550, "created_at": "2026-12-24T10:00:00", "card_name": "Lena 👧",
            "items": [{"product_name": "Ein wirklich sehr langer Produktname für den Bon", "quantity": 2, "price_cents": 6275}],
        }, check_enabled=False)
        self.assertTrue(ok, message)
        # Without control sequences: ESC + command + parameter
        return re.sub(rb"\x1b[!-~].|\x1d[!-~].", b"", device.read_bytes()).decode("cp437", "replace")

    def test_paper_width_and_currency_on_the_printer(self):
        for width, columns in COLUMNS.items():
            for currency in ("€", "Muscheln", ""):
                text = self.print_test(paper_width=width, currency=currency)
                lines = [line for line in text.split("\n") if "Ein wirk" in line or set(line.strip()) == {"-"}]
                self.assertGreaterEqual(len(lines), 3)
                for line in lines:
                    self.assertEqual(len(line), columns, (width, currency, line))
                self.assertIn("125,50", text)
                self.assertIn("Kunde:  Lena\n", text)

    def test_print_mode_and_limit(self):
        device = self.tmp / "printer"
        product = self.web.get("/api/catalog").json["shelves"][0]["products"][0]
        for mode, prints, can_print in (("always", True, False), ("ask_cashier", False, True), ("never", False, False)):
            device.write_bytes(b"")
            self.web.post("/admin/settings", data={"printer_enabled": "true", "printer_device": str(device), "print_mode": mode, "nfc_mode": "direct"})
            till = socketio.test_client(self.app)
            till.emit("start_payment", {"cart": [{"id": product["id"], "quantity": 1}]})
            success = next(e["args"][0] for e in till.get_received() if e["name"] == "payment_success")
            self.assertEqual((device.stat().st_size > 0, success["can_print"]), (prints, can_print), mode)
        # One receipt was printed above
        self.web.post("/admin/settings", data={"max_prints_per_hour": "1"})
        device.write_bytes(b"")
        self.assertFalse(self.web.post(f"/api/print_receipt/{success['transaction_id']}").json["success"])
        self.assertEqual(device.stat().st_size, 0)

    def test_printer_without_paper_does_not_freeze_the_shop(self):
        device = self.tmp / "stuck"
        os.mkfifo(device)
        reader = os.open(device, os.O_RDONLY | os.O_NONBLOCK)  # is there, but takes nothing
        self.addCleanup(os.close, reader)
        others = []
        busy = gevent.spawn(lambda: [others.append(gevent.sleep(0.05)) for _ in range(100)])
        with patch("app.services.printer.PRINTER_TIMEOUT", 0.5):
            with self.assertRaises(TimeoutError):
                send_to_printer(str(device), b"x" * 1_000_000)
        busy.kill()
        self.assertGreater(len(others), 3, "everybody else has to go on meanwhile")

    def test_server_address_and_paper_width_on_the_receipt(self):
        self.web.post("/admin/settings", data={"base_url": "http://laden.test/", "paper_width": "80mm"})
        with patch("app.routes.cashier.generate_qr_code_base64", return_value="") as qr:
            self.assertIn("width: 80mm", self.web.get("/receipt/preview").get_data(as_text=True))
        qr.assert_called_once_with("http://laden.test/receipt/preview")
        with patch("escpos.printer.Dummy.qr") as qr:
            self.print_test()
        self.assertEqual(qr.call_args.args[0], "http://laden.test/receipt/7")

    def test_certificate_upload_turns_https_on_and_delete_off(self):
        from cryptography import x509
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import ec
        from app.utils import get_ssl_context

        self.app.root_path = str(self.tmp)  # never touch the real certificate
        self.addCleanup(shutil.rmtree, self.tmp / "data", ignore_errors=True)
        key = ec.generate_private_key(ec.SECP256R1())
        name = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "laden.local")])
        now = datetime.datetime.now(datetime.timezone.utc)
        cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key()).serial_number(1)
                .not_valid_before(now).not_valid_after(now + datetime.timedelta(days=1)).sign(key, hashes.SHA256())
                .public_bytes(serialization.Encoding.PEM))
        key_pem = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
        self.web.post("/admin/settings", data={
            "section": "https", "ssl_enabled": "false", "base_url": "",
            "ssl_cert_file": (io.BytesIO(cert), "c.pem"), "ssl_key_file": (io.BytesIO(key_pem), "k.pem"), "ssl_ca_file": (io.BytesIO(cert), "ca.pem"),
        })
        self.assertEqual((get_setting("ssl_enabled"), get_setting("base_url")), ("true", "https://laden.local"))
        cert_path, _ = get_ssl_context()
        self.assertEqual(Path(cert_path).read_bytes().count(b"BEGIN CERTIFICATE"), 2)
        response = self.web.post("/admin/settings/delete_cert")
        self.assertEqual(response.status_code, 302)
        self.assertEqual((get_setting("ssl_enabled"), get_setting("base_url")), ("false", "http://laden.local"))
        self.assertIsNone(get_ssl_context())

    def test_receipt_options_work_on_screen_and_paper(self):
        layout = [
            {"type": "shop_name", "enabled": True, "align": "left", "symbol": "★"},
            {"type": "meta", "enabled": True, "show_tx_id": False, "show_datetime": True},
            {"type": "items", "enabled": True, "label": "ZUSAMMEN"},
            {"type": "qrcode", "enabled": True, "caption": "Hier scannen"},
            {"type": "text", "enabled": False, "content": "Unsichtbar"},
        ]
        paper = self.print_test(receipt_layout_json=json.dumps(layout), currency="Taler")
        screen = self.web.get("/receipt/preview").get_data(as_text=True)
        self.assertIn("★ Kinder-Supermarkt ★", screen)
        self.assertIn("3,30 Taler", screen)
        for text in (paper, screen):
            for expected in ("ZUSAMMEN:", "Datum:", "Hier scannen"):
                self.assertIn(expected, text)
            for unexpected in ("Bon-Nr", "Unsichtbar", "SUMME", "€"):
                self.assertNotIn(unexpected, text)


if __name__ == "__main__":
    unittest.main()
