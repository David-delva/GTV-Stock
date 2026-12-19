import type { ReactNode } from "react";
import { Navigate, useLocation } from "react-router-dom";
import { ShieldAlert } from "lucide-react";
import { useAuth } from "./AuthContext";
import { Chargement } from "@/components/Feedback";
import type { Role } from "@/types";

interface Props {
  children: ReactNode;
  roles?: Role[];
}

export function ProtectedRoute({ children, roles }: Props) {
  const { user, chargement } = useAuth();
  const location = useLocation();

  if (chargement) return <Chargement plein />;
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  // Mot de passe provisoire ou par défaut : changement obligatoire avant tout autre écran
  if (user.doit_changer_mdp && location.pathname !== "/mon-compte") {
    return <Navigate to="/mon-compte" replace />;
  }
  if (roles && !roles.includes(user.role)) {
    return (
      <div className="card mx-auto mt-16 max-w-md p-8 text-center">
        <ShieldAlert className="mx-auto mb-3 h-10 w-10 text-red-500" />
        <h2 className="text-lg font-semibold">Accès refusé</h2>
        <p className="mt-1 text-sm text-slate-500">Votre rôle ne permet pas d'accéder à cette page.</p>
      </div>
    );
  }
  return <>{children}</>;
}
