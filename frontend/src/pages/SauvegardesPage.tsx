import { useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { AlertTriangle, DatabaseBackup, Download, FileUp, RotateCcw, Save, Trash2 } from "lucide-react";
import { sauvegardesApi } from "@/api/endpoints";
import { messageErreur } from "@/api/client";
import { useAuth } from "@/auth/AuthContext";
import { Chargement, EnTetePage, EtatVide, MessageErreur } from "@/components/Feedback";
import { ConfirmDialog, Modal } from "@/components/Modal";
import { useToast } from "@/components/Toast";
import { formatDateHeure, formatTaille } from "@/lib/format";
import { telecharger } from "@/lib/telecharger";
import type { Sauvegarde } from "@/types";

const MOT_CONFIRMATION = "RESTAURER";

type Cible = { type: "sauvegarde"; sauvegarde: Sauvegarde } | { type: "fichier"; fichier: File };

function libelleType(s: Sauvegarde): string {
  if (s.automatique) return "Automatique";
  if (s.nom.includes("_securite")) return "Avant restauration";
  return "Manuelle";
}

export function SauvegardesPage() {
  const toast = useToast();
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const { logout } = useAuth();
  const fichierRef = useRef<HTMLInputElement>(null);
  const [cible, setCible] = useState<Cible | null>(null);
  const [saisie, setSaisie] = useState("");
  const [aSupprimer, setASupprimer] = useState<Sauvegarde | null>(null);

  const { data, isLoading, error } = useQuery({ queryKey: ["sauvegardes"], queryFn: sauvegardesApi.lister });

  const creer = useMutation({
    mutationFn: sauvegardesApi.creer,
    onSuccess: async (s) => {
      await queryClient.invalidateQueries({ queryKey: ["sauvegardes"] });
      toast.succes(`Sauvegarde créée (${formatTaille(s.taille)}).`);
    },
    onError: (e) => toast.erreur(messageErreur(e)),
  });

  const supprimer = useMutation({
    mutationFn: (nom: string) => sauvegardesApi.supprimer(nom),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["sauvegardes"] });
      toast.succes("Sauvegarde supprimée.");
      setASupprimer(null);
    },
    onError: (e) => {
      toast.erreur(messageErreur(e));
      setASupprimer(null);
    },
  });

  const restaurer = useMutation({
    mutationFn: async (c: Cible) => {
      if (c.type === "sauvegarde") await sauvegardesApi.restaurer(c.sauvegarde.nom);
      else await sauvegardesApi.restaurerFichier(c.fichier);
    },
    onSuccess: () => {
      // Toutes les sessions sont invalidées côté serveur : reconnexion obligatoire.
      logout("restauration");
      navigate("/login", { replace: true });
    },
    onError: (e) => toast.erreur(messageErreur(e)),
  });

  const exporter = async (s: Sauvegarde) => {
    try {
      await telecharger(`/sauvegardes/${encodeURIComponent(s.nom)}`, {}, s.nom);
    } catch (e) {
      toast.erreur(messageErreur(e));
    }
  };

  const fermerRestauration = () => {
    if (restaurer.isPending) return;
    setCible(null);
    setSaisie("");
  };

  return (
    <div>
      <EnTetePage
        titre="Sauvegardes"
        sousTitre="Base de données et photos. Une sauvegarde automatique est faite chaque jour (30 conservées)."
        actions={
          <>
            <input
              ref={fichierRef}
              type="file"
              accept=".zip,application/zip"
              className="hidden"
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f) setCible({ type: "fichier", fichier: f });
                e.target.value = "";
              }}
            />
            <button type="button" className="btn-secondary" onClick={() => fichierRef.current?.click()}>
              <FileUp className="h-4 w-4" /> Restaurer depuis un fichier
            </button>
            <button type="button" className="btn-primary" onClick={() => creer.mutate()} disabled={creer.isPending}>
              <Save className="h-4 w-4" /> {creer.isPending ? "Sauvegarde…" : "Sauvegarder maintenant"}
            </button>
          </>
        }
      />

      <div className="mb-4 rounded-xl border border-brand-100 bg-brand-50 p-4 text-sm text-brand-900">
        <strong>Conseil :</strong> exportez régulièrement une sauvegarde sur une clé USB ou un disque réseau
        (bouton <Download className="inline h-3.5 w-3.5" />) : une sauvegarde restée sur ce poste ne protège pas
        contre une panne du disque.
      </div>

      {error && <MessageErreur message={messageErreur(error)} />}

      <div className="card overflow-hidden">
        {isLoading ? (
          <Chargement />
        ) : !data || data.length === 0 ? (
          <EtatVide
            icone={<DatabaseBackup className="h-10 w-10" />}
            titre="Aucune sauvegarde"
            description="La première sauvegarde automatique est faite peu après le démarrage de l'application."
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="table-base">
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Type</th>
                  <th>Matériels</th>
                  <th>Taille</th>
                  <th>Version</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {data.map((s) => (
                  <tr key={s.nom}>
                    <td>
                      <div className="font-medium">{formatDateHeure(s.date)}</div>
                      <div className="text-xs text-slate-400">{s.nom}</div>
                    </td>
                    <td>{libelleType(s)}</td>
                    <td>{s.nb_materiels ?? "—"}</td>
                    <td>{formatTaille(s.taille)}</td>
                    <td>{s.version ?? "—"}</td>
                    <td className="text-right">
                      <div className="flex justify-end gap-1.5">
                        <button type="button" className="btn-secondary btn-sm" onClick={() => exporter(s)} title="Exporter">
                          <Download className="h-3.5 w-3.5" /> Exporter
                        </button>
                        <button
                          type="button"
                          className="btn-secondary btn-sm"
                          onClick={() => setCible({ type: "sauvegarde", sauvegarde: s })}
                        >
                          <RotateCcw className="h-3.5 w-3.5" /> Restaurer
                        </button>
                        <button
                          type="button"
                          className="btn-ghost btn-sm text-red-600"
                          onClick={() => setASupprimer(s)}
                          aria-label="Supprimer"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <Modal
        ouvert={cible !== null}
        titre="Restaurer les données ?"
        onFermer={fermerRestauration}
        largeur="sm"
        pied={
          <>
            <button type="button" className="btn-secondary" onClick={fermerRestauration} disabled={restaurer.isPending}>
              Annuler
            </button>
            <button
              type="button"
              className="btn-danger"
              disabled={saisie.trim().toUpperCase() !== MOT_CONFIRMATION || restaurer.isPending || cible === null}
              onClick={() => cible && restaurer.mutate(cible)}
            >
              {restaurer.isPending ? "Restauration…" : "Restaurer"}
            </button>
          </>
        }
      >
        {cible && (
          <div className="space-y-3 text-sm text-slate-700">
            <div className="flex gap-3">
              <AlertTriangle className="h-6 w-6 shrink-0 text-red-500" />
              <p>
                Toutes les données actuelles (matériel, mouvements, comptes, photos) seront remplacées par celles de{" "}
                <strong>
                  {cible.type === "sauvegarde"
                    ? `la sauvegarde du ${formatDateHeure(cible.sauvegarde.date)}`
                    : `« ${cible.fichier.name} »`}
                </strong>
                .
              </p>
            </div>
            <p>
              Une sauvegarde de l'état actuel est faite automatiquement avant la restauration. Tous les utilisateurs
              devront se reconnecter.
            </p>
            <label className="label" htmlFor="confirmation-restauration">
              Tapez <strong>{MOT_CONFIRMATION}</strong> pour confirmer
            </label>
            <input
              id="confirmation-restauration"
              className="input"
              autoFocus
              value={saisie}
              onChange={(e) => setSaisie(e.target.value)}
              disabled={restaurer.isPending}
            />
          </div>
        )}
      </Modal>

      <ConfirmDialog
        ouvert={aSupprimer !== null}
        titre="Supprimer cette sauvegarde ?"
        danger
        libelleConfirmer="Supprimer"
        enCours={supprimer.isPending}
        message={aSupprimer ? `La sauvegarde du ${formatDateHeure(aSupprimer.date)} sera définitivement supprimée.` : ""}
        onAnnuler={() => setASupprimer(null)}
        onConfirmer={() => aSupprimer && supprimer.mutate(aSupprimer.nom)}
      />
    </div>
  );
}
