import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { SESSION_EXPIREE, tokenStorage } from "@/api/client";
import { authApi } from "@/api/endpoints";
import { useDeconnexionInactivite } from "@/lib/inactivite";
import { reinitialiserAlerteRetards } from "@/lib/session";
import type { Role, Utilisateur } from "@/types";

/** Déconnexion automatique après 30 minutes sans activité (poste partagé). */
const DELAI_INACTIVITE_MS = 30 * 60 * 1000;
const CLE_MOTIF = "gtvstock.motif-deconnexion";

export type MotifDeconnexion = "inactivite" | "restauration";

export const MESSAGES_DECONNEXION: Record<MotifDeconnexion, string> = {
  inactivite: "Vous avez été déconnecté après 30 minutes d'inactivité.",
  restauration: "Les données ont été restaurées : reconnectez-vous.",
};

/** Lit (et efface) le motif de la dernière déconnexion automatique. */
export function lireMotifDeconnexion(): MotifDeconnexion | null {
  const motif = sessionStorage.getItem(CLE_MOTIF);
  sessionStorage.removeItem(CLE_MOTIF);
  return motif === "inactivite" || motif === "restauration" ? motif : null;
}

interface AuthState {
  user: Utilisateur | null;
  chargement: boolean;
  login: (email: string, password: string) => Promise<Utilisateur>;
  logout: (motif?: MotifDeconnexion) => void;
  /** Met à jour l'utilisateur connecté (ex. après changement de mot de passe). */
  majUtilisateur: (u: Utilisateur) => void;
  aRole: (...roles: Role[]) => boolean;
  peutGerer: boolean;
  estAdmin: boolean;
}

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const [user, setUser] = useState<Utilisateur | null>(null);
  const [chargement, setChargement] = useState<boolean>(() => tokenStorage.get() !== null);

  // Au démarrage : valide le jeton existant
  useEffect(() => {
    if (!tokenStorage.get()) return;
    let annule = false;
    authApi
      .me()
      .then((u) => {
        if (!annule) setUser(u);
      })
      .catch(() => {
        tokenStorage.clear();
      })
      .finally(() => {
        if (!annule) setChargement(false);
      });
    return () => {
      annule = true;
    };
  }, []);

  const logout = useCallback(
    (motif?: MotifDeconnexion) => {
      if (motif) sessionStorage.setItem(CLE_MOTIF, motif);
      reinitialiserAlerteRetards();
      tokenStorage.clear();
      setUser(null);
      queryClient.clear();
    },
    [queryClient],
  );

  useDeconnexionInactivite(user !== null, DELAI_INACTIVITE_MS, () => {
    logout("inactivite");
    window.location.hash = "#/login";
  });

  useEffect(() => {
    const surExpiration = () => {
      setUser(null);
      queryClient.clear();
    };
    window.addEventListener(SESSION_EXPIREE, surExpiration);
    return () => window.removeEventListener(SESSION_EXPIREE, surExpiration);
  }, [queryClient]);

  const login = useCallback(async (email: string, password: string) => {
    const res = await authApi.login(email, password);
    tokenStorage.set(res.access_token);
    setUser(res.user);
    return res.user;
  }, []);

  const valeur = useMemo<AuthState>(() => {
    const aRole = (...roles: Role[]) => user !== null && roles.includes(user.role);
    return {
      user,
      chargement,
      login,
      logout,
      majUtilisateur: setUser,
      aRole,
      peutGerer: aRole("admin", "magasinier"),
      estAdmin: aRole("admin"),
    };
  }, [user, chargement, login, logout]);

  return <AuthContext.Provider value={valeur}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth doit être utilisé dans AuthProvider");
  return ctx;
}
