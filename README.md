# GTV Stock

Application de bureau Windows pour gérer le matériel du service magasin de Gabon Télévision :
catalogue (caméras, son, éclairage, vidéo, informatique, outillage…), sorties et retours de
matériel prêté aux équipes, retards, tableau de bord et rapports.

Elle est livrée en un seul fichier, `GTVStock.exe`. Un double-clic ouvre une fenêtre native,
sans navigateur. Le poste n'a besoin ni de Python, ni de Node.js, ni de base de données à installer.
Un installateur Windows est aussi proposé (`GTVStock-Setup-1.1.0.exe`) : démarrage plus rapide,
raccourcis et désinstallation.

La version 1.1.0 ajoute : sauvegardes automatiques, journal d'activité, sécurité des comptes, exports
Excel, bon de sortie imprimable, inventaire par scan, alertes de retard, date de sortie saisissable.

## 1. Utilisation (poste du magasin)

### Prérequis
- Windows 10 ou 11, 64 bits.
- Microsoft Edge WebView2 Runtime. Il est déjà installé sur Windows 11 et sur la plupart des
  Windows 10 à jour. S'il manque, l'application l'indique au démarrage et propose d'ouvrir la page
  officielle de téléchargement : <https://developer.microsoft.com/fr-fr/microsoft-edge/webview2/>
  (choisir « Evergreen Bootstrapper » ou « Evergreen Standalone Installer »).

### Lancement
Deux façons d'installer, au choix :

- Installateur (recommandé) : lancer `GTVStock-Setup-1.1.0.exe`. Par défaut, l'installation se
  fait pour l'utilisateur courant, sans droits administrateur, dans
  `%LOCALAPPDATA%\Programs\GTV Stock`. L'assistant propose aussi une installation pour tous les
  utilisateurs. Il crée les raccourcis menu Démarrer (et Bureau en option). Le démarrage est plus
  rapide (3 à 6 s) car rien n'est décompressé. La désinstallation (Paramètres > Applications)
  **ne supprime pas les données**.
- Exe unique : copier `GTVStock.exe` où vous voulez et double-cliquer. Chaque lancement prend
  environ 7 à 10 s, car l'exécutable décompresse d'abord ses composants dans un dossier
  temporaire.

Les deux versions utilisent les mêmes données. Une seule instance peut être ouverte à la fois : un
second double-clic affiche « GTV Stock est déjà ouverte ».

La version installée est visible dans la page À propos (lien en bas du menu) et dans
Propriétés > Détails de l'exe.

### Compte par défaut

| E-mail         | Mot de passe | Rôle           |
|----------------|--------------|----------------|
| `admin@gtv.ga` | `Admin@2026` | Administrateur |

> **À la première connexion, l'application impose de changer ce mot de passe** (page
> « Mon compte »). Aucun autre écran n'est accessible avant. Créez ensuite les comptes des
> magasiniers et des chefs dans Utilisateurs.

### Sécurité des comptes
- Mot de passe : 8 caractères minimum, avec au moins une lettre et un chiffre. Chacun change le
  sien depuis « Mon compte » (clic sur son nom en haut à droite).
- Quand l'admin crée un compte ou réinitialise un mot de passe, l'utilisateur doit le changer à sa
  prochaine connexion.
- Blocage : après 5 mots de passe erronés en 15 minutes, l'adresse e-mail est bloquée
  5 minutes. Le blocage est inscrit au journal d'activité.
- Déconnexion automatique après 30 minutes sans activité (souris ou clavier). Un message
  l'explique sur la page de connexion.

