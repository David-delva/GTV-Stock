import { useEffect, useState } from "react";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { History, Search } from "lucide-react";
import { journalApi, type FiltresJournal } from "@/api/endpoints";
import { messageErreur } from "@/api/client";
import { Chargement, EnTetePage, EtatVide, MessageErreur } from "@/components/Feedback";
import { Modal } from "@/components/Modal";
import { Pagination } from "@/components/Pagination";
import { formatDateHeure } from "@/lib/format";
import { useDebounce } from "@/lib/useDebounce";
import type { EntreeJournal } from "@/types";

const LIBELLES_CHAMPS: Record<string, string> = {
  reference: "Référence",
  designation: "Désignation",
  categorie_id: "Catégorie (n°)",
  code_barre: "Code-barre",
  etat: "État",
  date_achat: "Date d'achat",
  valeur_achat: "Valeur d'achat",
  notes: "Notes",
  emprunteur: "Emprunteur",
  motif: "Motif",
  retour_prevu: "Retour prévu",
  etat_retour: "État au retour",
  nouvel_etat: "Nouvel état",
  saisie: "Saisie",
  date_sortie: "Date de sortie",
  nom: "Nom",
  role: "Rôle",
  connexion: "Accès à l'application",
  email: "E-mail",
  fichier: "Fichier",
  prefixe: "Préfixe",
  description: "Description",
  type: "Type",
  taille: "Taille (octets)",
  photos: "Photos",
  sauvegarde_de_securite: "Sauvegarde de sécurité",
  duree: "Durée",
  remarque: "Remarque",
  nb_materiels: "Matériels",
  nb_attendus: "Attendus",
  nb_presents: "Présents",
  nb_manquants: "Manquants",
  nb_en_pret: "En prêt",
  nb_ecarts: "Écarts",
  actif: "Actif",
  peut_se_connecter: "Accès à l'application",
  service: "Service",
  telephone: "Téléphone",
};

const STYLES_ACTION: Record<string, string> = {
  CONNEXION_ECHEC: "bg-orange-100 text-orange-800",
  COMPTE_BLOQUE: "bg-red-100 text-red-800",
  RESTAURATION: "bg-red-100 text-red-800",
  MATERIEL_SUPPRIME: "bg-red-100 text-red-800",
  CATEGORIE_SUPPRIMEE: "bg-red-100 text-red-800",
  SORTIE: "bg-amber-100 text-amber-800",
  RETOUR: "bg-emerald-100 text-emerald-800",
};

function valeurTexte(v: unknown): string {
  if (v === null || v === undefined) return "—";
  if (typeof v === "boolean") return v ? "oui" : "non";
  return String(v);
}

const LIBELLES_ENTITE: Record<string, string> = {
  materiel: "Matériel n°",
  mouvement: "Bon n°",
  utilisateur: "Utilisateur n°",
  categorie: "Catégorie n°",
  sauvegarde: "Sauvegarde",
  inventaire: "Inventaire",
};

function libelleElement(e: EntreeJournal): string {
  if (!e.entite) return "—";
  return `${LIBELLES_ENTITE[e.entite] ?? e.entite} ${e.entite_id ?? ""}`.trim();
}

function resume(e: EntreeJournal): string {
  if (!e.details) return e.entite === "sauvegarde" || e.entite === "inventaire" ? libelleElement(e) : "";
  return Object.entries(e.details)
    .map(([k, v]) => `${LIBELLES_CHAMPS[k] ?? k} : ${valeurTexte(v)}`)
    .join(" · ");
}

