import { lazy, type ComponentType, type ReactNode } from "react";
import { HashRouter, Navigate, Route, Routes } from "react-router-dom";
import { ProtectedRoute } from "@/auth/ProtectedRoute";
import { AppLayout } from "@/layouts/AppLayout";
import { LoginPage } from "@/pages/LoginPage";
import type { Role } from "@/types";

/** Écran chargé à la demande : le démarrage n'attend que l'écran de connexion. */
function page<M extends Record<string, unknown>>(charger: () => Promise<M>, nom: keyof M) {
  return lazy(async () => ({ default: (await charger())[nom] as ComponentType }));
}

const DashboardPage = page(() => import("@/pages/DashboardPage"), "DashboardPage");
const MaterielsPage = page(() => import("@/pages/MaterielsPage"), "MaterielsPage");
const MaterielNouveauPage = page(() => import("@/pages/MaterielNouveauPage"), "MaterielNouveauPage");
const MaterielDetailPage = page(() => import("@/pages/MaterielDetailPage"), "MaterielDetailPage");
const MouvementsPage = page(() => import("@/pages/MouvementsPage"), "MouvementsPage");
const SortiePage = page(() => import("@/pages/SortiePage"), "SortiePage");
const RetourPage = page(() => import("@/pages/RetourPage"), "RetourPage");
const UtilisateursPage = page(() => import("@/pages/UtilisateursPage"), "UtilisateursPage");
const RapportsPage = page(() => import("@/pages/RapportsPage"), "RapportsPage");
const InventairesPage = page(() => import("@/pages/InventairesPage"), "InventairesPage");
const InventaireSessionPage = page(() => import("@/pages/InventaireSessionPage"), "InventaireSessionPage");
const JournalPage = page(() => import("@/pages/JournalPage"), "JournalPage");
const SauvegardesPage = page(() => import("@/pages/SauvegardesPage"), "SauvegardesPage");
const MonComptePage = page(() => import("@/pages/MonComptePage"), "MonComptePage");
const AProposPage = page(() => import("@/pages/AProposPage"), "AProposPage");

const GESTION: Role[] = ["admin", "magasinier"];
const ADMIN: Role[] = ["admin"];

function Reserve({ roles, children }: { roles: Role[]; children: ReactNode }) {
  return <ProtectedRoute roles={roles}>{children}</ProtectedRoute>;
}

export default function App() {
  return (
    <HashRouter>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route
          element={
            <ProtectedRoute>
              <AppLayout />
            </ProtectedRoute>
          }
        >
          <Route path="/dashboard" element={<DashboardPage />} />
          <Route path="/materiels" element={<MaterielsPage />} />
          <Route
            path="/materiels/nouveau"
            element={
              <Reserve roles={GESTION}>
                <MaterielNouveauPage />
              </Reserve>
            }
          />
          <Route path="/materiels/:id" element={<MaterielDetailPage />} />
          <Route path="/mouvements" element={<MouvementsPage />} />
          <Route
            path="/mouvements/sortie"
            element={
              <Reserve roles={GESTION}>
                <SortiePage />
              </Reserve>
            }
          />
          <Route
            path="/mouvements/:id/retour"
            element={
              <Reserve roles={GESTION}>
                <RetourPage />
              </Reserve>
            }
          />
          <Route
            path="/utilisateurs"
            element={
              <Reserve roles={GESTION}>
                <UtilisateursPage />
              </Reserve>
            }
          />
          <Route path="/rapports" element={<RapportsPage />} />
          <Route path="/inventaires" element={<InventairesPage />} />
          <Route path="/inventaires/:ref" element={<InventaireSessionPage />} />
          <Route
            path="/journal"
            element={
              <Reserve roles={ADMIN}>
                <JournalPage />
              </Reserve>
            }
          />
          <Route
            path="/sauvegardes"
            element={
              <Reserve roles={ADMIN}>
                <SauvegardesPage />
              </Reserve>
            }
          />
          <Route path="/mon-compte" element={<MonComptePage />} />
          <Route path="/a-propos" element={<AProposPage />} />
        </Route>
        <Route path="*" element={<Navigate to="/dashboard" replace />} />
      </Routes>
    </HashRouter>
  );
}
