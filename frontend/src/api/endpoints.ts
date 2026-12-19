import { api } from "./client";
import type {
  ActionJournal,
  APropos,
  Categorie,
  EntreeJournal,
  EtatConstate,
  InventaireDetail,
  InventaireResume,
  Sauvegarde,
  ScanInventaire,
  CategoriePayload,
  Dashboard,
  ImageMateriel,
  EtatMateriel,
  Materiel,
  MaterielDetail,
  MaterielPayload,
  Mouvement,
  Page,
  Rapport,
  RetourPayload,
  Role,
  SortiePayload,
  TokenOut,
  Utilisateur,
  UtilisateurCreatePayload,
  UtilisateurUpdatePayload,
} from "@/types";

export type Params = Record<string, string | number | boolean | undefined | null>;

export function nettoyer(params: Params): Params {
  const resultat: Params = {};
  for (const [cle, valeur] of Object.entries(params)) {
    if (valeur !== undefined && valeur !== null && valeur !== "") resultat[cle] = valeur;
  }
  return resultat;
}

// ---- Auth ----
export const authApi = {
  login: async (email: string, password: string) =>
    (await api.post<TokenOut>("/auth/login", { email, password })).data,
  me: async () => (await api.get<Utilisateur>("/auth/me")).data,
  changerMonMotDePasse: async (ancien: string, nouveau: string) =>
    (
      await api.put<Utilisateur>("/auth/mot-de-passe", {
        ancien_mot_de_passe: ancien,
        nouveau_mot_de_passe: nouveau,
      })
    ).data,
};

// ---- Catégories ----
export const categoriesApi = {
  lister: async () => (await api.get<Categorie[]>("/categories")).data,
  creer: async (data: CategoriePayload) => (await api.post<Categorie>("/categories", data)).data,
  modifier: async (id: number, data: CategoriePayload) => (await api.put<Categorie>(`/categories/${id}`, data)).data,
  supprimer: async (id: number) => {
    await api.delete(`/categories/${id}`);
  },
};

// ---- Matériels ----
export interface FiltresMateriels {
  q?: string;
  categorie_id?: number | null;
  etat?: EtatMateriel | "";
  page?: number;
  page_size?: number;
}

export const materielsApi = {
  lister: async (f: FiltresMateriels) =>
    (await api.get<Page<Materiel>>("/materiels", { params: nettoyer({ ...f }) })).data,
  detail: async (id: number) => (await api.get<MaterielDetail>(`/materiels/${id}`)).data,
  parCode: async (code: string) =>
    (await api.get<Materiel>(`/materiels/by-code/${encodeURIComponent(code.trim())}`)).data,
  prochaineReference: async (categorieId: number | null) =>
    (
      await api.get<{ reference: string; prefixe: string }>("/materiels/prochaine-reference", {
        params: nettoyer({ categorie_id: categorieId }),
      })
    ).data,
  genererCodeBarre: async (id: number) => (await api.post<Materiel>(`/materiels/${id}/code-barre`)).data,
  creer: async (data: MaterielPayload) => (await api.post<Materiel>("/materiels", data)).data,
  modifier: async (id: number, data: Partial<MaterielPayload>) =>
    (await api.put<Materiel>(`/materiels/${id}`, data)).data,
  supprimer: async (id: number) => {
    await api.delete(`/materiels/${id}`);
  },
};

// ---- Mouvements ----
export interface FiltresMouvements {
  materiel_id?: number | null;
  utilisateur_id?: number | null;
  en_cours?: boolean;
  en_retard?: boolean;
  date_debut?: string;
  date_fin?: string;
  page?: number;
  page_size?: number;
}

export const mouvementsApi = {
  lister: async (f: FiltresMouvements) =>
    (await api.get<Page<Mouvement>>("/mouvements", { params: nettoyer({ ...f }) })).data,
  detail: async (id: number) => (await api.get<Mouvement>(`/mouvements/${id}`)).data,
  enCours: async () => (await api.get<Mouvement[]>("/mouvements/en-cours")).data,
  retards: async () => (await api.get<Mouvement[]>("/mouvements/retards")).data,
  sortie: async (data: SortiePayload) => (await api.post<Mouvement>("/mouvements/sortie", data)).data,
  retour: async (id: number, data: RetourPayload) =>
    (await api.post<Mouvement>(`/mouvements/${id}/retour`, data)).data,
};

// ---- Utilisateurs ----
export interface FiltresUtilisateurs {
  role?: Role;
  peut_se_connecter?: boolean;
  actif?: boolean;
  compte?: boolean;
  q?: string;
  page?: number;
  page_size?: number;
}

