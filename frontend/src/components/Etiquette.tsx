import type { CSSProperties } from "react";
import { CodeBarre } from "@/components/CodeBarre";
import type { Materiel } from "@/types";

export type FormatEtiquette = "50x30" | "a4";

export const FORMATS_ETIQUETTE: Record<FormatEtiquette, { libelle: string; largeur: number; hauteur: number }> = {
  "50x30": { libelle: "Étiquette 50 × 30 mm (imprimante d'étiquettes)", largeur: 50, hauteur: 30 },
  a4: { libelle: "Planche A4 : 24 étiquettes 70 × 37 mm", largeur: 70, hauteur: 37 },
};

/** Étiquette d'identification à coller sur le matériel (dimensions en millimètres). */
export function Etiquette({ materiel, format, style }: { materiel: Materiel; format: FormatEtiquette; style?: CSSProperties }) {
  const { largeur, hauteur } = FORMATS_ETIQUETTE[format];
  const petit = format === "50x30";
  return (
    <div
      style={{
        width: `${largeur}mm`,
        height: `${hauteur}mm`,
        padding: petit ? "1.5mm 2mm" : "2.5mm 3mm",
        boxSizing: "border-box",
        display: "flex",
        flexDirection: "column",
        overflow: "hidden",
        background: "#fff",
        color: "#000",
        fontFamily: '"Segoe UI", Arial, sans-serif',
        ...style,
      }}
    >
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", lineHeight: 1.1 }}>
        <span style={{ fontSize: petit ? "8pt" : "10pt", fontWeight: 800 }}>{materiel.reference}</span>
        <span style={{ fontSize: petit ? "5pt" : "6pt", fontWeight: 700, letterSpacing: "0.3pt" }}>GABON TÉLÉVISION</span>
      </div>
      <div
        style={{
          fontSize: petit ? "6pt" : "7pt",
          lineHeight: 1.15,
          whiteSpace: "nowrap",
          overflow: "hidden",
          textOverflow: "ellipsis",
          marginTop: "0.3mm",
        }}
      >
        {materiel.designation}
      </div>
      <div style={{ flex: 1, minHeight: 0, marginTop: "0.8mm", display: "flex" }}>
        {materiel.code_barre ? (
          <CodeBarre valeur={materiel.code_barre} className="h-full w-full" />
        ) : (
          <div style={{ margin: "auto", fontSize: "6pt" }}>Aucun code-barre</div>
        )}
      </div>
    </div>
  );
}
