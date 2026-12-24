"""Uploaded photos: validate, normalise and delete."""
import logging
import uuid
from pathlib import Path

from flask import current_app
from PIL import Image, ImageOps, UnidentifiedImageError

from app.models import Card, Product

logger = logging.getLogger(__name__)

MAX_SIZE = (800, 800)


def _file(image_path: str) -> Path:
    """Map a DB path like 'images/products/x.webp' to the file in the upload folder."""
    return Path(current_app.config["UPLOAD_FOLDER"]) / Path(image_path).relative_to("images")


def save_image(upload, kind: str) -> str:
    """Store an uploaded photo as WebP (keeps transparency) and return its DB path.

    Raises ValueError with a message for the parent if the file is not a readable image.
    """
    try:
        with Image.open(upload.stream, formats=("JPEG", "PNG", "WEBP", "GIF")) as img:
            img = ImageOps.exif_transpose(img)
            img = img.convert("RGBA" if img.has_transparency_data else "RGB")
            img.thumbnail(MAX_SIZE)
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError, Image.DecompressionBombError):
        raise ValueError("Dieses Foto kann nicht gelesen werden. Bitte als JPEG oder PNG hochladen.")

    image_path = f"images/{kind}/{uuid.uuid4().hex}.webp"
    target = _file(image_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    img.save(target, "WEBP", quality=85)
    return image_path


def delete_image(image_path: str):
    """Delete a photo file after its row was changed. Files from version 1 may be shared by several rows."""
    if not image_path:
        return
    if Product.query.filter_by(image_path=image_path).first() or Card.query.filter_by(image_path=image_path).first():
        return
    try:
        _file(image_path).unlink(missing_ok=True)
    except (OSError, ValueError) as e:
        logger.warning("Could not delete image %s: %s", image_path, e)
