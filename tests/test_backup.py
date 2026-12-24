"""Backup and restore must never lose or expose anything."""
import io
import sqlite3
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from app.db import db
from app.models import Card, Category, Product, Transaction, TransactionItem
from app.services import backup
from app.services.socket_events import server_state, socketio
from app.settings import get_setting
from tests.test_version2 import Version2Test, photo


class TestBackup(Version2Test):
    def add_product(self, name):
        self.web.post("/admin/products/new", data=self.product_form(name=name, photo=(photo(), "x.png")))
        return Product.query.filter_by(name=name).one()

    def download(self):
        with self.web.get("/admin/backup") as response:
            self.assertEqual(response.status_code, 200)
            return response.data

    def upload(self, data):
        response = self.web.post("/admin/restore", data={"backup": (io.BytesIO(data), "b.zip")}, follow_redirects=True)
        db.session.remove()
        return response.get_data(as_text=True)

    def state(self):
        return (sorted(p.name for p in Product.query), sorted(c.name for c in Card.query), Transaction.query.count(),
                get_setting("shop_name"), sorted(f.name for f in self.files() + self.files("cards")))

    def rebuild(self, data, change_db=None, extra=()):
        """The same ZIP with a changed database and more files."""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "x.db"
            source = zipfile.ZipFile(io.BytesIO(data))
            path.write_bytes(source.read(backup.DB_NAME))
            if change_db:
                connection = sqlite3.connect(path)
                connection.executescript(change_db)
                connection.close()
            out = io.BytesIO()
            with zipfile.ZipFile(out, "w") as target:
                target.write(path, backup.DB_NAME)
                for name in source.namelist():
                    if name != backup.DB_NAME:
                        target.writestr(name, source.read(name))
                for name, content in extra:
                    target.writestr(name, content)
            return out.getvalue()

    def test_round_trip_and_undo(self):
        kept = self.add_product("Kuchen")
        db.session.add(Transaction(total_cents=80, items=[TransactionItem(product_name="Kuchen", price_cents=80, quantity=1)]))
        db.session.commit()
        self.web.post("/admin/settings", data={"shop_name": "Emmas Laden", "admin_pin": "4711"})
        before, picture = self.state(), self.uploads.parent / kept.image_path
        content = picture.read_bytes()
        data = self.download()

        self.web.post(f"/admin/products/delete/{kept.id}")
        self.web.post("/admin/transactions/clear")
        self.add_product("Neu")
        self.web.post("/admin/settings", data={"shop_name": "Anders", "admin_pin": "9999", "base_url": "http://pi.local"})
        changed = self.state()
        server_state.update(mode="waiting_for_payment", pending_cart=[{"id": 1, "price_cents": 1, "quantity": 1}])
        till = socketio.test_client(self.app)
        till.get_received()
        self.assertIn("Alles wiederhergestellt", self.upload(data))
        self.assertEqual(self.state(), before)
        self.assertEqual(picture.read_bytes(), content)
        self.assertEqual((get_setting("admin_pin"), get_setting("base_url")), ("9999", "http://pi.local"), "belongs to this server")
        self.assertIn("catalog_changed", [e["name"] for e in till.get_received()])
        self.assertEqual(server_state["mode"], "idle")

        # Wrong file? The state before is still there
        with self.web.get("/admin/backup/before_restore") as response:
            undo = response.data
        self.upload(undo)
        self.assertEqual(self.state(), changed)
        self.assertEqual([p.name for p in self.uploads.iterdir() if p.name.startswith(".")], [])

    def test_no_secrets_in_the_file(self):
        self.web.post("/admin/settings", data={"admin_pin": "83746152"})
        archive = zipfile.ZipFile(io.BytesIO(self.download()))
        self.assertEqual(archive.namelist(), [backup.DB_NAME])
        self.assertNotIn(b"83746152", archive.read(backup.DB_NAME))

    def test_wrong_files_change_nothing(self):
        self.add_product("Kuchen")
        good, before = self.download(), self.state()
        empty = io.BytesIO()
        zipfile.ZipFile(empty, "w").close()
        no_database = io.BytesIO()
        with zipfile.ZipFile(no_database, "w") as archive:
            archive.writestr(backup.DB_NAME, b"hello")
        damaged = bytearray(good)
        damaged[2000:2400] = b"x" * 400
        for name, data in {
            "nothing": b"", "text": b"hello", "empty zip": empty.getvalue(), "no database": no_database.getvalue(), "damaged": bytes(damaged),
            "half": good[:len(good) // 2], "table missing": self.rebuild(good, "DROP TABLE cards"),
            "trigger": self.rebuild(good, "CREATE TRIGGER t AFTER INSERT ON cards BEGIN DELETE FROM products; END"),
            "column missing in purchases": self.rebuild(good, "ALTER TABLE transaction_items DROP COLUMN quantity"),
            "column missing": self.rebuild(good, "ALTER TABLE products DROP COLUMN price_cents"),
        }.items():
            with self.subTest(name):
                self.assertIn('class="flash danger"', self.upload(data))
                self.assertEqual(self.state(), before)
        with patch.object(backup, "MAX_UNPACKED", 1000):
            self.assertIn("zu groß", self.upload(good))
        with patch("app.routes.admin.MAX_UPLOAD", 1000):
            self.assertIn("zu groß", self.upload(good))
        self.assertEqual(self.state(), before)

    def test_failure_in_the_middle_goes_back(self):
        self.add_product("Kuchen")
        data = self.download()
        self.add_product("Neu")
        before = self.state()
        real_move, moves = backup._move_photos, []

        def failing_move(source, target):
            moves.append(source)
            if len(moves) == 2:
                raise OSError("disk full")
            real_move(source, target)

        with patch.object(backup, "_move_photos", failing_move):
            self.assertIn("nichts geändert", self.upload(data))
        self.assertEqual(self.state(), before)
        with patch.object(backup, "prepare_database", side_effect=[RuntimeError("migration"), None]):
            self.assertIn("nichts geändert", self.upload(data))
        self.assertEqual(self.state(), before)

    def test_foreign_files_and_paths_do_not_get_in(self):
        product = self.add_product("Kuchen")
        data = self.rebuild(self.download(), f"UPDATE products SET image_path = 'images/../../secret' WHERE id = {product.id}", [
            ("images/products/evil.html", "<script>"), ("../outside.png", "x"), ("images/products/../../out.png", "x"), ("images/products/.hidden.png", "x"),
        ])
        self.assertIn("Alles wiederhergestellt", self.upload(data))
        self.assertIsNone(Product.query.filter_by(name="Kuchen").one().image_path)
        self.assertEqual([f.suffix for f in self.files()], [".webp"])
        self.assertEqual(sorted(p.name for p in self.tmp.iterdir()), ["data", "images"])

    def test_backup_from_an_older_version(self):
        data = self.rebuild(self.download(), "ALTER TABLE categories DROP COLUMN image_path; ALTER TABLE categories DROP COLUMN color; ALTER TABLE products DROP COLUMN sort_order")
        self.assertIn("Alles wiederhergestellt", self.upload(data))
        self.assertTrue(all(c.color for c in Category.query))
        self.assertEqual(self.web.get("/admin/products").status_code, 200)


class TestBackupWithFile(TestBackup):
    """The same with a database file instead of one in memory, as on the Raspberry Pi."""
    def start_app(self, uri):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        super().start_app(f"sqlite:///{folder.name}/shop.db")


if __name__ == "__main__":
    unittest.main()
