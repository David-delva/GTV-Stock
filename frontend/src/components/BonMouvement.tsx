import type { ReactNode } from "react";
import { Printer } from "lucide-react";
import { CodeBarre } from "@/components/CodeBarre";
import { Modal } from "@/components/Modal";
import { PAGE_A4, ZoneImpression } from "@/components/ZoneImpression";
import { formatDateHeure, libelleEtatRetour, libelleEtatSortie } from "@/lib/format";
import type { Mouvement } from "@/types";

export function numeroBon(m: Mouvement): string {
  return `S-${String(m.id).padStart(6, "0")}`;
}

function Ligne({ label, children }: { label: string; children: ReactNode }) {
  return (
    <tr>
      <th className="w-[45mm] border border-slate-400 bg-slate-100 px-2 py-1.5 text-left font-semibold">{label}</th>
      <td className="border border-slate-400 px-2 py-1.5">{children}</td>
    </tr>
  );
}

function Signature({ titre, nom }: { titre: string; nom?: string | null }) {
  return (
    <div className="flex-1 border border-slate-400 p-2">
      <div className="text-[9pt] font-semibold uppercase tracking-wide">{titre}</div>
      <div className="text-[9pt] text-slate-600">{nom ?? "Nom : ........................................"}</div>
      <div className="mt-[16mm] border-t border-dashed border-slate-400 pt-1 text-[8pt] text-slate-500">
        Date et signature
      </div>
    </div>
  );
}

/** Bon de sortie (et de retour si le prêt est clôturé), format A4, à signer par les deux parties. */
export function BonMouvement({ mouvement: m }: { mouvement: Mouvement }) {
  const rendu = m.date_retour_effective !== null;
  return (
    <div className="mx-auto w-[186mm] bg-white font-sans text-[10pt] leading-snug text-black">
      <header className="flex items-start justify-between border-b-2 border-black pb-3">
        <div className="flex items-center gap-3">
          <div className="flex h-[16mm] w-[16mm] items-center justify-center rounded-md bg-[#152b5c] text-[13pt] font-black text-white">
            GTV
          </div>
          <div>
            <div className="text-[13pt] font-bold">Gabon Télévision</div>
            <div className="text-[9pt] text-slate-600">Service magasin — GTV Stock</div>
          </div>
        </div>
        <div className="text-right">
          <div className="text-[15pt] font-bold uppercase">{rendu ? "Bon de sortie et de retour" : "Bon de sortie"}</div>
          <div className="text-[11pt] font-semibold">N° {numeroBon(m)}</div>
          <div className="text-[9pt] text-slate-600">Édité le {formatDateHeure(new Date().toISOString())}</div>
        </div>
      </header>

      <section className="mt-5">
        <h2 className="mb-1.5 text-[11pt] font-bold uppercase">Matériel</h2>
        <div className="flex gap-4">
          <table className="flex-1 border-collapse">
            <tbody>
              <Ligne label="Référence">{m.materiel_reference}</Ligne>
              <Ligne label="Désignation">{m.materiel_designation}</Ligne>
              <Ligne label="État à la sortie">{libelleEtatSortie(m.etat_sortie)}</Ligne>
            </tbody>
          </table>
          {m.materiel_code_barre && (
            <div className="w-[48mm] shrink-0 self-center">
              <CodeBarre valeur={m.materiel_code_barre} className="h-[20mm] w-full" hauteur={50} taillePolice={14} />
            </div>
          )}
        </div>
      </section>

      <section className="mt-5">
        <h2 className="mb-1.5 text-[11pt] font-bold uppercase">Emprunteur et prêt</h2>
        <table className="w-full border-collapse">
          <tbody>
            <Ligne label="Emprunteur">{m.utilisateur_nom}</Ligne>
            <Ligne label="Service">{m.utilisateur_service ?? "—"}</Ligne>
            <Ligne label="Téléphone">{m.utilisateur_telephone ?? "—"}</Ligne>
            <Ligne label="Motif">{m.motif ?? "—"}</Ligne>
            <Ligne label="Date de sortie">{formatDateHeure(m.date_mouvement)}</Ligne>
            <Ligne label="Retour prévu le">
              <strong>{formatDateHeure(m.date_retour_prevue)}</strong>
            </Ligne>
            <Ligne label="Sortie validée par">{m.valide_par ?? "—"}</Ligne>
            {m.remarque && !rendu && <Ligne label="Remarque">{m.remarque}</Ligne>}
          </tbody>
        </table>
      </section>

      <p className="mt-4 text-[9pt] text-slate-700">
        L'emprunteur reconnaît avoir reçu le matériel ci-dessus dans l'état indiqué et s'engage à le restituer au
        magasin à la date prévue, dans le même état. Toute perte, panne ou détérioration doit être signalée sans délai
        au service magasin.
      </p>

      <div className="mt-4 flex gap-4">
        <Signature titre="Le magasinier" nom={m.valide_par} />
        <Signature titre="L'emprunteur" nom={m.utilisateur_nom} />
      </div>

      <section className="mt-6 border-t-2 border-dashed border-slate-400 pt-4">
        <h2 className="mb-1.5 text-[11pt] font-bold uppercase">Retour du matériel</h2>
        {rendu ? (
          <table className="w-full border-collapse">
            <tbody>
              <Ligne label="Rendu le">{formatDateHeure(m.date_retour_effective)}</Ligne>
              <Ligne label="État au retour">{libelleEtatRetour(m.etat_retour)}</Ligne>
              <Ligne label="Remarque">{m.remarque ?? "—"}</Ligne>
            </tbody>
          </table>
        ) : (
          <table className="w-full border-collapse">
            <tbody>
              <Ligne label="Rendu le">&nbsp;</Ligne>
              <Ligne label="État au retour">☐ Bon état &nbsp;&nbsp; ☐ Endommagé &nbsp;&nbsp; ☐ En panne</Ligne>
              <Ligne label="Remarque">&nbsp;</Ligne>
            </tbody>
          </table>
        )}
        <div className="mt-4 flex gap-4">
          <Signature titre="Reçu par (magasin)" />
          <Signature titre="Rendu par" nom={m.utilisateur_nom} />
        </div>
      </section>
    </div>
  );
}

