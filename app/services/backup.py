"""Backup as one ZIP file with the database and all photos, and the way back."""
import logging
import re
import shutil
import sqlite3
import tempfile
import zipfile
from contextlib import contextmanager
from pathlib import Path

from flask import current_app

from app.db import db
from app.seed import prepare_database

logger = logging.getLogger(__name__)

DB_NAME = "supermarkt.db"
PHOTO_KINDS = ("products", "cards", "categories")
# Only pictures: they are served by the web server, so nothing else may get in
PHOTO_PATH = re.compile(rf"images/({'|'.join(PHOTO_KINDS)})/[\w-][\w.-]*\.(webp|jpe?g|png|gif)", re.IGNORECASE | re.ASCII)
TABLES = {"products", "categories", "cards", "transactions", "transaction_items", "settings"}
# Belong to this server and its parents. Not in the file, and restoring keeps the current values
DEVICE_SETTINGS = ("admin_pin", "base_url", "ssl_enabled", "ssl_cert_path", "ssl_key_path", "ssl_ca_path", "print_history_json")
MAX_UPLOAD = 500 * 1024 * 1024
MAX_UNPACKED = 1024 * 1024 * 1024


class BackupError(ValueError):
    """Message for the parents."""


def before_restore_file() -> Path:
    """State before the last restore, in case it was the wrong file."""
    return Path(current_app.config["DATA_FOLDER"]) / "before_restore.zip"


@contextmanager
def _live_database():
    db.session.remove()
    connection = db.engine.raw_connection()
    try:
        yield connection.driver_connection
    finally:
        connection.close()


@contextmanager
def _open(path: Path):
    connection = sqlite3.connect(path)
    try:
        yield connection
        connection.commit()
    finally:
        connection.close()


def _copy_from_live(path: Path):
    with _live_database() as live, _open(path) as copy:
        live.backup(copy)


def _copy_to_live(path: Path):
    """SQLite replaces everything or nothing here, even if the power fails."""
    with _live_database() as live, _open(path) as copy:
        copy.backup(live)


def _marks(values) -> str:
    return ",".join("?" * len(values))


def write_backup(file):
    """Write the ZIP to a path or an open file."""
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / DB_NAME
        _copy_from_live(copy)
        with _open(copy) as connection:
            connection.execute(f"DELETE FROM settings WHERE key IN ({_marks(DEVICE_SETTINGS)})", DEVICE_SETTINGS)
            connection.commit()
            connection.execute("VACUUM")  # deleted values would stay readable in the file
        with zipfile.ZipFile(file, "w") as archive:
            archive.write(copy, DB_NAME, zipfile.ZIP_DEFLATED)
            for kind in PHOTO_KINDS:
                for photo in sorted((Path(current_app.config["UPLOAD_FOLDER"]) / kind).glob("*")):
                    name = f"images/{kind}/{photo.name}"
                    if PHOTO_PATH.fullmatch(name):
                        archive.write(photo, name)


def _unpack(upload, database: Path, photos: Path):
    """Check the uploaded ZIP and unpack it. Nothing of the running shop is touched yet."""
    wrong_file = BackupError("Das ist keine Sicherung vom Kinder-Supermarkt.")
    try:
        with zipfile.ZipFile(upload) as archive:
            entries = [e for e in archive.infolist() if e.filename == DB_NAME or PHOTO_PATH.fullmatch(e.filename)]
            if DB_NAME not in {e.filename for e in entries}:
                raise wrong_file
            if sum(e.file_size for e in entries) > MAX_UNPACKED:
                raise BackupError("Die Sicherung ist zu groß.")
            for entry in entries:
                target = database if entry.filename == DB_NAME else photos / Path(entry.filename).relative_to("images")
                target.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(entry) as source, open(target, "wb") as file:
                    shutil.copyfileobj(source, file)
    except (zipfile.BadZipFile, NotImplementedError, RuntimeError, EOFError):  # damaged, unknown or encrypted
        raise wrong_file

    try:
        with _open(database) as connection:
            found = connection.execute("SELECT type, name FROM sqlite_master").fetchall()
            if not TABLES <= {name for kind, name in found if kind == "table"} or any(kind in ("trigger", "view") for kind, _ in found):
                raise wrong_file
            if connection.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise BackupError("Die Sicherung ist beschädigt.")
            # Rows without their photo fall back to the emoji
            for table in PHOTO_KINDS:
                if "image_path" not in {row[1] for row in connection.execute(f"PRAGMA table_info({table})")}:
                    continue
                for row_id, path in connection.execute(f"SELECT id, image_path FROM {table} WHERE image_path IS NOT NULL").fetchall():
                    if not PHOTO_PATH.fullmatch(str(path)) or not (photos / Path(path).relative_to("images")).is_file():
                        connection.execute(f"UPDATE {table} SET image_path = NULL WHERE id = ?", (row_id,))
            with _live_database() as live:
                current = live.execute(f"SELECT key, value FROM settings WHERE key IN ({_marks(DEVICE_SETTINGS)})", DEVICE_SETTINGS).fetchall()
            connection.execute(f"DELETE FROM settings WHERE key IN ({_marks(DEVICE_SETTINGS)})", DEVICE_SETTINGS)
            connection.executemany("INSERT INTO settings (key, value) VALUES (?, ?)", current)
    except sqlite3.DatabaseError:
        raise wrong_file


def _move_photos(source: Path, target: Path):
    for kind in PHOTO_KINDS:
        (target / kind).mkdir(parents=True, exist_ok=True)
        for photo in list((source / kind).glob("[!.]*")):
            photo.replace(target / kind / photo.name)


def restore_backup(upload):
    """Replace products, photos, cards, purchases and settings. Raises BackupError and changes nothing if that fails."""
    uploads = Path(current_app.config["UPLOAD_FOLDER"])
    # Photos wait next to their final place, so that moving them is quick and safe. The database must not: that folder is public
    with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory(dir=uploads, prefix=".restore-") as staging:
        new_db, old_db = Path(tmp) / "new.db", Path(tmp) / "old.db"
        new, old = Path(staging) / "new", Path(staging) / "old"
        old_moved = False
        try:
            _unpack(upload, new_db, new)
            safety_copy = before_restore_file()
            safety_copy.parent.mkdir(exist_ok=True)
            unfinished = safety_copy.with_suffix(".tmp")
            unfinished.touch(mode=0o600)
            write_backup(unfinished)
            unfinished.replace(safety_copy)
            _copy_from_live(old_db)
        except OSError as e:
            logger.error("Restore could not start: %s", e)
            raise BackupError("Das hat nicht geklappt, vielleicht ist der Speicher voll. Es wurde nichts geändert.")
        try:
            _move_photos(uploads, old)
            old_moved = True
            _move_photos(new, uploads)
            _copy_to_live(new_db)
            prepare_database()
            for table in db.metadata.sorted_tables:  # a missing column would break pages later
                db.session.execute(table.select().limit(1)).all()
        except Exception:
            logger.exception("Restore failed, going back")
            if old_moved:
                _move_photos(uploads, Path(staging) / "failed")
            _move_photos(old, uploads)
            _copy_to_live(old_db)
            prepare_database()
            raise BackupError("Die Sicherung passt nicht. Es wurde nichts geändert.")
