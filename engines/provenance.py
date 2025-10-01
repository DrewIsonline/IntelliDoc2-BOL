# engines/provenance.py
from __future__ import annotations

import hashlib, json, base64
from datetime import datetime
from io import BytesIO

# --- QR: prefer SVG (no Pillow); fall back gracefully if qrcode isn't available
_QR_OK = False
try:
    import qrcode
    from qrcode.image.svg import SvgImage
    _QR_OK = True
except Exception:
    _QR_OK = False

# --- Pin timestamps to PT if available (Python 3.9+)
try:
    from zoneinfo import ZoneInfo
    _PT = ZoneInfo("America/Los_Angeles")
except Exception:
    _PT = None


# ====================== Hashing / Bundle ======================

def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()

def compute_bundle_hash(bol: dict) -> tuple[str, str]:
    """
    bol_hash: deterministic SHA-256 over the BOL json (sorted keys, compact separators)
    bundle_hash: placeholder to include future artifacts (e.g., POD, photos). For now same as BOL.
    """
    bol_json = json.dumps(bol, sort_keys=True, separators=(",", ":")).encode("utf-8")
    bol_hash = sha256_bytes(bol_json)
    bundle_bytes = bol_json  # append more artifacts later
    bundle_hash = sha256_bytes(bundle_bytes)
    return bol_hash, bundle_hash


# ====================== QR generation ======================

def make_qr(data: str | None) -> str | None:
    """
    Returns a data URL for an SVG QR (data:image/svg+xml;base64,....),
    or None if qrcode isn't available or data is empty.
    """
    if not data or not _QR_OK:
        return None
    img = qrcode.make(data, image_factory=SvgImage)
    buf = BytesIO()
    img.save(buf)  # SVG bytes
    return "data:image/svg+xml;base64," + base64.b64encode(buf.getvalue()).decode("utf-8")


# ====================== Time ======================

def now_pt_iso() -> str:
    """
    ISO8601 timestamp in America/Los_Angeles when zoneinfo is available,
    else local naive time. Seconds precision to keep it tidy.
    """
    if _PT:
        return datetime.now(tz=_PT).isoformat(timespec="seconds")
    return datetime.now().isoformat(timespec="seconds")
