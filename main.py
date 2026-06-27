"""
main.py — Desktop launcher for Maruthi Dental Clinic.

This is the entry point when running as MaruthiDentalClinic.exe.

What it does:
  1. Resolves the correct base directory (works both frozen and from source).
  2. Sets environment variables so Flask uses local SQLite + local directories.
  3. Auto-initialises the database on first run (creates admin user, seeds doctor).
  4. Starts the Flask server in a background daemon thread.
  5. Waits until the server is ready (polls up to 20 s).
  6. Opens http://127.0.0.1:5000 in the default browser.
  7. Shows a system tray icon so the dentist can see the app is running and quit it cleanly.
"""

import os
import sys
import time
import threading
import webbrowser
import logging
import urllib.request
from pathlib import Path


# ─── Resolve base directory ───────────────────────────────────────────────────
# When frozen by PyInstaller (--onedir), sys.executable points to the .exe
# and sys._MEIPASS points to the extracted bundle directory.
if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).resolve().parent
    BUNDLE_DIR = Path(sys._MEIPASS)
else:
    BASE_DIR = Path(__file__).resolve().parent
    BUNDLE_DIR = BASE_DIR

# ─── Environment variables for Flask ─────────────────────────────────────────
os.environ["APP_BASE_DIR"] = str(BASE_DIR)
os.environ["DATABASE_URL"] = f"sqlite:///{BASE_DIR / 'clinic.db'}"
os.environ.setdefault("FLASK_ENV", "desktop")
os.environ.setdefault("SECRET_KEY", "maruthi-dental-local-secret-key-2024")

# Load environment variables from BASE_DIR / ".env"
try:
    from dotenv import load_dotenv
    load_dotenv(dotenv_path=BASE_DIR / ".env")
except ImportError:
    pass

# Ensure the app package is importable when frozen
if str(BUNDLE_DIR) not in sys.path:
    sys.path.insert(0, str(BUNDLE_DIR))

PORT = 5000
URL = f"http://127.0.0.1:{PORT}"

# ─── Logging ─────────────────────────────────────────────────────────────────
log_dir = BASE_DIR / "logs"
log_dir.mkdir(parents=True, exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(str(log_dir / "launcher.log"), encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger("launcher")


# ─── First-run database initialisation ───────────────────────────────────────
def _init_db_if_needed():
    db_path = BASE_DIR / "clinic.db"
    if db_path.exists():
        logger.info("Database found at %s", db_path)
        return

    logger.info("First run detected — initialising database...")
    try:
        # Import and run init_db in-process to avoid spawning subprocesses when frozen
        import importlib
        
        # Patch sys.argv temporarily for argparse inside init_db.py
        orig_argv = sys.argv
        sys.argv = [sys.argv[0], "--auto", "--config", "desktop"]
        
        import init_db
        importlib.reload(init_db)
        init_db.main()
        
        # Restore sys.argv
        sys.argv = orig_argv
        
        # Verify creation
        if db_path.exists():
            logger.info("Database initialised successfully.")
        else:
            logger.error("Database initialization finished, but database file was not created.")
            sys.exit(1)
    except Exception as exc:
        logger.error("Failed to initialise database: %s", exc)
        sys.exit(1)


# ─── Flask server thread ──────────────────────────────────────────────────────
def _run_flask():
    try:
        from app import create_app
        app = create_app("desktop")
        # Disable the Werkzeug reloader — we're in production-like mode
        app.run(
            host="127.0.0.1",
            port=PORT,
            debug=False,
            use_reloader=False,
            threaded=True,
        )
    except Exception as exc:
        logger.critical("Flask server crashed: %s", exc, exc_info=True)


# ─── Wait for server to become ready ─────────────────────────────────────────
def _wait_for_server(timeout=20):
    logger.info("Waiting for server at %s ...", URL)
    start = time.time()
    while time.time() - start < timeout:
        try:
            urllib.request.urlopen(URL, timeout=1)
            logger.info("Server is ready.")
            return True
        except Exception:
            time.sleep(0.5)
    logger.error("Server did not start within %d seconds.", timeout)
    return False


# ─── System tray icon ─────────────────────────────────────────────────────────
def _create_tray_icon(stop_event):
    try:
        import pystray
        from PIL import Image, ImageDraw

        # Draw a simple tooth icon (teal circle with a white tooth shape)
        size = 64
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        # Background circle (teal)
        draw.ellipse([2, 2, size - 2, size - 2], fill=(0, 150, 136))

        # Simple tooth shape (white rectangle with bumps on top)
        draw.rectangle([18, 26, 46, 54], fill="white")
        draw.ellipse([14, 18, 28, 34], fill="white")
        draw.ellipse([24, 18, 40, 34], fill="white")
        draw.ellipse([36, 18, 50, 34], fill="white")

        def on_quit(icon, item):
            logger.info("Quit requested from tray.")
            icon.stop()
            stop_event.set()
            # Give Flask a moment, then force exit
            time.sleep(1)
            os._exit(0)

        def on_open(icon, item):
            webbrowser.open(URL)

        menu = pystray.Menu(
            pystray.MenuItem("Open Maruthi Dental Clinic", on_open, default=True),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Quit", on_quit),
        )

        icon = pystray.Icon(
            "MaruthiDentalClinic",
            img,
            "Maruthi Dental Clinic",
            menu=menu,
        )
        logger.info("System tray icon started.")
        icon.run()

    except ImportError:
        logger.warning("pystray not available — no tray icon. Press Ctrl+C to quit.")
        # Just keep the main thread alive
        stop_event.wait()


# ─── Main ──────────────────────────────────────────────────────────────────────
def main():
    db_path = BASE_DIR / "clinic.db"
    
    # Print to console/standard output
    print(f"BASE_DIR: {BASE_DIR}")
    print(f"DB PATH: {db_path}")
    print(f"DB EXISTS: {db_path.exists()}")

    logger.info("=" * 60)
    logger.info("Maruthi Dental Clinic — Desktop Application")
    logger.info("BASE_DIR: %s", BASE_DIR)
    logger.info("DB PATH: %s", db_path)
    logger.info("DB EXISTS: %s", db_path.exists())
    logger.info("=" * 60)

    # Step 1: Init DB on first run
    _init_db_if_needed()

    # Step 2: Start Flask in background thread
    flask_thread = threading.Thread(target=_run_flask, daemon=True, name="FlaskServer")
    flask_thread.start()

    # Step 3: Wait for server to be ready
    ready = _wait_for_server(timeout=20)
    if ready:
        webbrowser.open(URL)
        logger.info("Browser opened at %s", URL)
    else:
        logger.error("Could not connect to local server. Please check logs/launcher.log")

    # Step 4: Show tray icon (blocks until quit)
    stop_event = threading.Event()
    _create_tray_icon(stop_event)


if __name__ == "__main__":
    main()
