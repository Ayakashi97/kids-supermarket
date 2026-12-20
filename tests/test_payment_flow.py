import unittest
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


if __name__ == "__main__":
    unittest.main()
