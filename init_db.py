#!/usr/bin/env python
"""
init_db.py — One-shot database initialisation for Maruthi Dental Clinic.

Run once on a fresh install:
    python init_db.py

Flags:
    --auto          Non-interactive mode (uses ADMIN_PASSWORD env var or
                    defaults to 'admin123').  Used by the desktop launcher
                    on first run.

It will:
  1. Create all database tables
  2. Seed Dr. Susan Alex Thomas as the default doctor
  3. Create the admin user account
"""

import os
import sys
import getpass
import argparse
from pathlib import Path
from dotenv import load_dotenv

if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).resolve().parent
else:
    BASE_DIR = Path(__file__).resolve().parent

load_dotenv(dotenv_path=BASE_DIR / ".env")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app, db
from app.models.user import User
from app.models.doctor import Doctor


def main():
    parser = argparse.ArgumentParser(description="Initialise Maruthi Dental Clinic database")
    parser.add_argument(
        "--auto",
        action="store_true",
        help="Non-interactive: use ADMIN_PASSWORD env var (default: admin123)",
    )
    parser.add_argument(
        "--config",
        default=os.environ.get("FLASK_ENV", "default"),
        help="Config profile: development | desktop (default: development)",
    )
    args = parser.parse_args()

    print("\n[Maruthi Dental Clinic - Database Initialisation]\n")
    print("=" * 50)

    app = create_app(args.config)

    with app.app_context():
        # 1. Create tables
        print("* Creating database tables...", end=" ", flush=True)
        db.create_all()
        print("done.")

        # 2. Seed default doctor
        if not Doctor.query.filter_by(is_default=True).first():
            dr = Doctor(
                name=app.config.get("CLINIC_DOCTOR", "Dr. Susan Alex Thomas"),
                specialization="General Dentist",
                phone=app.config.get("CLINIC_PHONE", "+91 9738539933"),
                is_default=True,
                is_active=True,
            )
            db.session.add(dr)
            db.session.commit()
            print(f"* Default doctor seeded: {dr.name}")
        else:
            print("* Default doctor already exists. Skipping.")

        # 3. Create admin user
        existing_admin = User.query.filter_by(username="admin").first()
        if existing_admin:
            print("* Admin user already exists. Skipping.")
        else:
            if args.auto:
                password = os.environ.get("ADMIN_PASSWORD", "admin123")
                print(f"* Auto mode: admin password set to '{password}'")
            else:
                print("\n* Create admin account")
                password = getpass.getpass("  Admin password: ").strip()
                confirm = getpass.getpass("  Confirm password: ").strip()
                if password != confirm:
                    print("\n[ERROR] Passwords do not match. Aborting.")
                    sys.exit(1)
                if len(password) < 6:
                    print("\n[ERROR] Password must be at least 6 characters. Aborting.")
                    sys.exit(1)

            admin_email = os.environ.get("CLINIC_EMAIL") or os.environ.get("DENTIST_EMAIL") or "admin@maruthidental.local"
            admin = User(
                username="admin",
                email=admin_email,
                role="admin",
                must_change_password=args.auto,  # force change on first login if auto-created
            )
            admin.set_password(password)
            db.session.add(admin)
            db.session.commit()
            print("* Admin user created (username: admin)")

        # 4. Ensure directories exist
        Path(app.config["UPLOAD_DIR"]).mkdir(parents=True, exist_ok=True)
        Path(app.config["BACKUP_DIR"]).mkdir(parents=True, exist_ok=True)
        Path(app.config["LOG_DIR"]).mkdir(parents=True, exist_ok=True)
        print("* Storage directories ready.")

        print("\n[Initialisation complete!]\n")
        if not args.auto:
            print("  Run the app with:  python run.py")
            print("  Login at:          http://127.0.0.1:5000\n")


if __name__ == "__main__":
    main()
