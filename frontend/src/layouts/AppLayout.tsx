import { Suspense, useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import {
  ArrowLeftRight,
  BarChart3,
  ClipboardCheck,
  DatabaseBackup,
  History,
  Info,
  LayoutDashboard,
  LogOut,
  Package,
  Users,
} from "lucide-react";
import type { ReactNode } from "react";
import { useAuth } from "@/auth/AuthContext";
import { AlerteRetards, useRetards } from "@/components/AlerteRetards";
import { BadgeRole } from "@/components/Badges";
import { ErreurEcran } from "@/components/ErreurEcran";
import { Chargement } from "@/components/Feedback";
import { CartoucheLogo } from "@/components/LogoGTV";
import { FUSEAU } from "@/lib/format";
import type { Role } from "@/types";

interface Lien {
  to: string;
  libelle: string;
  icone: ReactNode;
  roles?: Role[];
  /** Pastille rouge : nombre de prêts en retard */
  retards?: boolean;
}

const LIENS: Lien[] = [
  { to: "/dashboard", libelle: "Tableau de bord", icone: <LayoutDashboard className="h-5 w-5" /> },
  { to: "/materiels", libelle: "Matériel", icone: <Package className="h-5 w-5" /> },
  { to: "/mouvements", libelle: "Mouvements", icone: <ArrowLeftRight className="h-5 w-5" />, retards: true },
  { to: "/inventaires", libelle: "Inventaire", icone: <ClipboardCheck className="h-5 w-5" /> },
  { to: "/utilisateurs", libelle: "Utilisateurs", icone: <Users className="h-5 w-5" />, roles: ["admin", "magasinier"] },
  { to: "/rapports", libelle: "Rapports", icone: <BarChart3 className="h-5 w-5" /> },
];

const LIENS_ADMIN: Lien[] = [
  { to: "/journal", libelle: "Journal d'activité", icone: <History className="h-5 w-5" />, roles: ["admin"] },
  { to: "/sauvegardes", libelle: "Sauvegardes", icone: <DatabaseBackup className="h-5 w-5" />, roles: ["admin"] },
];

function LienMenu({ lien, nbRetards }: { lien: Lien; nbRetards: number }) {
  return (
    <NavLink
      to={lien.to}
      className={({ isActive }) =>
        `relative flex items-center gap-3 py-2.5 pl-5 pr-4 text-[15px] font-medium transition-colors ${
          isActive
            ? "coupe-biais bg-[rgb(var(--menu-actif-fond))] text-white"
            : "text-[rgb(var(--menu-texte))] hover:bg-white/5 hover:text-white"
        }`
      }
    >
      {lien.icone}
      <span className="flex-1">{lien.libelle}</span>
      {lien.retards && nbRetards > 0 && (
        <span
          className="chiffres min-w-[1.5rem] rounded-[3px] bg-direct-500 px-1.5 py-0.5 text-center text-xs font-bold leading-none text-white"
          title={`${nbRetards} prêt(s) en retard`}
        >
          {nbRetards}
        </span>
      )}
    </NavLink>
  );
}

const FORMAT_JOUR = new Intl.DateTimeFormat("fr-FR", { timeZone: FUSEAU, weekday: "short", day: "numeric", month: "short" });
const FORMAT_HEURE = new Intl.DateTimeFormat("fr-FR", { timeZone: FUSEAU, hour: "2-digit", minute: "2-digit" });

/** Horloge de régie : date et heure de Libreville, mise à jour chaque minute. */
function Horloge() {
  const [maintenant, setMaintenant] = useState(() => new Date());
  useEffect(() => {
    const id = window.setInterval(() => setMaintenant(new Date()), 15_000);
    return () => window.clearInterval(id);
  }, []);
  return (
    <div className="chiffres flex items-baseline gap-2 text-slate-500" title="Heure de Libreville">
      <span className="text-sm uppercase tracking-wide">{FORMAT_JOUR.format(maintenant)}</span>
      <span className="text-xl font-semibold text-brand-900">{FORMAT_HEURE.format(maintenant)}</span>
    </div>
  );
}

export function AppLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const { data: retards } = useRetards();
  if (!user) return null;

  const autorise = (l: Lien) => !l.roles || l.roles.includes(user.role);
  const liens = LIENS.filter(autorise);
  const liensAdmin = LIENS_ADMIN.filter(autorise);
  const nbRetards = retards?.length ?? 0;
  const motDePasseProvisoire = user.doit_changer_mdp;

  const deconnexion = () => {
    logout();
    navigate("/login", { replace: true });
  };

  return (
    <div className="flex h-full">
      <aside className="flex w-[var(--menu-largeur)] shrink-0 flex-col bg-[rgb(var(--menu-fond))]">
        <div className="filet-gtv h-1 shrink-0" />
        <div className="flex items-center gap-3 py-5 pr-4">
          <CartoucheLogo />
          <div className="leading-tight">
            <div className="font-display text-xl font-bold uppercase tracking-wide text-white">GTV Stock</div>
            <div className="text-xs text-ciel-300">Service magasin</div>
          </div>
        </div>
        <nav className="flex-1 space-y-0.5 overflow-y-auto pb-4 pr-3">
          {!motDePasseProvisoire && (
            <>
              {liens.map((l) => (
                <LienMenu key={l.to} lien={l} nbRetards={nbRetards} />
              ))}
              {liensAdmin.length > 0 && (
                <>
                  <div className="titre-section px-5 pb-1.5 pt-6 text-brand-400">Administration</div>
                  {liensAdmin.map((l) => (
                    <LienMenu key={l.to} lien={l} nbRetards={nbRetards} />
                  ))}
                </>
              )}
            </>
          )}
        </nav>
        <Link
          to="/a-propos"
          className="flex items-center gap-2 border-t border-white/10 px-5 py-3.5 text-xs text-brand-300 hover:text-white"
          title="À propos de GTV Stock"
        >
          <Info className="h-3.5 w-3.5" /> Gabon Télévision · v{__APP_VERSION__}
        </Link>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-[var(--entete-hauteur)] shrink-0 items-center justify-between border-b border-slate-200 bg-white px-6">
          <div className="flex items-center gap-3">
            <span className="h-6 w-1 bg-brand-600" aria-hidden />
            <Horloge />
          </div>
          <div className="flex items-center gap-4">
            <Link to="/mon-compte" className="rounded px-2 py-1 text-right hover:bg-slate-50" title="Mon compte">
              <div className="text-sm font-semibold text-slate-700">{user.nom_complet}</div>
              <BadgeRole role={user.role} />
            </Link>
            <button type="button" className="btn-secondary btn-sm" onClick={deconnexion}>
              <LogOut className="h-4 w-4" /> Déconnexion
            </button>
          </div>
        </header>
        <main className="flex-1 overflow-y-auto p-6">
          <ErreurEcran cle={location.pathname}>
            <Suspense fallback={<Chargement />}>
              <Outlet />
            </Suspense>
          </ErreurEcran>
        </main>
        {!motDePasseProvisoire && <AlerteRetards />}
      </div>
    </div>
  );
}
