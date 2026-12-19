"""Gestion des comptes et des emprunteurs."""
from __future__ import annotations

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.errors import ErreurMetier, Introuvable
from app.core.security import hash_password, verify_password
from app.core.deps import ROLES_CONNEXION
from app.models import Utilisateur
from app.schemas import UtilisateurCreate, UtilisateurOut, UtilisateurUpdate
from app.services import securite
from app.services.commun import paginer
from app.services.journal import differences, journaliser

MESSAGE_LOGIN = "Identifiants invalides ou compte non autorisé."


def vers_out(u: Utilisateur) -> UtilisateurOut:
    return UtilisateurOut.model_validate(u)


def _message_blocage(secondes: int) -> str:
    minutes = max(1, (secondes + 59) // 60)
    return (
        "Trop de tentatives de connexion échouées. "
        f"Réessayez dans {minutes} minute{'s' if minutes > 1 else ''}."
    )


def authentifier(db: Session, email: str, mot_de_passe: str) -> Utilisateur:
    """R8 : refus (message générique) si compte inconnu, inactif ou sans droit de connexion.

    Après 5 échecs en 15 minutes, l'adresse est bloquée 5 minutes (429).
    """
    restant = securite.secondes_restantes(email)
    if restant:
        raise ErreurMetier(_message_blocage(restant), 429)
    user = db.scalar(select(Utilisateur).where(func.lower(Utilisateur.email) == email.strip().lower()))
    if (
        user is None
        or not user.actif
        or not user.peut_se_connecter
        or user.role not in ROLES_CONNEXION
        or not verify_password(mot_de_passe, user.password_hash)
    ):
        bloque = securite.enregistrer_echec(email)
        cible = email.strip().lower()[:150]
        journaliser(db, None, "CONNEXION_ECHEC", "utilisateur", user.id if user else None, {"email": cible}, nom=cible)
        if bloque:
            journaliser(db, None, "COMPTE_BLOQUE", "utilisateur", user.id if user else None,
                        {"email": cible, "duree": f"{securite.DUREE_BLOCAGE_SECONDES // 60} min"}, nom=cible)
        db.commit()
        if bloque:
            raise ErreurMetier(_message_blocage(securite.DUREE_BLOCAGE_SECONDES), 429)
        raise ErreurMetier(MESSAGE_LOGIN, 401)
    securite.reinitialiser(email)
    journaliser(db, user, "CONNEXION", "utilisateur", user.id)
    db.commit()
    return user


def _get(db: Session, user_id: int) -> Utilisateur:
    u = db.get(Utilisateur, user_id)
    if u is None:
        raise Introuvable("Utilisateur introuvable.")
    return u


def _verifier_email(db: Session, email: str | None, exclure_id: int | None = None) -> None:
    if email is None:
        return
    requete = select(Utilisateur.id).where(func.lower(Utilisateur.email) == email.lower())
    if exclure_id is not None:
        requete = requete.where(Utilisateur.id != exclure_id)
    if db.scalar(requete) is not None:
        raise ErreurMetier("Cette adresse e-mail est déjà utilisée.")


def _verifier_coherence(role: str, peut_se_connecter: bool, email: str | None, a_mot_de_passe: bool) -> None:
    if not peut_se_connecter:
        return
    if role == "employe":
        raise ErreurMetier("Un emprunteur (rôle employé) ne peut pas avoir d'accès à l'application.")
    if not email:
        raise ErreurMetier("Une adresse e-mail est obligatoire pour un compte avec connexion.")
    if not a_mot_de_passe:
        raise ErreurMetier("Un mot de passe est obligatoire pour un compte avec connexion.")


def lister(
    db: Session,
    *,
    role: str | None = None,
    peut_se_connecter: bool | None = None,
    actif: bool | None = None,
    compte: bool | None = None,
    q: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[UtilisateurOut], int, int, int]:
    requete = select(Utilisateur)
    if role:
        requete = requete.where(Utilisateur.role == role)
    if peut_se_connecter is not None:
        requete = requete.where(Utilisateur.peut_se_connecter == peut_se_connecter)
    if actif is not None:
        requete = requete.where(Utilisateur.actif == actif)
    if compte is True:
        requete = requete.where(Utilisateur.role != "employe")
    elif compte is False:
        requete = requete.where(Utilisateur.role == "employe")
    if q and q.strip():
        motif = f"%{q.strip().lower()}%"
        requete = requete.where(
            or_(
                func.lower(Utilisateur.nom_complet).like(motif),
                func.lower(Utilisateur.email).like(motif),
                func.lower(Utilisateur.service).like(motif),
                func.lower(Utilisateur.telephone).like(motif),
            )
        )
    requete = requete.order_by(Utilisateur.nom_complet.asc(), Utilisateur.id.asc())
    items, total, page, page_size = paginer(db, requete, page, page_size)
    return [vers_out(u) for u in items], total, page, page_size


def creer(db: Session, data: UtilisateurCreate, operateur: Utilisateur) -> UtilisateurOut:
    if operateur.role != "admin" and (data.role != "employe" or data.peut_se_connecter):
        raise ErreurMetier("Accès refusé : un magasinier ne peut créer que des emprunteurs.", 403)
    _verifier_email(db, data.email)
    _verifier_coherence(data.role, data.peut_se_connecter, data.email, bool(data.password))
    u = Utilisateur(
        nom_complet=data.nom_complet,
        service=data.service,
        email=data.email,
        telephone=data.telephone,
        role=data.role,
        peut_se_connecter=data.peut_se_connecter,
        actif=data.actif,
        password_hash=hash_password(data.password) if data.password else None,
        # Mot de passe choisi par l'administrateur : l'utilisateur le remplacera à sa première connexion.
        doit_changer_mdp=bool(data.password and data.peut_se_connecter),
    )
    db.add(u)
    db.flush()
    journaliser(db, operateur, "UTILISATEUR_CREE", "utilisateur", u.id,
                {"nom": u.nom_complet, "role": u.role, "connexion": u.peut_se_connecter})
    db.commit()
    db.refresh(u)
    return vers_out(u)


def modifier(db: Session, user_id: int, data: UtilisateurUpdate, operateur: Utilisateur) -> UtilisateurOut:
    u = _get(db, user_id)
    champs = {k: v for k, v in data.model_dump(exclude_unset=True).items()}
    if "nom_complet" in champs and champs["nom_complet"] is None:
        raise ErreurMetier("Le nom complet est obligatoire.")
    for cle in ("role", "peut_se_connecter", "actif"):
        if cle in champs and champs[cle] is None:
            del champs[cle]

    if operateur.role != "admin":
        if u.role != "employe" or champs.get("role", "employe") != "employe" or champs.get("peut_se_connecter"):
            raise ErreurMetier("Accès refusé : un magasinier ne peut modifier que des emprunteurs.", 403)

    if u.id == operateur.id:
        if champs.get("actif") is False:
            raise ErreurMetier("Vous ne pouvez pas désactiver votre propre compte.")
        if "role" in champs and champs["role"] != u.role:
            raise ErreurMetier("Vous ne pouvez pas modifier votre propre rôle.")
        if champs.get("peut_se_connecter") is False:
            raise ErreurMetier("Vous ne pouvez pas retirer votre propre accès.")

    if "email" in champs:
        _verifier_email(db, champs["email"], exclure_id=u.id)

    role = champs.get("role", u.role)
    peut = champs.get("peut_se_connecter", u.peut_se_connecter)
    email = champs.get("email", u.email)
    if role == "employe" and "peut_se_connecter" not in champs:
        peut = False
        champs["peut_se_connecter"] = False
    _verifier_coherence(role, peut, email, u.password_hash is not None)

    avant = {c: getattr(u, c) for c in champs}
    for cle, valeur in champs.items():
        setattr(u, cle, valeur)
    modifs = differences(avant, champs)
    if modifs:
        journaliser(db, operateur, "UTILISATEUR_MODIFIE", "utilisateur", u.id, {"nom": u.nom_complet, **modifs})
    db.commit()
    db.refresh(u)
    return vers_out(u)


def changer_mot_de_passe(db: Session, user_id: int, nouveau: str, operateur: Utilisateur | None = None) -> None:
    """R9 : réinitialisation par l'administrateur (contrôle dans le router).

    L'utilisateur devra choisir son propre mot de passe à sa prochaine connexion (sauf l'admin lui-même).
    """
    u = _get(db, user_id)
    u.password_hash = hash_password(nouveau)
    u.doit_changer_mdp = operateur is None or operateur.id != u.id
    journaliser(db, operateur, "MDP_REINITIALISE", "utilisateur", u.id, {"nom": u.nom_complet})
    db.commit()
    if u.email:
        securite.reinitialiser(u.email)


def changer_mon_mot_de_passe(db: Session, user: Utilisateur, ancien: str, nouveau: str) -> UtilisateurOut:
    """Changement de son propre mot de passe (v1.1) : l'ancien mot de passe est exigé."""
    if not verify_password(ancien, user.password_hash):
        raise ErreurMetier("Mot de passe actuel incorrect.")
    if ancien == nouveau:
        raise ErreurMetier("Le nouveau mot de passe doit être différent de l'actuel.")
    user.password_hash = hash_password(nouveau)
    user.doit_changer_mdp = False
    journaliser(db, user, "MDP_CHANGE", "utilisateur", user.id)
    db.commit()
    db.refresh(user)
    return vers_out(user)
