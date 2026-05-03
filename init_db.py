#!/usr/bin/env python
"""
init_db.py — One-shot database initialisation for Maruthi Dental Clinic.

Run this once on a fresh install:
    python init_db.py

It will:
  1. Create all database tables
  2. Seed the default doctor (Dr. Susan Alex Thomas)
  3. Create the admin user account
"""

import os
import sys
import getpass
from dotenv import load_dotenv

load_dotenv()

# Ensure we can import the app
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app, db
from app.models.user import User
from app.models.doctor import Doctor


def main():
    print("\n🦷  Maruthi Dental Clinic — Database Initialisation\n")
    print("=" * 50)

    app = create_app()

    with app.app_context():
        # 1. Create tables / Run migrations
        print("→ Running database migrations...", end=" ", flush=True)
        from flask_migrate import upgrade
        upgrade()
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
            print(f"→ Default doctor seeded: {dr.name}")
        else:
            print("→ Default doctor already exists. Skipping.")

        # 3. Create admin user
        existing_admin = User.query.filter_by(username="admin").first()
        if existing_admin:
            print("→ Admin user already exists. Skipping.")
        else:
            # Try env var first (for automated setups / Docker)
            password = os.environ.get("ADMIN_PASSWORD", "")
            if not password:
                print("\n→ Create admin account")
                password = getpass.getpass("  Admin password: ").strip()
                confirm = getpass.getpass("  Confirm password: ").strip()
                if password != confirm:
                    print("\n✗ Passwords do not match. Aborting.")
                    sys.exit(1)
                if len(password) < 6:
                    print("\n✗ Password must be at least 6 characters. Aborting.")
                    sys.exit(1)

            admin = User(username="admin", email="nimmy.pradeep@gmail.com", role="admin")
            admin.set_password(password)
            db.session.add(admin)
            db.session.commit()
            print("→ Admin user created (username: admin)")

        # 4. Ensure directories exist
        from pathlib import Path
        Path(app.config["UPLOAD_DIR"]).mkdir(parents=True, exist_ok=True)
        Path(app.config["BACKUP_DIR"]).mkdir(parents=True, exist_ok=True)
        print("→ Storage directories ready.")

        print("\n✅  Initialisation complete!\n")
        print("  Run the app with:  python run.py")
        print("  Login at:          http://127.0.0.1:5000\n")


if __name__ == "__main__":
    main()
