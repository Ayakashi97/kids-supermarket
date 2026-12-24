import os
import secrets
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR.parent / ".env")

# Ensure data directory exists
data_dir = BASE_DIR / "data"
data_dir.mkdir(parents=True, exist_ok=True)


# Was the default in version 1 and is public on GitHub, so it protects nothing
PUBLIC_SECRET_KEY = "supermarket-secret-key-change-me"


def load_secret_key(folder: Path) -> str:
    """Key that signs the login, created on the first start. Kept in the data folder to survive container rebuilds."""
    file = folder / "secret_key"
    if not file.exists() or not file.read_text().strip():
        file.touch(mode=0o600)
        file.write_text(secrets.token_hex(32))
    return file.read_text().strip()


class Config:
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "")
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", f"sqlite:///{data_dir / 'supermarkt.db'}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    SHOP_NAME = os.getenv("SHOP_NAME", "Kinder-Supermarkt")
    ADMIN_PIN = os.getenv("ADMIN_PIN", "1234")
    PRINTER_DEVICE = os.getenv("PRINTER_DEVICE", "/dev/usb/lp0")
    HTTP_PORT = int(os.getenv("HTTP_PORT", 80))
    HTTPS_PORT = int(os.getenv("HTTPS_PORT", 443))

    # Login key and safety copy; never served to browsers
    DATA_FOLDER = Path(os.getenv("DATA_FOLDER", data_dir))
    # Photos live in products/ and cards/ below this folder; served under /static/images/
    UPLOAD_FOLDER = Path(os.getenv("UPLOAD_FOLDER", BASE_DIR / "static" / "images"))
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB max upload size

    SESSION_COOKIE_SAMESITE = "Lax"

    # Shows the simulator. The Flask debugger is separate: it allows running code from the browser
    DEV_MODE = os.getenv("DEV_MODE", "false").lower() in ("true", "1", "yes")
    FLASK_DEBUG = os.getenv("FLASK_DEBUG", "false").lower() in ("true", "1", "yes")