### Où sont les données ?
Toutes les données sont dans `%APPDATA%\GTVStock\`, par exemple
`C:\Users\<nom>\AppData\Roaming\GTVStock\` :

| Fichier / dossier | Rôle |
|---|---|
| `gtv_stock.db`  | Base SQLite : tout le matériel, les mouvements et les utilisateurs |
| `.secret`       | Clé de signature des sessions, générée au premier lancement |
| `gtvstock.log`  | Journal technique de l'application, à consulter en cas de problème |
| `webview\`      | Cache du composant d'affichage WebView2 |
| `images\<id>\` | Photos des matériels (JPEG, PNG ou WebP) |
| `sauvegardes\`  | Sauvegardes `.zip` (automatiques, manuelles et de sécurité) |

Les données restent en place quand on ferme l'application, qu'on remplace l'exe par une nouvelle
version ou qu'on désinstalle. Le bouton « Ouvrir le dossier des données » de la page À propos
ouvre ce dossier dans l'Explorateur.

### Sauvegardes (Administration > Sauvegardes, admin)
- Automatique : une sauvegarde est faite environ 20 s après le démarrage si la dernière a plus
  de 24 h, puis vérifiée toutes les heures tant que l'application reste ouverte. Les 30 plus
  récentes sont conservées.
- Manuelle : bouton « Sauvegarder maintenant ». Les sauvegardes manuelles ne sont jamais
  supprimées automatiquement.
- Une sauvegarde est un fichier `gtvstock_AAAAMMJJ_HHMMSS_<type>.zip`. Il contient la base (copie
  cohérente faite même pendant l'utilisation), les photos et un `manifest.json`.
- Exporter : copie la sauvegarde où vous voulez (clé USB, disque réseau). À faire
  régulièrement : une sauvegarde restée sur le poste ne protège pas contre une panne du disque.
- Restaurer (depuis la liste ou depuis un fichier `.zip`) : il faut taper `RESTAURER` pour
  confirmer. Une sauvegarde de sécurité de l'état actuel est faite avant. Toutes les sessions
  sont ensuite fermées et chacun doit se reconnecter. Une sauvegarde d'une version plus ancienne
  est mise à jour automatiquement.

### Rôles

| Action | Admin | Magasinier | Chef | Emprunteur |
|---|:-:|:-:|:-:|:-:|
| Se connecter, consulter le catalogue, les mouvements et les statistiques | oui | oui | oui | non |
| Créer ou modifier du matériel et des catégories | oui | oui | non | non |
| Supprimer un matériel | oui | non | non | non |
| Enregistrer une sortie ou un retour | oui | oui | non | non |
| Créer ou modifier un emprunteur | oui | oui | non | non |
| Exporter en Excel, imprimer un bon ou un rapport | oui | oui | oui | non |
| Mener un inventaire (démarrer, scanner, clôturer) | oui | oui | consultation | non |
| Gérer les comptes et réinitialiser les mots de passe | oui | non | non | non |
| Journal d'activité, sauvegardes et restauration | oui | non | non | non |
| Changer son propre mot de passe | oui | oui | oui | non |

Les emprunteurs (journalistes, cadreurs, techniciens) n'ont pas de compte. Ils sont seulement
enregistrés dans l'onglet Emprunteurs.

### Références et étiquettes code-barre
- Chaque catégorie a un préfixe : CAM, SON, ECL, VID, INF, MAC, OUT, TRA, CON. On les gère
  depuis Matériel, bouton « Catégories ».
- Un nouveau matériel reçoit automatiquement la référence suivante de sa série : `GTV-CAM-016`,
  `GTV-SON-004`… Le matériel sans catégorie reçoit `GTV-GEN-…`. On peut aussi saisir une référence à
  la main. Les références sont uniques.
- Il reçoit aussi automatiquement un code-barre EAN-13 (13 chiffres commençant par `20`), sauf si
  un code est saisi. Après la création, la fenêtre d'impression de l'étiquette s'ouvre.
- Pour imprimer une étiquette plus tard : fiche du matériel, bouton « Étiquette ». Pour imprimer
  toutes les étiquettes de la page affichée : liste Matériel, bouton « Étiquettes de la page ».
- Deux formats d'étiquette sont proposés : étiquette 50 × 30 mm pour une imprimante d'étiquettes, ou
  planche A4 de 24 étiquettes 70 × 37 mm. Choisissez le nombre d'exemplaires. Dans la fenêtre
  d'impression, réglez l'échelle sur 100 % et désactivez les en-têtes et pieds de page.
- Un matériel ancien sans code-barre : bouton « Générer un code-barre » sur sa fiche.

### Douchette (lecteur de code-barres)
Sur la page Matériel, le champ de recherche a déjà le focus. Scannez une étiquette : la douchette
envoie « Entrée » et la fiche du matériel s'ouvre directement. La page « Enregistrer une sortie »
accepte aussi le scan, tout comme l'inventaire.

### Sorties, bons et retards
- Date de sortie : préremplie avec l'heure actuelle. On peut la modifier pour enregistrer après
  coup une sortie oubliée, jusqu'à 90 jours en arrière, mais jamais dans le futur. La date de retour
  prévue doit être postérieure à la date de sortie. Une sortie antidatée est signalée dans le
  journal (« saisie a posteriori »).
- Bon de sortie (A4, numéro `S-000123`) : à signer par le magasinier et l'emprunteur. Le bas du
  bon est prévu pour le retour. Il est proposé juste après l'enregistrement d'une sortie. On le
  retrouve aussi sur la fiche du matériel (prêt en cours), sur la page de retour et dans la liste
  des mouvements (icône bon). Pour un PDF, choisissez l'imprimante « Microsoft Print to PDF ».
- Retards : le menu Mouvements affiche un badge rouge avec le nombre de prêts en retard. À la
  première ouverture après connexion, une fenêtre liste les emprunteurs en retard et leurs
  téléphones. Le bouton de la barre des tâches clignote. La liste est mise à jour chaque minute.

### Inventaire par scan
1. Menu Inventaire, bouton « Nouvel inventaire ». Un seul inventaire peut être ouvert à la fois.
2. Scannez chaque matériel présent : le champ garde le focus et un bip confirme le pointage.
   Choisissez avant l'état constaté si le matériel n'est pas en bon état. Un double scan est
   ignoré, et un pointage erroné peut être annulé.
3. « Clôturer » : le matériel non scanné est noté manquant, sauf le matériel en prêt, qui est
   attendu absent. Le rapport indique les manquants et les écarts : matériel trouvé alors qu'il
   est censé être en prêt, ou trouvé endommagé ou en panne alors qu'il est noté disponible.
4. Le rapport s'exporte en Excel.

### Exports et rapports
- Bouton « Excel » sur les pages Matériel, Mouvements et Rapports. L'export reprend les filtres
  affichés. Le rapport Excel contient 5 onglets : Synthèse, Matériels, Emprunteurs, Catégories et
  Détail. Les montants sont en FCFA et les dates à l'heure de Libreville.
- Bouton « Imprimer / PDF » sur la page Rapports.
- La fenêtre « Enregistrer sous » de Windows s'ouvre pour choisir l'emplacement du fichier.

### Journal d'activité (Administration > Journal d'activité, admin)
Le journal enregistre qui a fait quoi et quand :
- connexions réussies, échouées et bloquées ;
- création, modification (avec l'ancienne et la nouvelle valeur de chaque champ) et suppression de
  matériel, catégories, photos et comptes ;
- sorties, retours, sauvegardes, restaurations et inventaires.

On peut le filtrer par période, utilisateur, action ou mot-clé. Un clic sur une ligne affiche le
détail.

## 2. Développement

### Arborescence
```
backend/   FastAPI + SQLAlchemy (SQLite), tests pytest, desktop.py (point d'entrée de l'exe)
frontend/  Vite + React 18 + TypeScript strict + Tailwind (react-router 7, HashRouter)
assets/    icon.ico, generate_icon.py, version_info.txt (ressource de version Windows)
installer/ gtvstock.iss (Inno Setup 6)
packaging/ commun_spec.py (analyse PyInstaller partagée par les deux specs)
gtvstock.spec  gtvstock-onedir.spec  build.bat
```

### Prérequis de développement
- Python 3.12. Le projet utilise `uv` : `uv venv --python 3.12 backend\.venv`.
  À défaut : `py -3.12 -m venv backend\.venv`.
- Node.js 18 ou plus récent (testé avec Node 24).

Les commandes ci-dessous sont pour l'invite de commandes Windows (cmd) ou PowerShell :
les chemins s'écrivent avec `\`. Dans `cmd`, `.venv/Scripts/python` provoque l'erreur
« '.venv' n'est pas reconnu en tant que commande interne ».

### Installation
```bat
REM Backend
uv venv --python 3.12 backend\.venv
uv pip install --python backend\.venv\Scripts\python.exe -r backend\requirements.txt
REM (Linux/macOS : backend/.venv/bin/python)

