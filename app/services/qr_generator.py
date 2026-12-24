import io
import base64
import logging
from itertools import groupby

import qrcode
from barcode.ean import EuropeanArticleNumber13
from markupsafe import Markup

logger = logging.getLogger(__name__)


def generate_qr_code_base64(data_url: str) -> str:
    """Generates a base64 Data-URI PNG image for the given URL/text."""
    try:
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=6,
            border=2,
        )
        qr.add_data(data_url)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        buffered = io.BytesIO()
        img.save(buffered, format="PNG")
        img_str = base64.b64encode(buffered.getvalue()).decode("utf-8")
        return f"data:image/png;base64,{img_str}"
    except Exception as e:
        logger.warning("Could not create QR code: %s", e)
        return ""


def _svg(rows: list, css_class: str) -> Markup:
    """Vector graphic of dark and light modules, so that small stickers print sharply."""
    path = ""
    for y, row in enumerate(rows):
        x = 0
        for dark, run in groupby(row):
            length = len(list(run))
            if dark:
                path += f"M{x} {y}h{length}v1h-{length}z"
            x += length
    return Markup(f'<svg class="{css_class}" viewBox="0 0 {len(rows[0])} {len(rows)}" preserveAspectRatio="none" aria-hidden="true"><path d="{path}"/></svg>')


def qr_svg(digits: str) -> Markup:
    # 13 digits still fit the smallest QR code at the highest error correction, good for scratched stickers
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_H, border=4)
    qr.add_data(digits)
    return _svg(qr.get_matrix(), "qr")


def barcode_svg(digits: str) -> Markup:
    bars = EuropeanArticleNumber13(digits).build()[0]
    quiet = [False] * 11  # scanners need this white space at both ends
    return _svg([quiet + [bar == "1" for bar in bars] + quiet], "barcode")
