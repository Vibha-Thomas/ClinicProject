# Maruthi Dental Clinic — Installation Guide

**For: Dr. Susan Alex Thomas · Maruthi Dental Clinic, Bangalore**

This guide explains how to use the clinic software. No technical knowledge required.

---

## 🚀 How to Start the Application

1. Find the **MaruthiDentalClinic** folder on your computer (usually on the Desktop or D: drive).
2. Open the folder.
3. **Double-click `MaruthiDentalClinic.exe`**

That's it. The browser will open automatically within a few seconds.

> **If Windows shows a warning**: Click **"More info"** → **"Run anyway"**. This is normal for clinic software that hasn't been purchased from the Microsoft Store.

---

## 🔐 Logging In (First Time)

- Username: `admin`
- Password: `admin123`

**You will be asked to change this password immediately.** Please choose a password that you will remember. Write it down and keep it safe.

---

## 💾 Where Is My Data?

All your clinic data is stored **locally on this computer**. Nothing is sent to the internet.

| What | Where |
|------|-------|
| Patient database | `MaruthiDentalClinic\clinic.db` |
| X-rays and uploads | `MaruthiDentalClinic\uploads\` |
| Backups | `MaruthiDentalClinic\backups\` |
| Error logs | `MaruthiDentalClinic\logs\` |

---

## 🔄 How to Back Up Your Data

1. Log in to the software.
2. Click **"Backup"** in the left sidebar.
3. Click **"Backup Now"**.
4. A backup file will be created in the `backups/` folder.

**Recommended:** Copy the `backups/` folder to a USB drive or external hard disk every week.

**Automatic backups** also run every night at 2:00 AM automatically.

---

## 📁 How to Upload X-rays and Files

1. Open a patient's record.
2. Click the **"Files"** tab or the **"Upload File"** button.
3. Choose the file category (X-ray, Prescription, Lab Report, etc.)
4. Select the file from your computer.
5. Click Upload.

Supported file types: JPG, PNG, PDF, TIFF, BMP, WebP.

---

## 🔒 Quitting the Application

1. Close the browser tab.
2. Find the **tooth icon** in the Windows taskbar (bottom right, near the clock).
3. Right-click it → **Quit**.

Or simply close the browser — the app will keep running in the background until you quit from the tray icon.

---

## 🛑 If Something Goes Wrong

| Problem | Solution |
|---------|----------|
| Browser didn't open | Wait 30 seconds, then open Chrome and go to `http://127.0.0.1:5000` |
| "Page not found" | Restart the application by double-clicking `MaruthiDentalClinic.exe` |
| Can't log in | Make sure Caps Lock is off. Username is `admin` (all lowercase) |
| Something crashed | Check the `logs\clinic.log` file and contact your IT support |

---

## 🔧 How to Update the App

When you receive an updated version:

1. **Back up first** (Backup → Backup Now)
2. Close the current application (tray icon → Quit)
3. Replace the `MaruthiDentalClinic` folder with the new one
4. **Do NOT delete `clinic.db`, `uploads/`, or `backups/`** — these contain your data
5. Start the new version by double-clicking `MaruthiDentalClinic.exe`

---

## 📧 Email Notifications

The app can send you email reminders for today's appointments.

To set up:
1. Open the `.env` file in the `MaruthiDentalClinic` folder (right-click → Open with Notepad)
2. Fill in your Gmail address and App Password
3. Restart the application

Gmail App Password guide: https://support.google.com/accounts/answer/185833

---

## 📞 Support

Contact your IT support if the application does not start or if data seems incorrect.

**Never delete `clinic.db`** — it contains all patient records.

---

*Maruthi Dental Clinic · 98, 10th Main, 1st Cross, Maruthi Nagar, Bangalore 560075*
*Dr. Susan Alex Thomas · +91 9738539933*
