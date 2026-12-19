"""Génère assets/icon.ico (icône de l'exe) et frontend/public/favicon.ico à partir du logo GTV.

Le logo officiel (frontend/public/images/Logo_GabonTV.png) est posé sur un carré blanc aux
angles arrondis, pour rester lisible sur une barre des tâches sombre. Sans le logo, une icône
de secours « GTV » est dessinée.

Usage : python assets/generate_icon.py [--force]
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RACINE = Path(__file__).resolve().parent.parent
ICON_PATH = RACINE / "assets" / "icon.ico"
FAVICON_PATH = RACINE / "frontend" / "public" / "favicon.ico"
LOGO_PATH = RACINE / "frontend" / "public" / "images" / "Logo_GabonTV.png"
TAILLES = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]

BLEU_GTV = (61, 85, 165, 255)
BLANC = (255, 255, 255, 255)


def _police(taille: int) -> ImageFont.ImageFont:
    """Cherche une police TrueType grasse courante, sinon police par défaut."""
    for nom in ("arialbd.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf", "segoeuib.ttf"):
        try:
            return ImageFont.truetype(nom, taille)
        except OSError:
            continue
    return ImageFont.load_default(size=taille)


def _fond(taille: int, couleur: tuple[int, int, int, int]) -> Image.Image:
    img = Image.new("RGBA", (taille, taille), (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle((0, 0, taille - 1, taille - 1), radius=taille // 6, fill=couleur)
    return img


def dessiner_depuis_logo(taille: int = 256) -> Image.Image:
    img = _fond(taille, BLANC)
    logo = Image.open(LOGO_PATH).convert("RGBA")
    logo = logo.crop(logo.getbbox())  # retire les marges transparentes
    cote = int(taille * 0.84)
    logo.thumbnail((cote, cote), Image.Resampling.LANCZOS)
    img.alpha_composite(logo, ((taille - logo.width) // 2, (taille - logo.height) // 2))
    return img


def dessiner_secours(taille: int = 256) -> Image.Image:
    img = _fond(taille, BLEU_GTV)
    d = ImageDraw.Draw(img)
    police = _police(int(taille * 0.36))
    boite = d.textbbox((0, 0), "GTV", font=police)
    x = (taille - (boite[2] - boite[0])) / 2 - boite[0]
    y = (taille - (boite[3] - boite[1])) / 2 - boite[1]
    d.text((x, y), "GTV", font=police, fill=BLANC)
    return img


def generer(force: bool = False) -> Path:
    if ICON_PATH.exists() and not force:
        print(f"Icône déjà présente : {ICON_PATH}")
        return ICON_PATH
    img = dessiner_depuis_logo(256) if LOGO_PATH.exists() else dessiner_secours(256)
    for chemin in (ICON_PATH, FAVICON_PATH):
        img.save(chemin, format="ICO", sizes=TAILLES)
        print(f"Icône générée : {chemin}")
    return ICON_PATH


if __name__ == "__main__":
    generer(force="--force" in sys.argv)
