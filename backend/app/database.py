"""Moteur SQLite, sessions et initialisation de la base."""
from __future__ import annotations

import logging
from collections.abc import Iterator
from datetime import datetime, timezone

from sqlalchemy import DateTime, Engine, create_engine, event, inspect, select, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.types import TypeDecorator

from app.config import get_db_path

logger = logging.getLogger("gtvstock")


class Base(DeclarativeBase):
    pass


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class UTCDateTime(TypeDecorator[datetime]):
    """Stocke des dates UTC naïves dans SQLite et les restitue avec le fuseau UTC."""

    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: object) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            # Une date naïve est considérée comme déjà en UTC
            return value
        return value.astimezone(timezone.utc).replace(tzinfo=None)

    def process_result_value(self, value: datetime | None, dialect: object) -> datetime | None:
        if value is None:
            return None
        return value.replace(tzinfo=timezone.utc)


SessionLocal = sessionmaker(autoflush=False, expire_on_commit=False)
_engine: Engine | None = None


def _activer_pragmas(dbapi_connection: object, connection_record: object) -> None:
    curseur = dbapi_connection.cursor()  # type: ignore[attr-defined]
    curseur.execute("PRAGMA foreign_keys=ON")
    curseur.execute("PRAGMA busy_timeout=5000")
    # Performance : journal WAL (lectures concurrentes) et synchronisation allégée (sûre en WAL)
    curseur.execute("PRAGMA journal_mode=WAL")
    curseur.execute("PRAGMA synchronous=NORMAL")
    curseur.close()


def get_engine() -> Engine:
    global _engine
    if _engine is None:
        chemin = get_db_path()
        _engine = create_engine(
            f"sqlite:///{chemin.as_posix()}",
            connect_args={"check_same_thread": False},
        )
        event.listen(_engine, "connect", _activer_pragmas)
        SessionLocal.configure(bind=_engine)
    return _engine


def reset_engine() -> None:
    """Ferme le moteur courant (tests, arrêt de l'application)."""
    global _engine
    if _engine is not None:
        _engine.dispose()
        _engine = None


def get_db() -> Iterator[Session]:
    get_engine()
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Crée les tables et, si la base est vide, lance le seed minimal."""
    from app import models  # noqa: F401  (enregistre les modèles)
    from app.seed import seed_minimal, signaler_mot_de_passe_par_defaut

    from app.services.references import completer_prefixes

    engine = get_engine()
    Base.metadata.create_all(engine)
    ajouts = migrer(engine)
    with SessionLocal() as db:
        if db.scalar(select(models.Utilisateur.id).limit(1)) is None:
            logger.info("Base vide : initialisation minimale (admin + catégories).")
            seed_minimal(db)
        completer_prefixes(db)
        if "doit_changer_mdp" in ajouts:
            # Base antérieure à la v1.1 : l'admin qui a gardé le mot de passe d'origine devra le changer.
            signaler_mot_de_passe_par_defaut(db)


INDEX_PERFORMANCE = (
    "CREATE INDEX IF NOT EXISTS ix_materiels_etat ON materiels (etat)",
    "CREATE INDEX IF NOT EXISTS ix_materiels_categorie_id ON materiels (categorie_id)",
    "CREATE INDEX IF NOT EXISTS ix_mouvements_date_retour_prevue ON mouvements (date_retour_prevue)",
    "CREATE INDEX IF NOT EXISTS ix_mouvements_date_retour_effective ON mouvements (date_retour_effective)",
    "CREATE INDEX IF NOT EXISTS ix_inventaires_reference_session ON inventaires (reference_session)",
)


def migrer(engine: Engine) -> set[str]:
    """Mises à niveau légères des bases existantes (pas d'Alembic) : ajouts uniquement, jamais de perte.

    Renvoie les noms des colonnes ajoutées.
    """
    ajouts: set[str] = set()
    inspecteur = inspect(engine)
    colonnes = {c["name"] for c in inspecteur.get_columns("categories")}
    colonnes_utilisateurs = {c["name"] for c in inspecteur.get_columns("utilisateurs")}
    with engine.begin() as cnx:
        if "prefixe" not in colonnes:
            logger.info("Migration : ajout de la colonne categories.prefixe")
            cnx.execute(text("ALTER TABLE categories ADD COLUMN prefixe VARCHAR(10)"))
            ajouts.add("prefixe")
        if "doit_changer_mdp" not in colonnes_utilisateurs:
            logger.info("Migration : ajout de la colonne utilisateurs.doit_changer_mdp")
            cnx.execute(text("ALTER TABLE utilisateurs ADD COLUMN doit_changer_mdp BOOLEAN NOT NULL DEFAULT 0"))
            ajouts.add("doit_changer_mdp")
        cnx.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS ux_categories_prefixe ON categories (prefixe)"))
        for instruction in INDEX_PERFORMANCE:
            cnx.execute(text(instruction))
    try:
        with engine.begin() as cnx:
            cnx.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS ux_materiels_reference ON materiels (reference)"))
    except Exception:  # doublons hérités : l'unicité reste contrôlée par le service
        logger.warning("Index unique sur materiels.reference non créé : références en double existantes.")
    return ajouts
