"""Modèles SQLAlchemy — tables du cahier des charges (categories, materiels, utilisateurs, mouvements,
inventaires) + table journal (audit, ajoutée en v1.1)."""
from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import Boolean, CheckConstraint, Date, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base, UTCDateTime, utcnow

ETATS_MATERIEL = ("disponible", "en_pret", "en_reparation", "hors_service")
ROLES = ("admin", "magasinier", "chef", "employe")
TYPES_MOUVEMENT = ("SORTIE", "ENTREE")
ETATS_SORTIE = ("neuf", "bon", "usage")
ETATS_RETOUR = ("bon", "endommage", "panne")


def _in(col: str, valeurs: tuple[str, ...]) -> str:
    return f"{col} IN ({', '.join(repr(v) for v in valeurs)})"


class Categorie(Base):
    __tablename__ = "categories"
    __table_args__ = (Index("ux_categories_prefixe", "prefixe", unique=True),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nom: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    # Préfixe de la série de références (GTV-<prefixe>-001…). Colonne ajoutée par migration légère.
    prefixe: Mapped[str | None] = mapped_column(String(10))

    materiels: Mapped[list[Materiel]] = relationship(back_populates="categorie")


class Materiel(Base):
    __tablename__ = "materiels"
    __table_args__ = (
        CheckConstraint(_in("etat", ETATS_MATERIEL), name="ck_materiels_etat"),
        Index("ux_materiels_reference", "reference", unique=True),
        Index("ix_materiels_etat", "etat"),
        Index("ix_materiels_categorie_id", "categorie_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code_barre: Mapped[str | None] = mapped_column(String(64), unique=True)
    reference: Mapped[str] = mapped_column(String(100), nullable=False)
    designation: Mapped[str] = mapped_column(String(200), nullable=False)
    categorie_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id"))
    etat: Mapped[str] = mapped_column(String(20), nullable=False, default="disponible")
    date_achat: Mapped[date | None] = mapped_column(Date)
    valeur_achat: Mapped[int | None] = mapped_column(Integer)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, default=utcnow)

    categorie: Mapped[Categorie | None] = relationship(back_populates="materiels", lazy="joined")


class Utilisateur(Base):
    __tablename__ = "utilisateurs"
    __table_args__ = (CheckConstraint(_in("role", ROLES), name="ck_utilisateurs_role"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nom_complet: Mapped[str] = mapped_column(String(150), nullable=False)
    service: Mapped[str | None] = mapped_column(String(100))
    email: Mapped[str | None] = mapped_column(String(150), unique=True)
    telephone: Mapped[str | None] = mapped_column(String(30))
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="employe")
    password_hash: Mapped[str | None] = mapped_column(String(100))
    peut_se_connecter: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    actif: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    # v1.1 : mot de passe à changer à la prochaine connexion (admin par défaut, réinitialisation)
    doit_changer_mdp: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class Mouvement(Base):
    __tablename__ = "mouvements"
    __table_args__ = (
        CheckConstraint(_in("type_mouvement", TYPES_MOUVEMENT), name="ck_mouvements_type"),
        Index("ix_mouvements_date_retour_prevue", "date_retour_prevue"),
        Index("ix_mouvements_date_retour_effective", "date_retour_effective"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    materiel_id: Mapped[int] = mapped_column(ForeignKey("materiels.id"), nullable=False, index=True)
    utilisateur_id: Mapped[int] = mapped_column(ForeignKey("utilisateurs.id"), nullable=False, index=True)
    type_mouvement: Mapped[str] = mapped_column(String(10), nullable=False, default="SORTIE")
    date_mouvement: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, default=utcnow, index=True)
    motif: Mapped[str | None] = mapped_column(Text)
    etat_sortie: Mapped[str | None] = mapped_column(String(20))
    etat_retour: Mapped[str | None] = mapped_column(String(20))
    date_retour_prevue: Mapped[datetime | None] = mapped_column(UTCDateTime)
    date_retour_effective: Mapped[datetime | None] = mapped_column(UTCDateTime)
    remarque: Mapped[str | None] = mapped_column(Text)
    valide_par: Mapped[str | None] = mapped_column(String(150))

    materiel: Mapped[Materiel] = relationship(lazy="joined")
    utilisateur: Mapped[Utilisateur] = relationship(lazy="joined")


class Inventaire(Base):
    """Pointage d'inventaire : une ligne par matériel et par session (reference_session)."""

    __tablename__ = "inventaires"
    __table_args__ = (Index("ix_inventaires_reference_session", "reference_session"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    materiel_id: Mapped[int] = mapped_column(ForeignKey("materiels.id"), nullable=False)
    reference_session: Mapped[str | None] = mapped_column(String(100))
    date_inventaire: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, default=utcnow)
    present: Mapped[bool] = mapped_column(Boolean, nullable=False)
    etat_constate: Mapped[str | None] = mapped_column(String(20))
    observateur: Mapped[str | None] = mapped_column(String(150))
    remarque: Mapped[str | None] = mapped_column(Text)


class Journal(Base):
    """Journal d'audit : qui a fait quoi, quand (écrit dans la même transaction que l'action)."""

    __tablename__ = "journal"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    date: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, default=utcnow, index=True)
    utilisateur_id: Mapped[int | None] = mapped_column(ForeignKey("utilisateurs.id", ondelete="SET NULL"))
    utilisateur_nom: Mapped[str | None] = mapped_column(String(150))
    action: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    entite: Mapped[str | None] = mapped_column(String(30))
    entite_id: Mapped[str | None] = mapped_column(String(100))
    details: Mapped[str | None] = mapped_column(Text)
