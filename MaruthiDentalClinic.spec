# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_data_files
from PyInstaller.utils.hooks import collect_submodules

datas = [('app', 'app'), ('migrations', 'migrations'), ('config.py', '.'), ('init_db.py', '.'), ('.env.example', '.')]
hiddenimports = ['flask', 'flask_sqlalchemy', 'flask_login', 'flask_wtf', 'flask_migrate', 'flask.templating', 'jinja2', 'jinja2.ext', 'sqlalchemy', 'sqlalchemy.dialects.sqlite', 'sqlalchemy.orm', 'sqlalchemy.event', 'alembic', 'alembic.config', 'alembic.runtime.migration', 'alembic.operations', 'werkzeug', 'werkzeug.security', 'wtforms', 'wtforms.validators', 'wtforms.fields', 'email_validator', 'apscheduler', 'apscheduler.schedulers.background', 'apscheduler.triggers.cron', 'reportlab', 'PIL', 'PIL.Image', 'pystray', 'cryptography', 'cryptography.fernet', 'cryptography.hazmat.primitives.kdf.pbkdf2', 'pkg_resources', 'dotenv']
datas += collect_data_files('alembic')
hiddenimports += collect_submodules('flask')
hiddenimports += collect_submodules('flask_sqlalchemy')
hiddenimports += collect_submodules('flask_migrate')
hiddenimports += collect_submodules('sqlalchemy')
hiddenimports += collect_submodules('alembic')
hiddenimports += collect_submodules('jinja2')


a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='MaruthiDentalClinic',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['clinic.ico'],
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='MaruthiDentalClinic',
)
