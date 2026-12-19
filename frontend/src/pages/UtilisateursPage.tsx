import { useEffect, useState } from "react";
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { KeyRound, Pencil, Plus, Power, Search, Users } from "lucide-react";
import { utilisateursApi } from "@/api/endpoints";
import { messageErreur } from "@/api/client";
import { useAuth } from "@/auth/AuthContext";
import { BadgeActif, BadgeRole } from "@/components/Badges";
import { Champ } from "@/components/Champ";
import { Chargement, EnTetePage, EtatVide, MessageErreur } from "@/components/Feedback";
import { ConfirmDialog, Modal } from "@/components/Modal";
import { Pagination } from "@/components/Pagination";
import { useToast } from "@/components/Toast";
import { UtilisateurForm } from "@/components/UtilisateurForm";
import { useDebounce } from "@/lib/useDebounce";
import type { Utilisateur, UtilisateurCreatePayload } from "@/types";

type Onglet = "comptes" | "emprunteurs";

export function UtilisateursPage() {
  const { estAdmin, user: moi } = useAuth();
  const toast = useToast();
  const queryClient = useQueryClient();
  const [onglet, setOnglet] = useState<Onglet>(estAdmin ? "comptes" : "emprunteurs");
  const [saisie, setSaisie] = useState("");
  const q = useDebounce(saisie, 300);
  const [page, setPage] = useState(1);
  const [formulaire, setFormulaire] = useState<{ ouvert: boolean; cible?: Utilisateur }>({ ouvert: false });
  const [cibleMdp, setCibleMdp] = useState<Utilisateur | null>(null);
  const [nouveauMdp, setNouveauMdp] = useState("");
  const [cibleStatut, setCibleStatut] = useState<Utilisateur | null>(null);

  useEffect(() => setPage(1), [q, onglet]);

  const { data, isLoading, error } = useQuery({
    queryKey: ["utilisateurs", onglet, q, page],
    queryFn: () => utilisateursApi.lister({ compte: onglet === "comptes", q, page, page_size: 20 }),
    placeholderData: keepPreviousData,
  });

  const invalider = () => queryClient.invalidateQueries({ queryKey: ["utilisateurs"] });

  const enregistrer = async (payload: UtilisateurCreatePayload) => {
    try {
      if (formulaire.cible) {
        const { password: _ignore, ...maj } = payload;
        void _ignore;
        await utilisateursApi.modifier(formulaire.cible.id, maj);
        toast.succes("Modifications enregistrées.");
      } else {
        await utilisateursApi.creer(payload);
        toast.succes(onglet === "comptes" ? "Compte créé." : "Emprunteur ajouté.");
      }
      await invalider();
      setFormulaire({ ouvert: false });
    } catch (e) {
      toast.erreur(messageErreur(e));
    }
  };

  const changerMdp = useMutation({
    mutationFn: () => utilisateursApi.changerMotDePasse(cibleMdp?.id ?? 0, nouveauMdp),
    onSuccess: () => {
      toast.succes("Mot de passe modifié.");
      setCibleMdp(null);
      setNouveauMdp("");
    },
    onError: (e) => toast.erreur(messageErreur(e)),
  });

  const basculerStatut = useMutation({
    mutationFn: (u: Utilisateur) => utilisateursApi.modifier(u.id, { actif: !u.actif }),
    onSuccess: async (u) => {
      toast.succes(u.actif ? "Réactivé." : "Désactivé.");
      setCibleStatut(null);
      await invalider();
    },
    onError: (e) => {
      toast.erreur(messageErreur(e));
      setCibleStatut(null);
    },
  });

  const onglets: { id: Onglet; libelle: string }[] = [
    ...(estAdmin ? [{ id: "comptes" as const, libelle: "Comptes" }] : []),
    { id: "emprunteurs", libelle: "Emprunteurs" },
  ];

  return (
    <div>
      <EnTetePage
        titre="Utilisateurs"
        sousTitre={onglet === "comptes" ? "Personnes autorisées à utiliser l'application." : "Personnel qui emprunte du matériel (sans accès)."}
        actions={
          <button type="button" className="btn-primary" onClick={() => setFormulaire({ ouvert: true })}>
            <Plus className="h-4 w-4" /> {onglet === "comptes" ? "Nouveau compte" : "Nouvel emprunteur"}
          </button>
        }
      />

      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div className="inline-flex rounded-lg border border-slate-200 bg-white p-1">
          {onglets.map((o) => (
            <button
              key={o.id}
              type="button"
              onClick={() => setOnglet(o.id)}
              className={`rounded-md px-4 py-1.5 text-sm font-medium ${
                onglet === o.id ? "bg-brand-700 text-white" : "text-slate-600 hover:bg-slate-100"
              }`}
            >
              {o.libelle}
            </button>
          ))}
        </div>
        <div className="relative w-80">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input className="input pl-9" placeholder="Rechercher (nom, service, e-mail…)" value={saisie} onChange={(e) => setSaisie(e.target.value)} />
        </div>
      </div>

      {error && <MessageErreur message={messageErreur(error)} />}

      <div className="card overflow-hidden">
        {isLoading ? (
          <Chargement />
        ) : !data || data.items.length === 0 ? (
          <EtatVide icone={<Users className="h-10 w-10" />} titre="Aucun résultat" description={q ? "Modifiez la recherche." : undefined} />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="table-base">
                <thead>
                  <tr>
                    <th>Nom</th>
                    <th>Service</th>
                    {onglet === "comptes" ? <th>E-mail</th> : <th>Téléphone</th>}
                    {onglet === "comptes" && <th>Rôle</th>}
                    {onglet === "comptes" && <th>Connexion</th>}
                    <th>Statut</th>
                    <th />
                  </tr>
                </thead>
                <tbody>
                  {data.items.map((u) => (
                    <tr key={u.id} className={!u.actif ? "opacity-60" : undefined}>
                      <td className="font-medium text-slate-800">{u.nom_complet}</td>
                      <td>{u.service ?? "—"}</td>
                      {onglet === "comptes" ? <td>{u.email ?? "—"}</td> : <td>{u.telephone ?? "—"}</td>}
                      {onglet === "comptes" && (
                        <td>
                          <BadgeRole role={u.role} />
                        </td>
                      )}
                      {onglet === "comptes" && <td>{u.peut_se_connecter ? "Autorisée" : "Bloquée"}</td>}
                      <td>
                        <BadgeActif actif={u.actif} />
                      </td>
                      <td className="text-right">
                        <div className="inline-flex gap-1">
                          <button type="button" className="btn-ghost btn-sm" title="Modifier" onClick={() => setFormulaire({ ouvert: true, cible: u })}>
                            <Pencil className="h-4 w-4" />
                          </button>
                          {estAdmin && onglet === "comptes" && (
                            <button type="button" className="btn-ghost btn-sm" title="Changer le mot de passe" onClick={() => setCibleMdp(u)}>
                              <KeyRound className="h-4 w-4" />
                            </button>
                          )}
                          {u.id !== moi?.id && (
                            <button
                              type="button"
                              className={`btn-ghost btn-sm ${u.actif ? "text-red-600" : "text-emerald-600"}`}
                              title={u.actif ? "Désactiver" : "Réactiver"}
                              onClick={() => setCibleStatut(u)}
                            >
                              <Power className="h-4 w-4" />
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <Pagination page={data.page} pageSize={data.page_size} total={data.total} onPage={setPage} />
          </>
        )}
      </div>

      <Modal
        ouvert={formulaire.ouvert}
        titre={
          formulaire.cible
            ? `Modifier ${formulaire.cible.nom_complet}`
            : onglet === "comptes"
              ? "Nouveau compte"
              : "Nouvel emprunteur"
        }
        onFermer={() => setFormulaire({ ouvert: false })}
      >
        {formulaire.ouvert && (
          <UtilisateurForm
            key={formulaire.cible?.id ?? "nouveau"}
            mode={onglet === "comptes" ? "compte" : "emprunteur"}
            initial={formulaire.cible}
            onValider={enregistrer}
            onAnnuler={() => setFormulaire({ ouvert: false })}
          />
        )}
      </Modal>

      <Modal
        ouvert={cibleMdp !== null}
        titre={`Mot de passe de ${cibleMdp?.nom_complet ?? ""}`}
        onFermer={() => {
          setCibleMdp(null);
          setNouveauMdp("");
        }}
        largeur="sm"
        pied={
          <>
            <button type="button" className="btn-secondary" onClick={() => setCibleMdp(null)}>
              Annuler
            </button>
            <button
              type="button"
              className="btn-primary"
              disabled={nouveauMdp.length < 8 || changerMdp.isPending}
              onClick={() => changerMdp.mutate()}
            >
              Enregistrer
            </button>
          </>
        }
      >
        <Champ label="Nouveau mot de passe" requis aide="8 caractères minimum.">
          <input type="password" autoFocus autoComplete="new-password" className="input" value={nouveauMdp} onChange={(e) => setNouveauMdp(e.target.value)} />
        </Champ>
      </Modal>

      <ConfirmDialog
        ouvert={cibleStatut !== null}
        titre={cibleStatut?.actif ? "Désactiver ?" : "Réactiver ?"}
        danger={cibleStatut?.actif ?? false}
        enCours={basculerStatut.isPending}
        libelleConfirmer={cibleStatut?.actif ? "Désactiver" : "Réactiver"}
        message={
          cibleStatut?.actif
            ? `${cibleStatut.nom_complet} ne pourra plus emprunter de matériel${cibleStatut.peut_se_connecter ? " ni se connecter" : ""}. L'historique est conservé.`
            : `${cibleStatut?.nom_complet ?? ""} sera de nouveau actif.`
        }
        onAnnuler={() => setCibleStatut(null)}
        onConfirmer={() => cibleStatut && basculerStatut.mutate(cibleStatut)}
      />
    </div>
  );
}
