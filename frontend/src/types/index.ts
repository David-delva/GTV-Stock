// Types partagés avec l'API (miroir des schémas Pydantic du backend)

export type Role = "admin" | "magasinier" | "chef" | "employe";
export type EtatMateriel = "disponible" | "en_pret" | "en_reparation" | "hors_service";
export type EtatMaterielManuel = Exclude<EtatMateriel, "en_pret">;
export type EtatSortie = "neuf" | "bon" | "usage";
export type EtatRetour = "bon" | "endommage" | "panne";

export interface Page<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}

export interface Utilisateur {
  id: number;
  nom_complet: string;
  service: string | null;
  email: string | null;
  telephone: string | null;
  role: Role;
  peut_se_connecter: boolean;
  actif: boolean;
  /** Mot de passe à changer à la prochaine connexion (v1.1) */
  doit_changer_mdp: boolean;
}

export interface TokenOut {
  access_token: string;
  token_type: string;
  user: Utilisateur;
}

export interface Categorie {
  id: number;
  nom: string;
  description: string | null;
  prefixe: string | null;
  nb_materiels: number;
}

export interface CategoriePayload {
  nom: string;
  description: string | null;
  prefixe: string | null;
}

export interface Materiel {
  id: number;
  code_barre: string | null;
  reference: string;
  designation: string;
  categorie_id: number | null;
  categorie_nom: string | null;
  etat: EtatMateriel;
  date_achat: string | null;
  valeur_achat: number | null;
  notes: string | null;
  created_at: string;
}

export interface Mouvement {
  id: number;
  materiel_id: number;
  materiel_reference: string;
  materiel_designation: string;
  materiel_code_barre: string | null;
  utilisateur_id: number;
  utilisateur_nom: string;
  utilisateur_service: string | null;
  utilisateur_telephone: string | null;
  type_mouvement: "SORTIE" | "ENTREE";
  date_mouvement: string;
  motif: string | null;
  etat_sortie: string | null;
  etat_retour: string | null;
  date_retour_prevue: string | null;
  date_retour_effective: string | null;
  remarque: string | null;
  valide_par: string | null;
  en_cours: boolean;
  en_retard: boolean;
}

export interface MaterielDetail extends Materiel {
  mouvement_en_cours: Mouvement | null;
  derniers_mouvements: Mouvement[];
}

export interface MaterielPayload {
  /** null à la création : référence générée dans la série de la catégorie */
  reference: string | null;
  designation: string;
  categorie_id: number | null;
  code_barre: string | null;
  etat?: EtatMaterielManuel;
  date_achat: string | null;
  valeur_achat: number | null;
  notes: string | null;
}

export interface SortiePayload {
  materiel_id: number;
  utilisateur_id: number;
  motif: string;
  date_retour_prevue: string;
  /** Absente : maintenant. Renseignée : sortie saisie a posteriori. */
  date_sortie?: string | null;
  etat_sortie: EtatSortie;
  remarque: string | null;
}

export interface RetourPayload {
  etat_retour: EtatRetour;
  remarque: string | null;
}

export interface UtilisateurCreatePayload {
  nom_complet: string;
  service: string | null;
  email: string | null;
  telephone: string | null;
  role: Role;
  peut_se_connecter: boolean;
  actif: boolean;
  password?: string | null;
}

export type UtilisateurUpdatePayload = Partial<Omit<UtilisateurCreatePayload, "password">>;

export interface ParCategorie {
  categorie_id: number | null;
  categorie: string;
  total: number;
  disponible: number;
  en_pret: number;
}

export interface Dashboard {
  total: number;
  par_etat: Record<EtatMateriel, number>;
  sorties_jour: number;
  retours_jour: number;
  nb_retards: number;
  par_categorie: ParCategorie[];
  derniers_mouvements: Mouvement[];
}

export interface Rapport {
  date_debut: string;
  date_fin: string;
  nb_sorties: number;
  nb_retours: number;
  nb_retards: number;
  duree_moyenne_heures: number | null;
  top_materiels: { materiel_id: number; reference: string; designation: string; nb_sorties: number }[];
  top_emprunteurs: { utilisateur_id: number; nom_complet: string; service: string | null; nb_sorties: number }[];
  par_categorie: { categorie: string; nb_sorties: number }[];
}

export interface ImageMateriel {
  nom: string;
  taille: number;
  ajoute_le: string;
}

// ---------- v1.1 ----------
export interface EntreeJournal {
  id: number;
  date: string;
  utilisateur_id: number | null;
  utilisateur_nom: string | null;
  action: string;
  libelle: string;
  entite: string | null;
  entite_id: string | null;
  details: Record<string, unknown> | null;
}

export interface ActionJournal {
  code: string;
  libelle: string;
}

export interface Sauvegarde {
  nom: string;
  taille: number;
  date: string;
  automatique: boolean;
  version: string | null;
  nb_materiels: number | null;
}

export type EtatConstate = "bon" | "usage" | "endommage" | "panne";

export interface InventaireResume {
  reference_session: string;
  debut: string;
  fin: string | null;
  observateur: string | null;
  cloture: boolean;
  nb_attendus: number;
  nb_presents: number;
  nb_manquants: number;
  nb_en_pret: number;
  nb_ecarts: number;
}

export interface LigneInventaire {
  materiel_id: number;
  reference: string;
  designation: string;
  code_barre: string | null;
  categorie_nom: string | null;
  etat_attendu: EtatMateriel;
  present: boolean | null;
  etat_constate: EtatConstate | null;
  date: string | null;
  remarque: string | null;
  ecart: boolean;
}

export interface InventaireDetail extends InventaireResume {
  lignes: LigneInventaire[];
}

export interface ScanInventaire {
  deja_scanne: boolean;
  message: string;
  ligne: LigneInventaire;
  resume: InventaireResume;
}

export interface APropos {
  application: string;
  version: string;
  dossier_donnees: string;
  taille_base: number;
  nb_photos: number;
  taille_photos: number;
  nb_sauvegardes: number;
  derniere_sauvegarde: string | null;
  fichier_journal: string;
  python: string;
  sqlite: string;
  mode: "exe" | "developpement";
}
