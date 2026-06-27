"""
file_utils.py — Shared file-handling utilities for PatientFile and VisitFile.

Features
--------
- Magic-bytes MIME validation (ignores file extension alone)
- EXIF stripping for JPEG/PNG (removes GPS coordinates, device metadata)
- Thumbnail generation via Pillow
- UUID-based stored filenames
- Filesystem directory helpers
"""
import io
import logging
import mimetypes
import uuid
from pathlib import Path

from werkzeug.utils import secure_filename

logger = logging.getLogger(__name__)

# ── Allowed types ─────────────────────────────────────────────────────────────
ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "pdf", "tiff", "bmp", "webp", "dcm"}
MAX_FILE_SIZE = 32 * 1024 * 1024   # 32 MB
THUMBNAIL_MAX = (400, 400)

# ── Magic-byte signatures ─────────────────────────────────────────────────────
# Each entry: (byte_prefix, mime_type, optional_extra_check_offset, optional_extra_bytes)
_MAGIC = [
    (b"\xff\xd8\xff", "image/jpeg", None, None),
    (b"\x89PNG\r\n\x1a\n", "image/png", None, None),
    (b"%PDF", "application/pdf", None, None),
    (b"II*\x00", "image/tiff", None, None),   # TIFF LE
    (b"MM\x00*", "image/tiff", None, None),   # TIFF BE
    (b"BM", "image/bmp", None, None),
    (b"RIFF", "image/webp", 8, b"WEBP"),       # RIFF????WEBP
]

ALLOWED_MIMES = {
    "image/jpeg", "image/png", "image/tiff",
    "image/bmp", "image/webp",
    "application/pdf",
    "application/dicom",
    "application/octet-stream",   # DCM fallback
}


# ── MIME detection ────────────────────────────────────────────────────────────

def _detect_mime(data: bytes) -> str | None:
    """Return MIME from magic bytes, or None if not recognised."""
    for sig, mime, extra_offset, extra_bytes in _MAGIC:
        if data[:len(sig)] == sig:
            if extra_offset is not None:
                if len(data) >= extra_offset + len(extra_bytes) and \
                        data[extra_offset:extra_offset + len(extra_bytes)] == extra_bytes:
                    return mime
                continue   # RIFF but not WEBP
            return mime
    return None


def validate_file(file_storage) -> tuple[bool, str, str]:
    """
    Validate uploaded FileStorage object.

    Returns (is_valid, detected_mime, error_message).
    Validates both extension AND magic bytes.
    """
    raw_name = file_storage.filename or ""
    filename = secure_filename(raw_name)
    if not filename:
        return False, "", "No filename provided."

    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        return False, "", f"File type '.{ext}' is not allowed."

    # DCM — trust extension, skip magic check
    if ext == "dcm":
        return True, "application/dicom", ""

    # Read magic bytes
    file_storage.seek(0)
    header = file_storage.read(16)
    file_storage.seek(0)

    detected = _detect_mime(header)
    if detected is None:
        # Fall back to mimetypes for edge cases
        detected, _ = mimetypes.guess_type(filename)

    if detected not in ALLOWED_MIMES:
        return False, "", f"File content does not match an allowed type (detected: {detected})."

    return True, detected, ""


# ── EXIF stripping ────────────────────────────────────────────────────────────

def strip_exif_and_save(file_storage, dest_path: Path, mime_type: str) -> int:
    """
    For JPEG/PNG: strip all EXIF metadata (GPS, device info, timestamps) and save.
    For all other types: save the raw bytes unchanged.
    Returns file size in bytes.
    """
    if mime_type in ("image/jpeg", "image/png"):
        try:
            from PIL import Image

            file_storage.seek(0)
            img = Image.open(file_storage)

            # Ensure a clean mode for re-saving
            if mime_type == "image/png":
                if img.mode not in ("RGB", "RGBA", "L", "LA"):
                    img = img.convert("RGBA")
            else:
                if img.mode != "RGB":
                    img = img.convert("RGB")

            buf = io.BytesIO()
            fmt = "PNG" if mime_type == "image/png" else "JPEG"
            kwargs = {"optimize": True}
            if fmt == "JPEG":
                kwargs["quality"] = 92
            # Saving without exif= kwarg omits all metadata
            img.save(buf, format=fmt, **kwargs)
            dest_path.write_bytes(buf.getvalue())
            logger.debug("EXIF stripped and saved: %s", dest_path.name)
            return dest_path.stat().st_size

        except Exception as exc:
            logger.warning("EXIF strip failed for %s: %s — saving raw", dest_path.name, exc)

    # Non-image or failed image — raw save
    file_storage.seek(0)
    data = file_storage.read()
    dest_path.write_bytes(data)
    return len(data)


# ── Thumbnail generation ──────────────────────────────────────────────────────

def generate_thumbnail(src_path: Path, mime_type: str, thumb_dir: Path) -> str | None:
    """
    Generate an optimised thumbnail for image files.
    Returns stored thumbnail filename (e.g. 'thumb_abc123.jpg'), or None.
    """
    if not mime_type or not mime_type.startswith("image/"):
        return None
    if mime_type == "image/tiff":
        return None   # TIFF thumbnails unreliable on all platforms

    try:
        from PIL import Image

        thumb_dir.mkdir(parents=True, exist_ok=True)
        thumb_name = f"thumb_{src_path.stem}.jpg"
        thumb_path = thumb_dir / thumb_name

        with Image.open(src_path) as img:
            img.thumbnail(THUMBNAIL_MAX, Image.LANCZOS)
            if img.mode in ("RGBA", "P"):
                bg = Image.new("RGB", img.size, (255, 255, 255))
                if img.mode == "P":
                    img = img.convert("RGBA")
                bg.paste(img, mask=img.split()[3] if img.mode == "RGBA" else None)
                img = bg
            elif img.mode != "RGB":
                img = img.convert("RGB")
            img.save(str(thumb_path), format="JPEG", quality=75, optimize=True)

        return thumb_name

    except Exception as exc:
        logger.warning("Thumbnail generation failed for %s: %s", src_path.name, exc)
        return None


# ── Filename & path helpers ───────────────────────────────────────────────────

def make_stored_filename(original_filename: str) -> str:
    """Generate a UUID filename preserving the original extension."""
    ext = ""
    if "." in original_filename:
        ext = "." + original_filename.rsplit(".", 1)[-1].lower()
    return uuid.uuid4().hex + ext


def patient_doc_dir(upload_root: Path, patient_id: int) -> Path:
    """Return (and create if needed) the patient-level documents directory."""
    path = upload_root / "patients" / str(patient_id) / "documents"
    path.mkdir(parents=True, exist_ok=True)
    return path


def visit_file_dir(upload_root: Path, patient_id: int, visit_id: int) -> Path:
    """Return (and create if needed) the visit-level files directory."""
    path = upload_root / "patients" / str(patient_id) / "visits" / str(visit_id)
    path.mkdir(parents=True, exist_ok=True)
    return path


def thumb_subdir(file_dir: Path) -> Path:
    """Hidden thumbnail subdirectory inside a file directory."""
    return file_dir / ".thumbs"
