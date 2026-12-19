import { useEffect, useRef } from "react";

const EVENEMENTS = ["mousemove", "mousedown", "keydown", "wheel", "touchstart", "scroll"] as const;
const VERIFICATION_MS = 15000;

/** Appelle `surExpiration` après `delaiMs` sans activité clavier / souris (poste partagé). */
export function useDeconnexionInactivite(actif: boolean, delaiMs: number, surExpiration: () => void): void {
  const derniere = useRef(Date.now());
  const rappel = useRef(surExpiration);
  rappel.current = surExpiration;

  useEffect(() => {
    if (!actif) return;
    derniere.current = Date.now();
    const activite = () => {
      derniere.current = Date.now();
    };
    for (const e of EVENEMENTS) window.addEventListener(e, activite, { passive: true });
    const minuterie = window.setInterval(() => {
      if (Date.now() - derniere.current >= delaiMs) rappel.current();
    }, VERIFICATION_MS);
    return () => {
      for (const e of EVENEMENTS) window.removeEventListener(e, activite);
      window.clearInterval(minuterie);
    };
  }, [actif, delaiMs]);
}