export const utilisateursApi = {
  lister: async (f: FiltresUtilisateurs) =>
    (await api.get<Page<Utilisateur>>("/utilisateurs", { params: nettoyer({ ...f }) })).data,
  creer: async (data: UtilisateurCreatePayload) => (await api.post<Utilisateur>("/utilisateurs", data)).data,
  modifier: async (id: number, data: UtilisateurUpdatePayload) =>
    (await api.put<Utilisateur>(`/utilisateurs/${id}`, data)).data,
  changerMotDePasse: async (id: number, nouveau: string) => {
    await api.put(`/utilisateurs/${id}/mot-de-passe`, { nouveau_mot_de_passe: nouveau });
  },
};

// ---- Statistiques ----
export const statsApi = {
  dashboard: async () => (await api.get<Dashboard>("/stats/dashboard")).data,
  rapports: async (date_debut: string, date_fin: string) =>
    (await api.get<Rapport>("/stats/rapports", { params: nettoyer({ date_debut, date_fin }) })).data,
};

// ---- Développement ----
export const devApi = {
  seedDemo: async () => (await api.post<{ detail: string }>("/dev/seed-demo")).data,
};

// ---- Images des matériels ----
export const imagesApi = {
  lister: async (materielId: number) =>
    (await api.get<ImageMateriel[]>(`/materiels/${materielId}/images`)).data,
  envoyer: async (materielId: number, fichier: File) =>
    (
      await api.post<ImageMateriel>(`/materiels/${materielId}/images`, fichier, {
        headers: { "Content-Type": fichier.type || "application/octet-stream" },
        timeout: 60000,
      })
    ).data,
  contenu: async (materielId: number, nom: string) =>
    (await api.get<Blob>(`/materiels/${materielId}/images/${nom}`, { responseType: "blob" })).data,
  supprimer: async (materielId: number, nom: string) => {
    await api.delete(`/materiels/${materielId}/images/${nom}`);
  },
};

// ---- Journal d'audit (admin) ----
export interface FiltresJournal {
  date_debut?: string;
  date_fin?: string;
  utilisateur_id?: number | null;
  action?: string;
  entite?: string;
  q?: string;
  page?: number;
  page_size?: number;
}

export const journalApi = {
  lister: async (f: FiltresJournal) =>
    (await api.get<Page<EntreeJournal>>("/journal", { params: nettoyer({ ...f }) })).data,
  actions: async () => (await api.get<ActionJournal[]>("/journal/actions")).data,
};

// ---- Sauvegardes (admin) ----
export const sauvegardesApi = {
  lister: async () => (await api.get<Sauvegarde[]>("/sauvegardes")).data,
  creer: async () => (await api.post<Sauvegarde>("/sauvegardes", null, { timeout: 300000 })).data,
  supprimer: async (nom: string) => {
    await api.delete(`/sauvegardes/${encodeURIComponent(nom)}`);
  },
  restaurer: async (nom: string) => {
    await api.post(`/sauvegardes/${encodeURIComponent(nom)}/restaurer`, null, { timeout: 600000 });
  },
  restaurerFichier: async (fichier: File) => {
    await api.post("/sauvegardes/restaurer-fichier", fichier, {
      headers: { "Content-Type": "application/zip" },
      timeout: 600000,
    });
  },
};

// ---- Inventaires ----
export const inventairesApi = {
  lister: async () => (await api.get<InventaireResume[]>("/inventaires")).data,
  demarrer: async (remarque: string | null) =>
    (await api.post<InventaireResume>("/inventaires", { remarque })).data,
  detail: async (ref: string) => (await api.get<InventaireDetail>(`/inventaires/${encodeURIComponent(ref)}`)).data,
  scanner: async (ref: string, code_barre: string, etat_constate: EtatConstate, remarque: string | null) =>
    (
      await api.post<ScanInventaire>(`/inventaires/${encodeURIComponent(ref)}/scan`, {
        code_barre,
        etat_constate,
        remarque,
      })
    ).data,
  annulerPointage: async (ref: string, materielId: number) =>
    (await api.delete<InventaireResume>(`/inventaires/${encodeURIComponent(ref)}/pointages/${materielId}`)).data,
  cloturer: async (ref: string) =>
    (await api.post<InventaireDetail>(`/inventaires/${encodeURIComponent(ref)}/cloturer`)).data,
};

// ---- À propos ----
export const aProposApi = {
  lire: async () => (await api.get<APropos>("/a-propos")).data,
};
