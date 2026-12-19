"""Génère assets/icon.ico (logo GTV Stock) avec Pillow, s'il est absent.

Usage : python assets/generate_icon.py [--force]
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ICON_PATH = Path(__file__).resolve().parent / "icon.ico"
BLEU_FONCE = (15, 38, 84, 255)
ORANGE = (245, 158, 11, 255)
BLANC = (255, 255, 255, 255)


def _police(taille: int) -> ImageFont.ImageFont:
    """Cherche une police TrueType grasse courante, sinon police par défaut."""
    for nom in ("arialbd.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf", "segoeuib.ttf"):
        try:
            return ImageFont.truetype(nom, taille)
        except OSError:
            continue
    return ImageFont.load_default(size=taille)


def dessiner(taille: int = 256) -> Image.Image:
    img = Image.new("RGBA", (taille, taille), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rayon = taille // 6
    d.rounded_rectangle((0, 0, taille - 1, taille - 1), radius=rayon, fill=BLEU_FONCE)
    # Bandeau orange en bas (rappel "étiquette de stock")
    h = taille // 7
    d.rounded_rectangle(
        (taille // 8, taille - h - taille // 8, taille - taille // 8, taille - taille // 8),
        radius=h // 2,
        fill=ORANGE,
    )
    police = _police(int(taille * 0.36))
    texte = "GTV"
    boite = d.textbbox((0, 0), texte, font=police)
    lw, lh = boite[2] - boite[0], boite[3] - boite[1]
    x = (taille - lw) / 2 - boite[0]
    y = (taille - lh) / 2 - boite[1] - taille * 0.08
    d.text((x, y), texte, font=police, fill=BLANC)
    return img


def generer(force: bool = False) -> Path:
    if ICON_PATH.exists() and not force:
        print(f"Icône déjà présente : {ICON_PATH}")
        return ICON_PATH
    img = dessiner(256)
    img.save(ICON_PATH, format="ICO", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print(f"Icône générée : {ICON_PATH}")
    return ICON_PATH


if __name__ == "__main__":
    generer(force="--force" in sys.argv)
