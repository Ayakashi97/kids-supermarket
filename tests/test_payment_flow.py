import os
import time
import unittest
from datetime import datetime
from app import create_app
from app.db import db
from app.models import Product, Card, Transaction, TransactionItem
from app.config import Config
from app.services.socket_events import socketio, server_state


class TestConfig(Config):
    # Must be set before create_app(): it creates/migrates tables on startup and tearDown drops them
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"


class TestPaymentFlow(unittest.TestCase):
    def setUp(self):
        self.app = create_app(TestConfig)
        self.app_context = self.app.app_context()
        self.app_context.push()
        # Guard: never run drop_all against a real database
        assert db.engine.url.database in (None, "", ":memory:"), db.engine.url
        db.create_all()

        # Create test product & card
        self.product = Product(name="Test Brezel", price_cents=80, emoji="🥨", category="Backwaren")
        self.card = Card(nfc_uid="TEST_CARD_123", name="Test Kinder-Kunde", is_active=True)
        db.session.add(self.product)
        db.session.add(self.card)
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def test_payment_flow(self):
        client = socketio.test_client(self.app)
        self.assertTrue(client.is_connected())

        # 1. Start payment
        cart = [{
            "id": self.product.id,
            "name": self.product.name,
            "price_cents": self.product.price_cents,
            "quantity": 2,
            "emoji": "🥨"
        }]
        client.emit("start_payment", {"cart": cart})

        # Verify server state
        self.assertEqual(server_state["mode"], "waiting_for_payment")
        self.assertEqual(len(server_state["pending_cart"]), 1)

        # 2. Tap card
        client.emit("card_tapped", {"uid": "TEST_CARD_123"})

        # Received events
        received = client.get_received()
        event_names = [e["name"] for e in received]
        self.assertIn("payment_success", event_names)

        # Verify DB transaction saved
        tx = Transaction.query.filter_by(nfc_uid="TEST_CARD_123").first()
        self.assertIsNotNone(tx)
        self.assertEqual(tx.total_cents, 160)
        self.assertEqual(tx.card_id, self.card.id)
        self.assertEqual(len(tx.items), 1)
        self.assertEqual(tx.items[0].product_name, "Test Brezel")

    def test_unknown_card_error(self):
        client = socketio.test_client(self.app)
        cart = [{"id": self.product.id, "name": self.product.name, "price_cents": 80, "quantity": 1}]
        client.emit("start_payment", {"cart": cart})

        # Tap unknown card
        client.emit("card_tapped", {"uid": "UNKNOWN_UID_999"})

        received = client.get_received()
        event_names = [e["name"] for e in received]
        self.assertIn("payment_error", event_names)

    def test_direct_payment_without_card(self):
        from app.models import Setting
        db.session.add(Setting(key="nfc_mode", value="direct"))
        db.session.commit()

        client = socketio.test_client(self.app)
        cart = [{"id": self.product.id, "name": self.product.name, "price_cents": 80, "quantity": 3}]
        client.emit("start_payment", {"cart": cart})

        event_names = [e["name"] for e in client.get_received()]
        self.assertIn("payment_success", event_names)
        self.assertNotIn("waiting_for_payment", event_names)
        self.assertEqual(server_state["mode"], "idle")

        tx = Transaction.query.one()
        self.assertIsNone(tx.card_id)
        self.assertEqual(tx.total_cents, 240)

    def test_times_are_shown_in_local_time(self):
        old_tz = os.environ.get("TZ")
        os.environ["TZ"] = "Europe/Berlin"
        time.tzset()
        try:
            # 23:30 UTC is already the next day in Berlin
            db.session.add(Transaction(id=7, total_cents=80, created_at=datetime(2026, 12, 24, 23, 30)))
            db.session.commit()
            client = self.app.test_client()
            with client.session_transaction() as session:
                session["admin_logged_in"] = True

            receipt = client.get("/receipt/7").get_data(as_text=True)
            self.assertIn("25.12.2026", receipt)
            self.assertIn("00:30 Uhr", receipt)
            self.assertIn("25.12.2026 00:30", client.get("/admin/transactions").get_data(as_text=True))
            dashboard = client.get("/admin/").get_data(as_text=True)
            self.assertIn("25.12.2026 00:30", dashboard)
            self.assertNotIn("24.12", dashboard)
        finally:
            os.environ.pop("TZ") if old_tz is None else os.environ.update(TZ=old_tz)
            time.tzset()


if __name__ == "__main__":
    unittest.main()
