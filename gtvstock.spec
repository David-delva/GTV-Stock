# -*- mode: python ; coding: utf-8 -*-
# Spécification PyInstaller : un seul fichier dist/GTVStock.exe, sans console (livrable du cahier des charges).
# Usage : pyinstaller gtvstock.spec --noconfirm   (après « npm run build » dans frontend/)
import os

exec(open(os.path.join(SPECPATH, "packaging", "commun_spec.py"), encoding="utf-8").read())

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="GTVStock",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    icon=ICONE,
    version=VERSION_WINDOWS,
)
