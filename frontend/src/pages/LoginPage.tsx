import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Navigate, useNavigate } from "react-router-dom";
import { Info, LogIn } from "lucide-react";
import { lireMotifDeconnexion, MESSAGES_DECONNEXION, useAuth } from "@/auth/AuthContext";
import { messageErreur } from "@/api/client";
import { Champ } from "@/components/Champ";
import { MessageErreur } from "@/components/Feedback";

const schema = z.object({
  email: z.string().trim().min(1, "L'adresse e-mail est obligatoire.").email("Adresse e-mail invalide."),
  password: z.string().min(1, "Le mot de passe est obligatoire."),
});
type Valeurs = z.infer<typeof schema>;

export function LoginPage() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const [erreur, setErreur] = useState<string | null>(null);
  const [motif] = useState(lireMotifDeconnexion);
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<Valeurs>({ resolver: zodResolver(schema), defaultValues: { email: "", password: "" } });

  if (user) return <Navigate to="/dashboard" replace />;

  const onSubmit = async (v: Valeurs) => {
    setErreur(null);
    try {
      const u = await login(v.email, v.password);
      navigate(u.doit_changer_mdp ? "/mon-compte" : "/dashboard", { replace: true });
    } catch (e) {
      setErreur(messageErreur(e, "Connexion impossible."));
    }
  };

  return (
    <div className="flex min-h-full items-center justify-center bg-gradient-to-br from-brand-950 via-brand-900 to-brand-700 p-6">
      <div className="w-full max-w-sm">
        <div className="mb-8 text-center">
          <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-2xl bg-white shadow-lg">
            <span className="text-xl font-black text-brand-800">GTV</span>
          </div>
          <h1 className="text-2xl font-bold text-white">GTV Stock</h1>
          <p className="mt-1 text-sm text-brand-200">Gestion du matériel — Service magasin</p>
        </div>
        <form onSubmit={handleSubmit(onSubmit)} className="card space-y-4 p-6" noValidate>
          <h2 className="text-lg font-semibold text-brand-900">Connexion</h2>
          {motif && !erreur && (
            <div className="flex items-start gap-2 rounded-lg border border-brand-200 bg-brand-50 p-3 text-sm text-brand-800">
              <Info className="mt-0.5 h-4 w-4 shrink-0" /> {MESSAGES_DECONNEXION[motif]}
            </div>
          )}
          {erreur && <MessageErreur message={erreur} />}
          <Champ label="Adresse e-mail" erreur={errors.email?.message}>
            <input
              type="email"
              autoFocus
              autoComplete="username"
              className={`input ${errors.email ? "input-error" : ""}`}
              placeholder="prenom.nom@gtv.ga"
              {...register("email")}
            />
          </Champ>
          <Champ label="Mot de passe" erreur={errors.password?.message}>
            <input
              type="password"
              autoComplete="current-password"
              className={`input ${errors.password ? "input-error" : ""}`}
              {...register("password")}
            />
          </Champ>
          <button type="submit" className="btn-primary w-full" disabled={isSubmitting}>
            <LogIn className="h-4 w-4" />
            {isSubmitting ? "Connexion…" : "Se connecter"}
          </button>
        </form>
      </div>
    </div>
  );
}