REM Frontend
cd frontend && npm ci
```

### Lancer en développement (2 terminaux)
```bat
REM Terminal 1 : API sur http://127.0.0.1:8000. Les données vont dans ./data (surcharge : GTVSTOCK_DATA_DIR)
cd backend
.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000

REM Terminal 2 : interface sur http://localhost:5173 (le proxy /api renvoie vers le port 8000, pas de CORS)
cd frontend
npm run dev
```
- Données de démonstration (15 matériels, comptes `magasin@gtv.ga` / `Magasin@2026` et
  `chef@gtv.ga` / `Chef@2026`, 10 emprunteurs, 3 prêts dont 1 en retard) :
  `cd backend && .venv\Scripts\python -m app.seed --demo`. On peut aussi utiliser le bouton
  « Charger les données de démo » du tableau de bord, visible en développement pour l'admin.
- Documentation de l'API en développement : <http://127.0.0.1:8000/api/docs>.
- Fenêtre native en développement : `cd backend && .venv\Scripts\python desktop.py`.
  Cette commande sert `frontend/dist` : lancez `npm run build` avant.

### Tests
```bat
REM 92 tests, base SQLite temporaire
cd backend && .venv\Scripts\python -m pytest
REM Vérification TypeScript stricte + build (depuis le dossier du projet)
cd frontend && npm run build
```

### Construire l'exécutable (Windows)
```bat
build.bat
```
`build.bat` enchaîne 7 étapes :
1. création du venv si absent ;
2. génération de l'icône ;
3. tests pytest ;
4. `npm ci && npm run build` (refusé si `npm run dev` tourne : `npm ci` viderait son `node_modules`) ;
5. `pyinstaller gtvstock.spec --noconfirm --clean` : l'exe unique ;
6. `pyinstaller gtvstock-onedir.spec --noconfirm` : la version dossier pour l'installateur ;
7. l'installateur, si Inno Setup 6 (`ISCC.exe`) est trouvé. Sinon le script indique comment
   l'installer : `winget install JRSoftware.InnoSetup`.

Résultats :
- `dist\GTVStock.exe` : environ 23 Mo, sans fenêtre console ;
- `dist\GTVStock\` : environ 47 Mo ;
- `dist\GTVStock-Setup-1.1.0.exe` : l'installateur.

La version vient de `backend/app/__init__.py` (`__version__`). Pour une nouvelle version, mettez-la
à jour aussi dans `frontend/package.json` et `assets/version_info.txt`.

## 3. Décisions techniques

| Sujet | Décision |
|---|---|
| Version de Python | 3.12 pour le build. pywebview s'appuie sur pythonnet sous Windows, et 3.12 est la version la mieux supportée par pythonnet et PyInstaller. |
| Données | `GTVSTOCK_DATA_DIR` si la variable est définie. Sinon `%APPDATA%\GTVStock` pour l'exe, ou `./data` en développement. Rien n'est écrit à côté de l'exe ni dans `sys._MEIPASS`. |
| WebView2 | Dossier de travail persistant forcé dans `%APPDATA%\GTVStock\webview` (`private_mode=False`). Le mode privé a été écarté : pywebview y efface ce dossier à la fermeture, ce qui prenait plus de 10 s et échouait (fichiers verrouillés). Le jeton de session est stocké en `sessionStorage` : il faut se reconnecter à chaque lancement. |
| Taille de la fenêtre | 1400×900. Si l'écran est plus petit (ex. 1366×768), la fenêtre s'ouvre maximisée. |
| Instance unique | Mutex `Local\GTVStock_InstanceUnique`, valable par session Windows : chaque utilisateur a ses propres données dans `%APPDATA%`. La fenêtre déjà ouverte est ramenée au premier plan. |
| Fermeture | Le serveur uvicorn est arrêté (`should_exit`) et la base est fermée, puis `os._exit(0)`. Cela évite plusieurs secondes de finalisation du runtime .NET. |
| Dates | Stockées en UTC (type `UTCDateTime`) et affichées en Africa/Libreville (UTC+1, sans heure d'été). Le paquet `tzdata` est embarqué. Le formulaire de sortie interprète l'heure saisie comme heure de Libreville. |
| Retour prévu par défaut | Aujourd'hui à 18:00. S'il est déjà plus de 18 h : demain à 18:00, car le backend refuse une date passée. |
| Code-barre | Vide = non renseigné (`NULL`). L'unicité et la recherche ignorent la casse. |
| Références et codes-barres | Une colonne `prefixe` a été ajoutée à `categories` (unique). La table n'est pas renommée et le schéma reste à 5 tables. Une migration légère au démarrage ajoute la colonne aux bases existantes (`ALTER TABLE … ADD COLUMN`) et attribue les préfixes manquants. Un index unique est posé sur `materiels.reference`. La série suit le plus grand numéro existant + 1, sur 3 chiffres minimum. Si deux créations simultanées tombent sur le même numéro, la référence est recalculée. Le code-barre généré est un EAN-13 de la plage GS1 « 20 », réservée à l'usage interne : `20` + identifiant du matériel sur 10 chiffres + chiffre de contrôle. Les codes saisis à la main restent libres : un code EAN-13 valide s'imprime en EAN-13, les autres en Code 128. Le dessin du code-barre est fait par `jsbarcode`, inclus dans l'application (fonctionne hors ligne). |
| Photos des matériels | Jusqu'à 10 photos par matériel, en JPEG, PNG ou WebP, 5 Mo maximum chacune. Le format est vérifié d'après le contenu du fichier, pas d'après son extension. Les photos sont des fichiers dans `images\<id_matériel>\` du dossier de données, sans nouvelle table. L'envoi se fait en corps binaire brut (`POST /api/materiels/{id}/images`), sans multipart, donc sans dépendance supplémentaire. Les photos sont servies uniquement aux utilisateurs connectés. Elles s'ajoutent dès la création du matériel ou plus tard depuis sa fiche. Supprimer un matériel supprime ses photos. |
| Changement d'état manuel | `disponible`, `en_reparation` et `hors_service` seulement. `en_pret` n'est posé que par une sortie, et un matériel en prêt ne change d'état que par son retour. |
| Comptes | Un compte « employé » ne peut jamais se connecter. Un compte avec connexion exige un e-mail et un mot de passe (8 caractères minimum, 72 octets maximum à cause de la limite bcrypt). L'admin ne peut ni se désactiver ni changer son propre rôle. |
| Désactivation | Un utilisateur désactivé ne peut plus emprunter. Son historique est conservé : il n'y a pas de suppression d'utilisateur. |
| Listes | Les endpoints `/materiels`, `/mouvements` et `/utilisateurs` sont paginés (`page_size` de 20 par défaut, 500 maximum). `/mouvements/en-cours` et `/mouvements/retards` renvoient des listes simples. Ajouts : `GET /mouvements/{id}` pour la page Retour, et le filtre `compte` sur `/utilisateurs` pour séparer les onglets Comptes et Emprunteurs. |
| Rapports | Sans dates, la période couvre les 30 derniers jours. « Retards » compte les prêts de la période rendus après la date prévue ou encore en retard. La durée moyenne porte sur les prêts clôturés. |
| Outils de développement | `/api/docs` et `POST /api/dev/seed-demo` (admin) n'existent qu'en développement. Ils sont absents de l'exe. |
| Erreurs | Toutes les réponses d'erreur ont la forme `{ "detail": "message en français" }`, validation 422 comprise. |
| Journal d'activité | 6e table, `journal` : un écart au schéma à 5 tables validé pour la v1.1. La ligne de journal est écrite dans la même transaction que l'action. Le nom de l'utilisateur est recopié, pour garder une trace lisible même si le compte change. |
| Mot de passe provisoire | Colonne `utilisateurs.doit_changer_mdp`, ajoutée par la migration légère. À la migration d'une base existante, elle est cochée si l'admin a encore le mot de passe par défaut. |
| Changement de son mot de passe | `PUT /api/auth/mot-de-passe`, ouvert à tout compte connecté. C'est un assouplissement de R9 (réservé à l'admin dans le cahier des charges). L'ancien mot de passe est exigé. |
| Blocage de connexion | Compteur en mémoire du processus : 5 échecs en 15 min, blocage 5 min, réponse 429. Il est remis à zéro au redémarrage, ce qui est acceptable pour un poste unique. |
| SQLite | `journal_mode=WAL` et `synchronous=NORMAL`, pour des lectures pendant les écritures et moins d'accès disque. Des index ont été ajoutés sur l'état, la catégorie, les dates de retour et la session d'inventaire. |
| Sauvegardes | Copie par l'API `backup` de sqlite3 : elle est cohérente même pendant l'utilisation. La restauration vérifie le manifeste, `PRAGMA integrity_check` et les tables, puis fait une sauvegarde de sécurité, remplace la base et régénère la clé `.secret` : toutes les sessions sont invalidées. La rotation (30) ne touche ni aux sauvegardes manuelles ni à celles de sécurité. `GTVSTOCK_AUTO_SAUVEGARDE=0` désactive l'automatique (tests). |
| Inventaire | La table `inventaires` existante suffit. Une session est une `reference_session` (`INV-AAAAMMJJ-HHMM`). Elle reste ouverte tant que le journal n'a pas d'entrée `INVENTAIRE_CLOTURE` pour elle, ce qui évite une 7e table. |
| Exports | `openpyxl` (pur Python, embarqué). Le PDF passe par l'impression de Windows, sans moteur PDF embarqué. |
| Date de sortie | `date_sortie` est facultative : par défaut, c'est maintenant. Elle peut aller jusqu'à 1 min dans le futur (décalage d'horloge) et 90 jours dans le passé. Elle doit être postérieure au dernier retour du matériel. |
| Téléchargements | `ALLOW_DOWNLOADS` de pywebview, qui ouvre la boîte « Enregistrer sous » native. Le fichier est récupéré avec le jeton, puis enregistré via un lien blob. |
| Pont bureau | Un `js_api` pywebview ouvre le dossier des données, fait clignoter la barre des tâches (`FlashWindowEx`) et lit la version de WebView2. En développement dans un navigateur, ces actions sont ignorées. |
| Performance de l'interface | Toutes les pages sauf la connexion sont chargées à la demande (`React.lazy`). Les graphiques (recharts) et les codes-barres sont dans des fichiers séparés : le chargement initial fait environ 320 Ko. |
| Builds | L'exe unique reste le livrable du cahier des charges. La version dossier (`gtvstock-onedir.spec`) démarre plus vite, car elle n'a rien à décompresser. L'installateur s'appuie sur elle. |
| Charte graphique | Couleurs tirées du logo Gabon Télévision (bleu roi et bleu ciel), rouge « direct » réservé aux retards et alertes. Polices Barlow et Barlow Condensed embarquées (`@fontsource`, aucun CDN). Les tokens de design sont dans `frontend/src/index.css`, en trois couches (primitives, rôles, composants), et `tailwind.config.ts` les expose sous les noms `brand`, `slate`, `ciel` et `direct`. Les photos et le logo viennent de `frontend/public/images`. `assets/generate_icon.py --force` régénère l'icône de l'exe et le favicon à partir du logo. |
| Versions frontend | react-router-dom 7 (au lieu de la v6 du cahier des charges) et zod 4 : les versions 6 et 3 avaient des failles signalées par `npm audit` (redirections ouvertes, ReDoS, consommation mémoire). Le code utilise toujours `HashRouter`, et l'API utilisée est identique. `npm audit` : 0 vulnérabilité. |

## 4. Phase 2 (non développée, terrain préparé)
- Étiquettes QR codes (qrcode + Pillow).
- Version multi-postes sur PostgreSQL : SQLAlchemy est déjà utilisé, et l'atomicité des sorties
  repose sur un `UPDATE … WHERE etat='disponible'` portable.
