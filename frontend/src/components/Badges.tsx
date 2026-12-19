import type { EtatMateriel, Mouvement, Role } from "@/types";
import { LIBELLES_ETAT, LIBELLES_ROLE } from "@/lib/format";

// Étiquettes rectangulaires (rayon 3 px), cohérentes avec les angles nets de la charte
const BASE = "inline-flex items-center gap-1 rounded-[3px] px-2 py-0.5 text-xs font-semibold ring-1 ring-inset";

// vert = disponible, orange = en prêt, rouge = retard / hors service, gris = réparation
const STYLES_ETAT: Record<EtatMateriel, string> = {
  disponible: "bg-emerald-50 text-emerald-700 ring-emerald-600/20",
  en_pret: "bg-orange-50 text-orange-700 ring-orange-600/20",
  en_reparation: "bg-slate-100 text-slate-600 ring-slate-500/20",
  hors_service: "bg-red-50 text-red-700 ring-red-600/20",
};

export function BadgeEtat({ etat }: { etat: EtatMateriel }) {
  return <span className={`${BASE} ${STYLES_ETAT[etat]}`}>{LIBELLES_ETAT[etat]}</span>;
}

export function BadgeMouvement({ mouvement }: { mouvement: Mouvement }) {
  if (mouvement.en_retard) {
    return <span className={`${BASE} bg-red-50 text-red-700 ring-red-600/20`}>En retard</span>;
  }
  if (mouvement.en_cours) {
    return <span className={`${BASE} bg-orange-50 text-orange-700 ring-orange-600/20`}>En cours</span>;
  }
  return <span className={`${BASE} bg-emerald-50 text-emerald-700 ring-emerald-600/20`}>Rendu</span>;
}

const STYLES_ROLE: Record<Role, string> = {
  admin: "bg-brand-600 text-white ring-brand-700",
  magasinier: "bg-ciel-100 text-brand-800 ring-ciel-400/50",
  chef: "bg-violet-50 text-violet-700 ring-violet-600/20",
  employe: "bg-slate-100 text-slate-600 ring-slate-500/20",
};

export function BadgeRole({ role }: { role: Role }) {
  return <span className={`${BASE} ${STYLES_ROLE[role]}`}>{LIBELLES_ROLE[role]}</span>;
}

export function BadgeActif({ actif }: { actif: boolean }) {
  return actif ? (
    <span className={`${BASE} bg-emerald-50 text-emerald-700 ring-emerald-600/20`}>Actif</span>
  ) : (
    <span className={`${BASE} bg-slate-100 text-slate-500 ring-slate-500/20`}>Inactif</span>
  );
}
