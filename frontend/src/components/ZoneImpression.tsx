import type { ReactNode } from "react";
import { createPortal } from "react-dom";

/** Règles @page courantes. */
export const PAGE_A4 = "@page { size: A4 portrait; margin: 12mm; }";
export const PAGE_A4_SANS_MARGE = "@page { size: A4 portrait; margin: 0; }";

interface Props {
  /** Règle CSS @page (format et marges du papier). */
  page: string;
  children: ReactNode;
}

/**
 * Contenu imprimé par window.print() : rendu hors de #root (caché à l'écran, seul visible à l'impression).
 * Un seul composant ZoneImpression doit être monté à la fois.
 */
export function ZoneImpression({ page, children }: Props) {
  return createPortal(
    <div id="zone-impression">
      <style>{page}</style>
      {children}
    </div>,
    document.body,
  );
}
