# -*- mode: python ; coding: utf-8 -*-
# Analyse PyInstaller partagée par gtvstock.spec (un seul fichier) et gtvstock-onedir.spec (installateur).
# Exécuté par exec() depuis un fichier .spec : Analysis, SPECPATH… sont fournis par PyInstaller.
import os

from PyInstaller.utils.hooks import collect_all, collect_data_files, collect_submodules

RACINE = os.path.abspath(SPECPATH)
BACKEND = os.path.join(RACINE, "backend")
DIST_FRONT = os.path.join(RACINE, "frontend", "dist")
ICONE = os.path.join(RACINE, "assets", "icon.ico")
VERSION_WINDOWS = os.path.join(RACINE, "assets", "version_info.txt")

if not os.path.isfile(os.path.join(DIST_FRONT, "index.html")):
    raise SystemExit("frontend/dist absent : lancez d'abord « npm run build » dans frontend/.")

datas = [
    (DIST_FRONT, os.path.join("frontend", "dist")),
    (os.path.join(RACINE, "assets"), "assets"),
]
binaries = []
hiddenimports = [
    "bcrypt",
    "jwt",
    "sqlalchemy.dialects.sqlite",
    "app.main",
    "app.routers.dev",
    "openpyxl",
    "et_xmlfile",
]
# uvicorn charge ses boucles / protocoles par nom : on embarque tous ses sous-modules (hors workers gunicorn)
hiddenimports += collect_submodules("uvicorn", filter=lambda nom: not nom.startswith("uvicorn.workers"))
hiddenimports += collect_submodules("app")

# pywebview (backend WinForms + EdgeChromium, DLL WebView2) et pythonnet
for paquet in ("webview", "clr_loader", "pythonnet"):
    d, b, h = collect_all(paquet)
    datas += d
    binaries += b
    hiddenimports += h

# Base des fuseaux horaires (Africa/Libreville) : Windows n'en fournit pas
datas += collect_data_files("tzdata")
hiddenimports += collect_submodules("tzdata")

a = Analysis(
    [os.path.join(BACKEND, "desktop.py")],
    pathex=[BACKEND],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "pytest", "_pytest", "PIL", "IPython", "matplotlib", "numpy", "pandas"],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)
