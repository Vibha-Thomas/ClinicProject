@echo off
REM ═══════════════════════════════════════════════════════════════════
REM  build_exe.bat — Build MaruthiDentalClinic.exe
REM  Run this from the project root directory.
REM  Requires: Python 3.11+, venv already created
REM ═══════════════════════════════════════════════════════════════════

echo.
echo  🦷  Building Maruthi Dental Clinic Desktop Application...
echo  ═══════════════════════════════════════════════════════════
echo.

REM Activate virtual environment
if not exist venv\Scripts\activate.bat (
    echo  ERROR: Virtual environment not found.
    echo  Please run:  python -m venv venv
    echo  Then:        venv\Scripts\activate
    echo  Then:        pip install -r requirements.txt
    pause
    exit /b 1
)

call venv\Scripts\activate.bat

REM Install/upgrade required packages
echo  → Installing dependencies...
pip install -r requirements.txt --quiet
pip install pyinstaller==6.6.0 pystray==0.19.5 --quiet

echo  → Running PyInstaller...
echo.

REM Build the executable
pyinstaller ^
    --noconfirm ^
    --onedir ^
    --windowed ^
    --noupx ^
    --name "MaruthiDentalClinic" ^
    --icon "clinic.ico" ^
    --add-data "app;app" ^
    --add-data "migrations;migrations" ^
    --add-data "config.py;." ^
    --add-data "init_db.py;." ^
    --add-data ".env.example;." ^
    --hidden-import "flask" ^
    --hidden-import "flask_sqlalchemy" ^
    --hidden-import "flask_login" ^
    --hidden-import "flask_wtf" ^
    --hidden-import "flask_migrate" ^
    --hidden-import "flask.templating" ^
    --hidden-import "jinja2" ^
    --hidden-import "jinja2.ext" ^
    --hidden-import "sqlalchemy" ^
    --hidden-import "sqlalchemy.dialects.sqlite" ^
    --hidden-import "sqlalchemy.orm" ^
    --hidden-import "sqlalchemy.event" ^
    --hidden-import "alembic" ^
    --hidden-import "alembic.config" ^
    --hidden-import "alembic.runtime.migration" ^
    --hidden-import "alembic.operations" ^
    --hidden-import "werkzeug" ^
    --hidden-import "werkzeug.security" ^
    --hidden-import "wtforms" ^
    --hidden-import "wtforms.validators" ^
    --hidden-import "wtforms.fields" ^
    --hidden-import "email_validator" ^
    --hidden-import "apscheduler" ^
    --hidden-import "apscheduler.schedulers.background" ^
    --hidden-import "apscheduler.triggers.cron" ^
    --hidden-import "reportlab" ^
    --hidden-import "PIL" ^
    --hidden-import "PIL.Image" ^
    --hidden-import "pystray" ^
    --hidden-import "cryptography" ^
    --hidden-import "cryptography.fernet" ^
    --hidden-import "cryptography.hazmat.primitives.kdf.pbkdf2" ^
    --hidden-import "pkg_resources" ^
    --hidden-import "dotenv" ^
    --collect-submodules "flask" ^
    --collect-submodules "flask_sqlalchemy" ^
    --collect-submodules "flask_migrate" ^
    --collect-submodules "sqlalchemy" ^
    --collect-submodules "alembic" ^
    --collect-submodules "jinja2" ^
    --collect-data "alembic" ^
    main.py

if errorlevel 1 (
    echo.
    echo  ✗ Build FAILED. Check the output above for errors.
    pause
    exit /b 1
)

echo.
echo  ═══════════════════════════════════════════════════════════
echo  ✅  Build COMPLETE!
echo.
echo  The application is in:  dist\MaruthiDentalClinic\
echo  The executable is:      dist\MaruthiDentalClinic\MaruthiDentalClinic.exe
echo.
echo  To install on the clinic PC:
echo    1. Copy the entire  dist\MaruthiDentalClinic\  folder to the PC
echo    2. Create a desktop shortcut to MaruthiDentalClinic.exe
echo    3. Double-click the shortcut to launch
echo  ═══════════════════════════════════════════════════════════
echo.
pause
