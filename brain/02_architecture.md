# 02 — Architecture et code

## Chaîne de traitement

```
fichier .csv / .txt
  → read_can()              lecture ; étiquettes R/T si présentes
  → add_time_features()     tri par temps ; dt_same_id, dt_prev (passé uniquement)
  → forêt aléatoire         1 prédiction par message : 0 Normal, 1 DoS, 2 Fuzzy, 3 Gear, 4 RPM
  → fenêtres de 100 ms      w = (t − t0) // 0,1
  → window_features()       6 variables par fenêtre → normalisation → LOF → score_lof
  → décision par fenêtre    alerte_forêt = susp_rf ≥ k (6) ; alerte_LOF = score_lof > 13,42
                            alerte = alerte_forêt OU alerte_LOF
  → type                    classe majoritaire de la forêt, sinon « Inconnue (anomalie) »
  → alert_episodes(gap=2)   fenêtres en alerte proches regroupées en épisodes
  → evaluate()              rappel, fausses alertes, fausses alertes / min (si étiquettes)
```

## Fichiers

| Fichier | Rôle |
|---|---|
| `autocan_core.py` | tout le calcul (aucun code d'interface) |
| `app.py` | interface Streamlit uniquement |
| `composants/voiture_3d.py`, `composants/voiture_3d.js` | animation 3D de l'accueil (composant `st.components.v2`, Canvas 2D sans bibliothèque) |
| `models/autocan_ids.joblib` | modèle final (7,7 Mo), à ne jamais modifier |
| `notebooks/01_chargement_exploration.ipynb` | chargement, variables de temps, exploration |
| `notebooks/02_modeles.ipynb` | 3 jeux de variables × 3 modèles (binaire DoS / Gear) |
| `notebooks/03_multiclasse_fenetres.ipynb` | forêt 5 classes, fenêtres 100 ms, choix de k |
| `notebooks/04_attaque_inconnue_LOF.ipynb` | LOF, attaques inconnues, enregistrement du modèle final |
| `scripts/*.py` | évaluations reproductibles en local (voir `resultats/RESUME.md`) |
| `scripts/commun.py` | chargement des données HCRL, cache Parquet dans `data/cache_autocan/` |
| `resultats/` | sorties des scripts (CSV, graphique HTML, `RESUME.md`, `erreurs_test.md`) |
| `requirements.txt` | dépendances ; seul `scikit-learn==1.6.1` est figé |
| `lancer_app.bat` | lance l'app d'un double-clic (Windows) |
| `.streamlit/config.toml` | thème clair / sombre, envoi de fichiers jusqu'à 500 Mo |

Les notebooks lisent et écrivent dans Google Drive (`/content/drive/MyDrive/PROJET AUTO SCAN - CAN`) :
ils ne se relancent pas tels quels en local. Les scripts de `scripts/` refont les évaluations en local.

## Fonctions principales (`autocan_core.py`)

| Fonction | Rôle |
|---|---|
| `read_can(file_bytes, nrows, skip)` | lit un fichier ; renvoie (tableau, a_des_étiquettes) |
| `add_time_features(df)` | trie par temps ; `dt_same_id` (−1 pour la 1re apparition d'un ID) et `dt_prev` |
| `window_features(df, B)` | 6 variables par fenêtre pour le LOF (+ `att` si étiquettes) |
| `analyse(df, B, k, lof_thr)` | toute la détection ; renvoie (messages, fenêtres) |
| `analyse_fenetres(df, B, k, lof_thr, rf)` | idem pour un tableau qui a déjà ses variables de temps ; `rf` permet d'essayer une autre forêt sans toucher au modèle |
| `alert_episodes(wf, win, gap=2)` | regroupe les fenêtres en alerte en épisodes |
| `verifier_episodes(wf, gap=2)` | pour chaque épisode d'alerte (même ordre) : vraie attaque ou fausse alerte, d'après les étiquettes |
| `evaluate(wf)` | rappel par fenêtre, fausses alertes, fausses alertes / min |
| `score_combine`, `courbe_pr`, `precision_rappel` | courbe précision-rappel du système complet |
| `episodes_attaque(att, gap=2)` | épisodes d'attaque réels (même définition que le notebook 04) |

## Contenu du modèle (`autocan_ids.joblib`, vérifié le 2026-12-06)

| Clé | Valeur |
|---|---|
| `version`, `date` | AutoCAN-IDS v1.0, 2026-11-13 |
| `sklearn_version` | 1.6.1 |
| `rf` | forêt aléatoire, 50 arbres (détails dans `04_modele.md`) |
| `feats_rf` | `can_id`, `dlc`, `dt_same_id`, `dt_prev` |
| `k_rf` | 6 |
| `lof`, `scaler` | LOF (30 voisins, 7 236 fenêtres normales) et sa normalisation |
| `lof_feats` | `n_msgs`, `n_ids`, `n_unknown`, `frac_early`, `n_dlc_bad`, `min_ratio` |
| `lof_thr` | 13,421648 |
| `win` | 0,1 s |
| `period` | période normale de 27 identifiants connus (ex. 0x316 : 10,0 ms) |
| `dlc_usual` | longueur habituelle par identifiant |
| `classes` | {0 : Normal, 1 : DoS, 2 : Fuzzy, 3 : Gear, 4 : RPM} |

## Interface (`app.py`)

- **Barre latérale** (300 px au départ) :
  - source « Importer » ou « Jeu HCRL local » (lit `../data/*.csv`) ;
  - plage de lecture (par défaut : à partir de la ligne 1 600 000, sur 400 000 messages) ;
  - sensibilité Sensible / Équilibré / Prudent (k = 3 / 6 / 10) ;
  - réglages avancés (k, seuil LOF) ;
  - bouton « Analyser ».
- **Accueil** : titre et voiture 3D animée (illustration : bus CAN, faux message entré par la prise
  OBD-II et repéré). Elle se dessine à l'ouverture, se tourne à la souris (glisser), affiche le nom des
  calculateurs au survol, et montre une bande « fenêtres de 100 ms » qui passe au rouge lors de
  l'alerte. Puis les 3 étapes, 4 indicateurs HCRL, **bilan détaillé de la partie test** (tableau par
  fichier, référence battue, incertitude, Fuzzy inconnue : chiffres lus dans `resultats/`), schéma de
  l'architecture.
- **Après analyse** : verdict (avec le nombre de vraies attaques et de fausses alertes si le fichier
  est étiqueté), 4 indicateurs, puis 4 onglets.
  - *Vue d'ensemble* : un seul graphique (trafic en haut, score LOF en bas, ▼ sur les fausses alertes),
    tableau des épisodes cliquable avec la colonne « Vérification ».
  - *Fenêtres* : en alerte, **erreurs seulement** (fausses alertes et attaques manquées) ou toutes.
  - *Évaluation* (si le fichier a des étiquettes) : épisodes détectés, matrice, courbe
    précision-rappel du fichier, courbe de validation HCRL.
  - *Exports*.
- Nombres au format français partout (fonctions `fmt_int`, `fmt_num`, `fmt_pct` ; `LOCALE_FR` pour les
  graphiques). Menu sans options de développement (`toolbarMode = "viewer"` dans `.streamlit/config.toml`).
- Le 2026-12-29, tout a été vérifié dans un navigateur (DoS et Fuzzy de la partie test, thèmes clair et
  sombre, écran 1280 px, console vide) et avec AppTest (DoS, RPM, fichier sans étiquettes).
- Lancement depuis la copie `claude/dashboard-dfd267` : configuration `autocan-dashboard` (port 8767)
  dans son `.claude/launch.json`.
- L'onglet Évaluation a été vérifié avec AppTest, puis dans un navigateur le 2026-12-25 (fichier DoS,
  partie test) : chiffres, matrice, épisodes et courbe s'affichent, sans erreur.
- Pour lancer la version de la branche `claude/fervent-joliot-9129fe` depuis sa copie de travail :
  configuration `autocan-dev` (port 8766) dans `.claude/launch.json`, et une jonction
  `.claude/worktrees/data` → `../data` pour que le mode « Jeu HCRL local » trouve les fichiers.
