"""Point d'entrée de l'exécutable GTV Stock (fenêtre native pywebview + serveur FastAPI local).

Déroulement :
1. instance unique (mutex Windows nommé, R12) ;
2. vérification de la présence du runtime WebView2 ;
3. démarrage d'uvicorn sur un port libre de 127.0.0.1, dans un thread ;
4. attente de /api/health puis ouverture de la fenêtre native ;
5. à la fermeture de la fenêtre : arrêt propre du serveur.
"""
from __future__ import annotations

import ctypes
import logging
import os
import socket
import sys
import threading
import time
import urllib.error
import urllib.request
from logging.handlers import RotatingFileHandler

APP_TITLE = "GTV Stock"
MUTEX_NAME = "Local\\GTVStock_InstanceUnique"
ERROR_ALREADY_EXISTS = 183
WEBVIEW2_URL = "https://developer.microsoft.com/fr-fr/microsoft-edge/webview2/"
WEBVIEW2_CLE = "{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"
DELAI_DEMARRAGE_S = 10.0

MB_OK = 0x0
MB_YESNO = 0x4
MB_ICONERROR = 0x10
MB_ICONWARNING = 0x30
MB_ICONINFORMATION = 0x40
MB_SETFOREGROUND = 0x10000
MB_TOPMOST = 0x40000
IDYES = 6

logger = logging.getLogger("gtvstock")


# ---------------------------------------------------------------- utilitaires Windows
def message_box(texte: str, style: int = MB_OK | MB_ICONINFORMATION) -> int:
    if sys.platform != "win32":
        print(texte, file=sys.stderr)
        return 0
    return int(ctypes.windll.user32.MessageBoxW(None, texte, APP_TITLE, style | MB_SETFOREGROUND | MB_TOPMOST))


def acquerir_instance_unique() -> object | None:
    """Crée le mutex nommé ; renvoie son handle, ou None si l'application est déjà ouverte."""
    if sys.platform != "win32":
        return object()
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateMutexW.restype = ctypes.c_void_p
    handle = kernel32.CreateMutexW(None, False, MUTEX_NAME)
    if ctypes.get_last_error() == ERROR_ALREADY_EXISTS:
        if handle:
            kernel32.CloseHandle(ctypes.c_void_p(handle))
        return None
    return handle


def ramener_fenetre_existante() -> None:
    if sys.platform != "win32":
        return
    user32 = ctypes.windll.user32
    hwnd = user32.FindWindowW(None, APP_TITLE)
    if hwnd:
        user32.ShowWindow(hwnd, 9)  # SW_RESTORE
        user32.SetForegroundWindow(hwnd)


def webview2_installe() -> bool:
    """Le runtime Evergreen WebView2 déclare sa version dans le registre (machine ou utilisateur)."""
    if sys.platform != "win32":
        return True
    version = version_webview2()
    return bool(version) and version != "0.0.0.0"


def ecran_trop_petit(largeur: int, hauteur: int) -> bool:
    """Vrai si la zone de travail ne peut pas contenir la fenêtre par défaut (on l'ouvre alors maximisée)."""
    if sys.platform != "win32":
        return False

    class RECT(ctypes.Structure):
        _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long), ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

    zone = RECT()
    if not ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(zone), 0):  # SPI_GETWORKAREA
        return False
    return (zone.right - zone.left) < largeur or (zone.bottom - zone.top) < hauteur


def version_webview2() -> str | None:
    if sys.platform != "win32":
        return None
    import winreg

    for racine, chemin in (
        (winreg.HKEY_LOCAL_MACHINE, rf"SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\{WEBVIEW2_CLE}"),
        (winreg.HKEY_LOCAL_MACHINE, rf"SOFTWARE\Microsoft\EdgeUpdate\Clients\{WEBVIEW2_CLE}"),
        (winreg.HKEY_CURRENT_USER, rf"SOFTWARE\Microsoft\EdgeUpdate\Clients\{WEBVIEW2_CLE}"),
    ):
        try:
            with winreg.OpenKey(racine, chemin) as cle:
                version = str(winreg.QueryValueEx(cle, "pv")[0])
                if version and version != "0.0.0.0":
                    return version
        except OSError:
            continue
    return None


def faire_clignoter_fenetre() -> None:
    """Fait clignoter le bouton de la barre des tâches tant que la fenêtre n'est pas au premier plan."""
    if sys.platform != "win32":
        return

    class FLASHWINFO(ctypes.Structure):
        _fields_ = [
            ("cbSize", ctypes.c_uint),
            ("hwnd", ctypes.c_void_p),
            ("dwFlags", ctypes.c_uint),
            ("uCount", ctypes.c_uint),
            ("dwTimeout", ctypes.c_uint),
        ]

    user32 = ctypes.windll.user32
    hwnd = user32.FindWindowW(None, APP_TITLE)
    if not hwnd or user32.GetForegroundWindow() == hwnd:
        return
    FLASHW_ALL, FLASHW_TIMERNOFG = 0x3, 0xC
    info = FLASHWINFO(ctypes.sizeof(FLASHWINFO), hwnd, FLASHW_ALL | FLASHW_TIMERNOFG, 0, 0)
    user32.FlashWindowEx(ctypes.byref(info))