export function JournalPage() {
  const [dateDebut, setDateDebut] = useState("");
  const [dateFin, setDateFin] = useState("");
  const [action, setAction] = useState("");
  const [recherche, setRecherche] = useState("");
  const q = useDebounce(recherche, 300);
  const [page, setPage] = useState(1);
  const [selection, setSelection] = useState<EntreeJournal | null>(null);

  useEffect(() => setPage(1), [dateDebut, dateFin, action, q]);

  const filtres: FiltresJournal = {
    date_debut: dateDebut || undefined,
    date_fin: dateFin || undefined,
    action: action || undefined,
    q: q || undefined,
    page,
    page_size: 50,
  };
  const { data, isLoading, error } = useQuery({
    queryKey: ["journal", filtres],
    queryFn: () => journalApi.lister(filtres),
    placeholderData: keepPreviousData,
  });
  const { data: actions } = useQuery({ queryKey: ["journal-actions"], queryFn: journalApi.actions, staleTime: Infinity });

  const filtresActifs = dateDebut !== "" || dateFin !== "" || action !== "" || recherche !== "";

  return (
    <div>
      <EnTetePage
        titre="Journal d'activité"
        sousTitre="Traçabilité des opérations : qui a fait quoi, et quand."
      />

      <div className="card mb-4 flex flex-wrap items-end gap-3 p-4">
        <div className="relative min-w-[16rem] flex-1">
          <label className="label">Recherche</label>
          <Search className="pointer-events-none absolute left-3 top-[2.1rem] h-4 w-4 text-slate-400" />
          <input
            className="input pl-9"
            placeholder="Référence, nom, e-mail…"
            value={recherche}
            onChange={(e) => setRecherche(e.target.value)}
          />
        </div>
        <div>
          <label className="label">Action</label>
          <select className="input w-56" value={action} onChange={(e) => setAction(e.target.value)}>
            <option value="">Toutes</option>
            {(actions ?? []).map((a) => (
              <option key={a.code} value={a.code}>
                {a.libelle}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="label">Du</label>
          <input type="date" className="input w-44" value={dateDebut} onChange={(e) => setDateDebut(e.target.value)} />
        </div>
        <div>
          <label className="label">Au</label>
          <input type="date" className="input w-44" value={dateFin} onChange={(e) => setDateFin(e.target.value)} />
        </div>
        {filtresActifs && (
          <button
            type="button"
            className="btn-ghost"
            onClick={() => {
              setDateDebut("");
              setDateFin("");
              setAction("");
              setRecherche("");
            }}
          >
            Réinitialiser
          </button>
        )}
      </div>

      {error && <MessageErreur message={messageErreur(error)} />}

      <div className="card overflow-hidden">
        {isLoading ? (
          <Chargement />
        ) : !data || data.items.length === 0 ? (
          <EtatVide icone={<History className="h-10 w-10" />} titre="Aucune entrée" description="Aucune opération pour ces critères." />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="table-base">
                <thead>
                  <tr>
                    <th>Date</th>
                    <th>Utilisateur</th>
                    <th>Action</th>
                    <th>Détails</th>
                  </tr>
                </thead>
                <tbody>
                  {data.items.map((e) => (
                    <tr key={e.id} className="cursor-pointer hover:bg-slate-50" onClick={() => setSelection(e)}>
                      <td>{formatDateHeure(e.date)}</td>
                      <td>{e.utilisateur_nom ?? "—"}</td>
                      <td>
                        <span
                          className={`inline-flex rounded-full px-2 py-0.5 text-xs font-medium ${
                            STYLES_ACTION[e.action] ?? "bg-slate-100 text-slate-700"
                          }`}
                        >
                          {e.libelle}
                        </span>
                      </td>
                      <td className="max-w-[560px] truncate text-slate-500" title={resume(e)}>
                        {resume(e)}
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

      <Modal ouvert={selection !== null} titre={selection?.libelle ?? ""} onFermer={() => setSelection(null)} largeur="md">
        {selection && (
          <dl className="divide-y divide-slate-100 text-sm">
            <div className="flex justify-between gap-4 py-2">
              <dt className="text-slate-500">Date</dt>
              <dd className="font-medium">{formatDateHeure(selection.date)}</dd>
            </div>
            <div className="flex justify-between gap-4 py-2">
              <dt className="text-slate-500">Utilisateur</dt>
              <dd className="font-medium">{selection.utilisateur_nom ?? "—"}</dd>
            </div>
            {selection.entite && (
              <div className="flex justify-between gap-4 py-2">
                <dt className="text-slate-500">Élément</dt>
                <dd className="font-medium">{libelleElement(selection)}</dd>
              </div>
            )}
            {Object.entries(selection.details ?? {}).map(([k, v]) => (
              <div key={k} className="flex justify-between gap-4 py-2">
                <dt className="text-slate-500">{LIBELLES_CHAMPS[k] ?? k}</dt>
                <dd className="text-right font-medium">{valeurTexte(v)}</dd>
              </div>
            ))}
          </dl>
        )}
      </Modal>
    </div>
  );
}
