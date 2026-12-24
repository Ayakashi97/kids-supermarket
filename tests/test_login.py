import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.config import PUBLIC_SECRET_KEY, load_secret_key
from app.routes import admin
from tests.test_version2 import Version2Test


class TestLogin(Version2Test):
    def setUp(self):
        super().setUp()
        admin.wrong_pins.update(count=0, locked_until=0.0)
        self.addCleanup(admin.wrong_pins.update, count=0, locked_until=0.0)
        self.visitor = self.app.test_client()

    def login(self, pin):
        """True if the PIN was accepted."""
        return self.visitor.post("/admin/login", data={"pin": pin}).status_code == 302

    def test_lock_after_five_wrong_pins(self):
        with patch("app.routes.admin.time.monotonic", return_value=1000.0) as now:
            for _ in range(5):
                self.assertFalse(self.login("0000"))
            self.assertFalse(self.login("1234"), "locked, even with the right PIN")
            now.return_value += admin.LOCK_SECONDS - 1
            self.assertFalse(self.login("1234"))
            now.return_value += 1
            self.assertTrue(self.login("1234"))

    def test_right_pin_resets_the_count(self):
        for _ in range(3):
            for _ in range(4):
                self.assertFalse(self.login("0000"))
            self.assertTrue(self.login("1234"))


class TestSecretKey(unittest.TestCase):
    def test_created_once_private_and_kept(self):
        with tempfile.TemporaryDirectory() as folder:
            key = load_secret_key(Path(folder))
            self.assertEqual(len(key), 64)
            self.assertEqual((Path(folder) / "secret_key").stat().st_mode & 0o777, 0o600)
            self.assertEqual(load_secret_key(Path(folder)), key)
            (Path(folder) / "secret_key").write_text("")  # power loss while writing
            self.assertEqual(len(load_secret_key(Path(folder))), 64)

    def test_public_key_is_never_used(self):
        for configured in ("", PUBLIC_SECRET_KEY):
            with patch("app.load_secret_key", return_value="own") as load:
                self.assertEqual(self.start(configured), "own")
                load.assert_called_once()

    def start(self, configured):
        from app import create_app
        from app.config import Config
        with tempfile.TemporaryDirectory() as folder:
            config = type("C", (Config,), {"SECRET_KEY": configured, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:", "UPLOAD_FOLDER": Path(folder)})
            return create_app(config).config["SECRET_KEY"]


if __name__ == "__main__":
    unittest.main()
