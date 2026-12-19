"""Configuration de l'application : chemins de données (R11), clé secrète JWT, ressources embarquées."""
from __future__ import annotations

import os
import secrets
import sys
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

APP_NAME = "GTV Stock"
APP_DIR_NAME = "GTVStock"
DB_FILENAME = "gtv_stock.db"
SECRET_FILENAME = ".secret"

# Racine du projet en développement (…/gtv_stock)
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    """Paramètres surchargeables par variables d'environnement préfixées GTVSTOCK_."""

    model_config = SettingsConfigDict(env_prefix="GTVSTOCK_", extra="ignore")

    data_dir: Path | None = None
    jwt_expire_minutes: int = 8 * 60
    jwt_algorithm: str = "HS256"
    bcrypt_rounds: int = 12
    timezone: str = "Africa/Libreville"
    dev: bool = False
    # Sauvegarde automatique quotidienne (désactivée dans les tests)
    auto_sauvegarde: bool = True
    nb_sauvegardes_conservees: int = 30


@lru_cache
def get_settings() -> Settings:
    return Settings()


def is_frozen() -> bool:
    """Vrai si l'application tourne depuis l'exécutable PyInstaller."""
    return bool(getattr(sys, "frozen", False))


def resource_dir() -> Path:
    """Dossier des ressources embarquées (lecture seule) : sys._MEIPASS dans l'exe, racine du projet sinon."""
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        return Path(meipass)
    return PROJECT_ROOT


def resource_path(*parts: str) -> Path:
    return resource_dir().joinpath(*parts)


def frontend_dist_dir() -> Path:
    return resource_path("frontend", "dist")


def get_data_dir() -> Path:
    """Dossier de données persistant (R11), créé si absent.

    Priorité : GTVSTOCK_DATA_DIR > %APPDATA%/GTVStock (exe) > ./data (développement).
    Jamais à côté de l'exe ni dans sys._MEIPASS.
    """
    settings = get_settings()
    if settings.data_dir is not None:
        dossier = Path(settings.data_dir)
    elif is_frozen():
        appdata = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
        dossier = Path(appdata) / APP_DIR_NAME
    else:
        dossier = PROJECT_ROOT / "data"
    dossier.mkdir(parents=True, exist_ok=True)
    return dossier


def get_db_path() -> Path:
    return get_data_dir() / DB_FILENAME


def get_log_path() -> Path:
    return get_data_dir() / "gtvstock.log"


@lru_cache
def _secret_key_for(dossier: str) -> str:
    fichier = Path(dossier) / SECRET_FILENAME
    if fichier.exists():
        cle = fichier.read_text(encoding="utf-8").strip()
        if cle:
            return cle
    cle = secrets.token_urlsafe(64)
    fichier.write_text(cle, encoding="utf-8")
    return cle


def get_secret_key() -> str:
    """Clé JWT aléatoire générée au premier lancement puis persistée dans .secret."""
    return _secret_key_for(str(get_data_dir()))


def reset_secret_key() -> None:
    """Nouvelle clé de signature : tous les jetons en circulation deviennent invalides (restauration)."""
    fichier = get_data_dir() / SECRET_FILENAME
    if fichier.exists():
        fichier.unlink()
    _secret_key_for.cache_clear()
    get_secret_key()


def reset_config_caches() -> None:
    """Utilisé par les tests pour relire l'environnement."""
    get_settings.cache_clear()
    _secret_key_for.cache_clear()
