import sys
import os
from datetime import datetime

# Adjust Python path to load the app package
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from run import app
from app import db
from app.models.doctor import Doctor
from app.models.appointment import Appointment, PendingGoogleDeletion
from app.services.crypto_service import encrypt_token, decrypt_token
from app.services.google_calendar_service import get_oauth_config

def verify():
    print("Initializing Flask app context...")
    with app.app_context():
        # 1. Check models and database table structure
        print("Checking tables...")
        # Inspect columns for Doctor
        doctor_cols = [c.name for c in Doctor.__table__.columns]
        expected_doctor_cols = [
            "google_calendar_enabled", "google_calendar_id", 
            "google_access_token", "google_refresh_token", 
            "google_token_expiry"
        ]
        for col in expected_doctor_cols:
            if col in doctor_cols:
                print(f"  [OK] Doctor model contains: {col}")
            else:
                print(f"  [ERROR] Doctor model missing: {col}")
                
        # Inspect columns for Appointment
        appt_cols = [c.name for c in Appointment.__table__.columns]
        expected_appt_cols = [
            "google_event_id", "google_sync_status", 
            "google_sync_error", "google_sync_retry_count"
        ]
        for col in expected_appt_cols:
            if col in appt_cols:
                print(f"  [OK] Appointment model contains: {col}")
            else:
                print(f"  [ERROR] Appointment model missing: {col}")

        # Check PendingGoogleDeletion table exists
        try:
            deletions_count = PendingGoogleDeletion.query.count()
            print(f"  [OK] PendingGoogleDeletion table verified. Current count: {deletions_count}")
        except Exception as e:
            print(f"  [ERROR] PendingGoogleDeletion table query failed: {e}")
            
        # 2. Test encryption and decryption services
        print("\nTesting token encryption/decryption...")
        test_secret = "google_oauth_refresh_token_123456"
        encrypted = encrypt_token(test_secret)
        decrypted = decrypt_token(encrypted)
        
        if encrypted != test_secret and decrypted == test_secret:
            print("  [OK] Encryption/decryption verified successfully.")
            print(f"       Plain text: {test_secret}")
            print(f"       Encrypted (len {len(encrypted)}): {encrypted[:30]}...")
            print(f"       Decrypted: {decrypted}")
        else:
            print(f"  [ERROR] Encryption/decryption mismatch! Decrypted: {decrypted}")
            
        # 3. Check Google client config availability
        print("\nChecking Google OAuth configuration...")
        oauth_cfg = get_oauth_config()
        if oauth_cfg:
            print("  [OK] Google OAuth Client Configuration successfully loaded from environment/config.")
            print(f"       Client ID: {oauth_cfg['web']['client_id']}")
        else:
            print("  [WARNING] Google OAuth client credentials NOT found in environment. Please add GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET to your .env file.")

if __name__ == "__main__":
    verify()