interface ImpressionProps {
  mouvement: Mouvement | null;
  onFermer: () => void;
}

/** Aperçu et impression du bon (A4). Le PDF s'obtient avec l'imprimante « Microsoft Print to PDF ». */
export function ImpressionBon({ mouvement, onFermer }: ImpressionProps) {
  return (
    <>
      <Modal
        ouvert={mouvement !== null}
        titre={mouvement ? `Bon n° ${numeroBon(mouvement)}` : "Bon"}
        onFermer={onFermer}
        largeur="lg"
        pied={
          <>
            <button type="button" className="btn-secondary" onClick={onFermer}>
              Fermer
            </button>
            <button type="button" className="btn-primary" onClick={() => window.print()}>
              <Printer className="h-4 w-4" /> Imprimer
            </button>
          </>
        }
      >
        {mouvement && (
          <div className="space-y-3">
            <div className="overflow-hidden rounded-lg bg-slate-100 p-4">
              {/* Boîte aux dimensions réduites (186 mm × 0,62) pour centrer l'aperçu */}
              <div className="mx-auto" style={{ width: "115.3mm", height: "170mm" }}>
                <div className="w-[186mm] origin-top-left scale-[0.62] bg-white p-[6mm] shadow-md">
                  <BonMouvement mouvement={mouvement} />
                </div>
              </div>
            </div>
            <p className="text-xs text-slate-500">
              Pour obtenir un PDF, choisissez l'imprimante « Microsoft Print to PDF ». Désactivez les en-têtes et pieds
              de page.
            </p>
          </div>
        )}
      </Modal>
      {mouvement && (
        <ZoneImpression page={PAGE_A4}>
          <BonMouvement mouvement={mouvement} />
        </ZoneImpression>
      )}
    </>
  );
}