class PontBureau:
    """Fonctions exposées à l'interface (window.pywebview.api.*). Aucune donnée sensible n'y transite."""

    def ouvrir_dossier_donnees(self) -> bool:
        from app.config import get_data_dir

        os.startfile(str(get_data_dir()))  # type: ignore[attr-defined]
        return True

    def signaler_retards(self, nombre: int) -> bool:
        try:
            if int(nombre) > 0:
                faire_clignoter_fenetre()
        except (TypeError, ValueError):
            return False
        return True

    def informations(self) -> dict[str, str | None]:
        return {"webview2": version_webview2()}


# ---------------------------------------------------------------- journalisation
def configurer_logs() -> None:
    from app.config import get_data_dir

    dossier = get_data_dir()
    # --noconsole : stdout/stderr valent None ; on les redirige pour éviter les plantages d'écriture.
    if sys.stdout is None or sys.stderr is None:
        flux = open(os.devnull, "w", encoding="utf-8")  # noqa: SIM115
        sys.stdout = sys.stdout or flux
        sys.stderr = sys.stderr or flux

    gestionnaire = RotatingFileHandler(dossier / "gtvstock.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    gestionnaire.setFormatter(logging.Formatter("%(asctime)s %(levelname)s [%(name)s] %(message)s"))
    racine = logging.getLogger()
    racine.setLevel(logging.INFO)
    racine.addHandler(gestionnaire)
    for nom in ("uvicorn", "uvicorn.error", "pywebview"):
        logging.getLogger(nom).setLevel(logging.INFO)
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logger.info("Démarrage de %s — données : %s", APP_TITLE, dossier)


# ---------------------------------------------------------------- serveur local
def port_libre() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def attendre_serveur(url: str, delai: float = DELAI_DEMARRAGE_S) -> bool:
    limite = time.monotonic() + delai
    while time.monotonic() < limite:
        try:
            with urllib.request.urlopen(f"{url}/api/health", timeout=1) as rep:
                if rep.status == 200:
                    return True
        except (urllib.error.URLError, ConnectionError, TimeoutError, OSError):
            pass
        time.sleep(0.15)
    return False


def main() -> int:
    mutex = acquerir_instance_unique()
    if mutex is None:
        ramener_fenetre_existante()
        message_box("GTV Stock est déjà ouverte.", MB_OK | MB_ICONINFORMATION)
        return 0

    configurer_logs()

    if not webview2_installe():
        logger.error("Runtime WebView2 introuvable.")
        reponse = message_box(
            "Le composant Microsoft Edge WebView2 est nécessaire pour afficher GTV Stock, "
            "mais il n'est pas installé sur ce poste.\n\n"
            f"Téléchargez le « Evergreen Runtime » gratuit sur :\n{WEBVIEW2_URL}\n\n"
            "Ouvrir la page de téléchargement maintenant ?",
            MB_YESNO | MB_ICONWARNING,
        )
        if reponse == IDYES:
            os.startfile(WEBVIEW2_URL)  # type: ignore[attr-defined]
        return 1

    import uvicorn
    import webview

    from app.config import get_data_dir
    from app.main import app

    port = port_libre()
    url = f"http://127.0.0.1:{port}"
    config = uvicorn.Config(
        app,
        host="127.0.0.1",
        port=port,
        log_config=None,
        access_log=False,
        lifespan="on",
    )
    serveur = uvicorn.Server(config)
    thread = threading.Thread(target=serveur.run, name="uvicorn", daemon=True)
    thread.start()

    if not attendre_serveur(url):
        logger.error("Le serveur local n'a pas répondu dans les %s s.", DELAI_DEMARRAGE_S)
        serveur.should_exit = True
        message_box(
            "Le serveur interne de GTV Stock n'a pas pu démarrer.\n"
            f"Consultez le journal : {get_data_dir() / 'gtvstock.log'}",
            MB_OK | MB_ICONERROR,
        )
        return 1

    logger.info("Serveur prêt sur %s", url)
    largeur, hauteur = 1400, 900
    # Téléchargements (exports Excel, sauvegardes) : boîte « Enregistrer sous » native.
    webview.settings["ALLOW_DOWNLOADS"] = True
    webview.create_window(
        APP_TITLE,
        url,
        js_api=PontBureau(),
        width=largeur,
        height=hauteur,
        min_size=(1024, 640),
        maximized=ecran_trop_petit(largeur, hauteur),
    )
    try:
        webview.start(
            gui="edgechromium",
            # Dossier WebView2 persistant dans %APPDATA%\GTVStock\webview (jamais à côté de l'exe).
            # Le jeton de session est en sessionStorage côté interface : reconnexion à chaque lancement.
            private_mode=False,
            storage_path=str(get_data_dir() / "webview"),
            localization={"windows.fileFilter.allFiles": "Tous les fichiers"},
        )
    except Exception:
        logger.exception("Erreur de la fenêtre native")
        message_box(
            "Impossible d'ouvrir la fenêtre GTV Stock (WebView2).\n"
            f"Consultez le journal : {get_data_dir() / 'gtvstock.log'}",
            MB_OK | MB_ICONERROR,
        )
    finally:
        logger.info("Fermeture : arrêt du serveur local.")
        serveur.should_exit = True
        thread.join(timeout=5)
        from app.database import reset_engine

        reset_engine()
        logger.info("Application fermée.")
        logging.shutdown()
    return 0


if __name__ == "__main__":
    code = main()
    # Sortie immédiate : la base est fermée et les journaux vidés ; on évite la finalisation
    # lente du runtime .NET (pythonnet) qui retarde la fin du processus de plusieurs secondes.
    os._exit(code)
