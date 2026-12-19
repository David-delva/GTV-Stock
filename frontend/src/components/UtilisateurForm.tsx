import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Champ } from "@/components/Champ";
import { LIBELLES_ROLE } from "@/lib/format";
import type { Role, Utilisateur, UtilisateurCreatePayload } from "@/types";

const ROLES_COMPTE: Role[] = ["admin", "magasinier", "chef"];

interface Props {
  mode: "compte" | "emprunteur";
  initial?: Utilisateur;
  onValider: (payload: UtilisateurCreatePayload) => Promise<void>;
  onAnnuler: () => void;
}

function construireSchema(mode: "compte" | "emprunteur", creation: boolean) {
  return z
    .object({
      nom_complet: z.string().trim().min(1, "Le nom complet est obligatoire.").max(150),
      service: z.string().max(100),
      email: z.string().trim().max(150).refine((v) => v === "" || /^[^\s@]+@[^\s@]+$/.test(v), "Adresse e-mail invalide."),
      telephone: z.string().max(30),
      role: z.enum(["admin", "magasinier", "chef", "employe"]),
      peut_se_connecter: z.boolean(),
      password: z.string(),
    })
    .superRefine((v, ctx) => {
      if (mode !== "compte" || !v.peut_se_connecter) return;
      if (!v.email) ctx.addIssue({ code: "custom", path: ["email"], message: "E-mail obligatoire pour se connecter." });
      if (creation && v.password.length < 8)
        ctx.addIssue({ code: "custom", path: ["password"], message: "8 caractères minimum." });
    });
}

export function UtilisateurForm({ mode, initial, onValider, onAnnuler }: Props) {
  const creation = !initial;
  const schema = construireSchema(mode, creation);
  type Valeurs = z.infer<typeof schema>;
  const {
    register,
    handleSubmit,
    watch,
    formState: { errors, isSubmitting },
  } = useForm<Valeurs>({
    resolver: zodResolver(schema),
    defaultValues: {
      nom_complet: initial?.nom_complet ?? "",
      service: initial?.service ?? "",
      email: initial?.email ?? "",
      telephone: initial?.telephone ?? "",
      role: initial?.role ?? (mode === "compte" ? "magasinier" : "employe"),
      peut_se_connecter: initial?.peut_se_connecter ?? mode === "compte",
      password: "",
    },
  });
  const peutSeConnecter = watch("peut_se_connecter");

  const soumettre = async (v: Valeurs) => {
    const payload: UtilisateurCreatePayload = {
      nom_complet: v.nom_complet.trim(),
      service: v.service.trim() || null,
      email: v.email.trim() || null,
      telephone: v.telephone.trim() || null,
      role: mode === "compte" ? v.role : "employe",
      peut_se_connecter: mode === "compte" ? v.peut_se_connecter : false,
      actif: initial?.actif ?? true,
    };
    if (creation && mode === "compte" && v.password) payload.password = v.password;
    await onValider(payload);
  };

  return (
    <form onSubmit={handleSubmit(soumettre)} className="space-y-4" noValidate>
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <Champ label="Nom complet" requis erreur={errors.nom_complet?.message} className="md:col-span-2">
          <input autoFocus className={`input ${errors.nom_complet ? "input-error" : ""}`} {...register("nom_complet")} />
        </Champ>
        <Champ label="Service">
          <input className="input" list="services-gtv" placeholder="Rédaction, Production, Technique…" {...register("service")} />
          <datalist id="services-gtv">
            <option value="Rédaction" />
            <option value="Production" />
            <option value="Technique" />
            <option value="Magasin" />
          </datalist>
        </Champ>
        <Champ label="Téléphone">
          <input className="input" placeholder="+241 …" {...register("telephone")} />
        </Champ>
        <Champ label="E-mail" requis={mode === "compte" && peutSeConnecter} erreur={errors.email?.message} className="md:col-span-2">
          <input type="email" className={`input ${errors.email ? "input-error" : ""}`} {...register("email")} />
        </Champ>
        {mode === "compte" && (
          <>
            <Champ label="Rôle" requis>
              <select className="input" {...register("role")}>
                {ROLES_COMPTE.map((r) => (
                  <option key={r} value={r}>
                    {LIBELLES_ROLE[r]}
                  </option>
                ))}
              </select>
            </Champ>
            <div className="flex items-end pb-2">
              <label className="flex items-center gap-2 text-sm text-slate-700">
                <input type="checkbox" className="h-4 w-4 rounded border-slate-300" {...register("peut_se_connecter")} />
                Autorisé à se connecter
              </label>
            </div>
            {creation && peutSeConnecter && (
              <Champ label="Mot de passe" requis erreur={errors.password?.message} aide="8 caractères minimum." className="md:col-span-2">
                <input type="password" autoComplete="new-password" className={`input ${errors.password ? "input-error" : ""}`} {...register("password")} />
              </Champ>
            )}
          </>
        )}
      </div>
      <div className="flex justify-end gap-2 pt-2">
        <button type="button" className="btn-secondary" onClick={onAnnuler} disabled={isSubmitting}>
          Annuler
        </button>
        <button type="submit" className="btn-primary" disabled={isSubmitting}>
          {isSubmitting ? "Enregistrement…" : creation ? "Créer" : "Enregistrer"}
        </button>
      </div>
    </form>
  );
}
