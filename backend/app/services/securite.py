"""Protection contre les essais de mots de passe : blocage temporaire après plusieurs échecs.

Compteurs en mémoire (application mono-poste) : remis à zéro au redémarrage.
"""
from __future__ import annotations

import threading
import time

NB_ECHECS_MAX = 5
FENETRE_SECONDES = 15 * 60
DUREE_BLOCAGE_SECONDES = 5 * 60

_verrou = threading.Lock()
_echecs: dict[str, list[float]] = {}
_bloque_jusqu_a: dict[str, float] = {}


def _cle(email: str) -> str:
    return email.strip().lower()


def secondes_restantes(email: str, maintenant: float | None = None) -> int:
    """Durée de blocage restante (0 si le compte n'est pas bloqué)."""
    maintenant = maintenant if maintenant is not None else time.monotonic()
    with _verrou:
        fin = _bloque_jusqu_a.get(_cle(email))
        if fin is None:
            return 0
        if fin <= maintenant:
            del _bloque_jusqu_a[_cle(email)]
            return 0
        return int(fin - maintenant) + 1


def enregistrer_echec(email: str, maintenant: float | None = None) -> bool:
    """Enregistre un échec ; renvoie True si cet échec déclenche le blocage."""
    maintenant = maintenant if maintenant is not None else time.monotonic()
    cle = _cle(email)
    with _verrou:
        recents = [t for t in _echecs.get(cle, []) if maintenant - t < FENETRE_SECONDES]
        recents.append(maintenant)
        if len(recents) >= NB_ECHECS_MAX:
            _echecs.pop(cle, None)
            _bloque_jusqu_a[cle] = maintenant + DUREE_BLOCAGE_SECONDES
            return True
        _echecs[cle] = recents
        return False


def reinitialiser(email: str) -> None:
    with _verrou:
        _echecs.pop(_cle(email), None)
        _bloque_jusqu_a.pop(_cle(email), None)


def tout_reinitialiser() -> None:
    """Tests."""
    with _verrou:
        _echecs.clear()
        _bloque_jusqu_a.clear()
