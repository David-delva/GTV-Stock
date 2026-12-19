import { Suspense } from "react";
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
        `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
          isActive ? "bg-white/15 text-white" : "text-brand-200 hover:bg-white/5 hover:text-white"
        }`
      }
    >
      {lien.icone}
      <span className="flex-1">{lien.libelle}</span>
      {lien.retards && nbRetards > 0 && (
        <span
          className="min-w-[1.25rem] rounded-full bg-red-500 px-1.5 py-0.5 text-center text-[11px] font-bold leading-none text-white"
          title={`${nbRetards} prêt(s) en retard`}
        >
          {nbRetards}
        </span>
      )}
    </NavLink>
  );
}

export function Logo({ clair = false }: { clair?: boolean }) {
  return (
    <div className="flex items-center gap-2.5">
      <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-white/10 ring-1 ring-white/20">
        <span className={`text-sm font-black tracking-tight ${clair ? "text-white" : "text-brand-800"}`}>GTV</span>
      </div>
      <div className="leading-tight">
        <div className={`text-base font-bold ${clair ? "text-white" : "text-brand-900"}`}>GTV Stock</div>
        <div className={`text-[11px] ${clair ? "text-brand-200" : "text-slate-500"}`}>Service magasin</div>
      </div>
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
      <aside className="flex w-60 shrink-0 flex-col bg-brand-900 text-brand-100">
        <div className="border-b border-white/10 px-5 py-4">
          <Logo clair />
        </div>
        <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4">
          {!motDePasseProvisoire && (
            <>
              {liens.map((l) => (
                <LienMenu key={l.to} lien={l} nbRetards={nbRetards} />
              ))}
              {liensAdmin.length > 0 && (
                <>
                  <div className="px-3 pb-1 pt-5 text-[11px] font-semibold uppercase tracking-wider text-brand-400">
                    Administration
                  </div>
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
          className="flex items-center gap-2 px-5 py-4 text-[11px] text-brand-300 hover:text-white"
          title="À propos de GTV Stock"
        >
          <Info className="h-3.5 w-3.5" /> Gabon Télévision — v{__APP_VERSION__}
        </Link>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-16 shrink-0 items-center justify-between border-b border-slate-200 bg-white px-6">
          <span className="text-lg font-semibold text-brand-900">GTV Stock</span>
          <div className="flex items-center gap-4">
            <Link to="/mon-compte" className="rounded-lg px-2 py-1 text-right hover:bg-slate-50" title="Mon compte">
              <div className="text-sm font-medium text-slate-700">{user.nom_complet}</div>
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
