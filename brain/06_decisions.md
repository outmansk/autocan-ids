# 06 — Journal des décisions

Chaque ligne : ce qu'on a décidé, pourquoi, et la source. Ajouter les nouvelles décisions en bas.

| # | Décision | Pourquoi | Source |
|---|---|---|---|
| D1 | Découpage **chronologique** 60 / 20 / 20, dans chaque fichier | Deux messages voisins sont presque identiques : un découpage au hasard mettrait des « jumeaux » dans le test (fuite). Découper chaque fichier met les 4 attaques dans chaque partie. | notebooks 02, 03 |
| D2 | **2 M premières lignes** par fichier | Raison non écrite. Hypothèse : mémoire de Colab, même poids pour chaque attaque. Bloc continu pour garder des écarts de temps justes. | notebook 03 |
| D3 | Variables **sans les octets** (`can_id`, `dlc`, `dt_same_id`, `dt_prev`) | Presque aussi bon que la version avec octets, plus rapide, ne dépend pas du contenu des messages. | notebook 02 |
| D4 | Décision **par fenêtre** (k messages suspects) plutôt que seuil de probabilité | Le seuil de probabilité seul tombait à 72 % de rappel sur Gear. Les faux positifs du message sont isolés. | notebooks 02, 03 |
| D5 | **k = 6** | Plus petit k avec au plus 0,1 fausse alerte / min sur la validation (k testé de 1 à 20). | notebook 03 |
| D6 | `class_weight="balanced_subsample"` | Environ 15 fois plus de messages normaux que d'attaques d'un type. | notebook 03 |
| D7 | **LOF** plutôt qu'Isolation Forest pour l'inconnu | Fuzzy inconnu : 67,4 % des fenêtres contre 10,8 %. | notebook 04 |
| D8 | LOF appris sur des fenêtres **normales sans doublons** | Avec les doublons, les densités sont infinies et le seuil devient absurde (6,8 millions). | notebook 04 |
| D9 | **Seuil LOF = 13,42** | 2e plus grand score normal de validation : au plus 1 fausse alerte en 18 min. | notebook 04 |
| D10 | **Fusion OU** (forêt OU LOF) | Couvrir à la fois les attaques connues et les inconnues. | notebook 04, `app.py` |
| D11 | Métrique principale = **rappel** (fenêtres et épisodes) avec contrainte de fausses alertes / min ; pas l'exactitude | Données déséquilibrées : « toujours normal » a environ 81 % d'exactitude et 0 % de rappel. Rater une attaque coûte bien plus qu'une fausse alerte (hypothèse : 100 contre 1). L'AUC-PR est une métrique secondaire. | feuille de réponses (2026-11-30) |
| D12 | `scikit-learn==1.6.1` figé | C'est la version du modèle enregistré. | `requirements.txt` |
| D13 | Interface **Streamlit**, thème dans `config.toml` (sans CSS) | Simple, en Python. | `app.py`, 2026-11 |
| D14 | Pas de déploiement sur **Vercel** | Streamlit a besoin d'un serveur WebSocket permanent. Utiliser Streamlit Community Cloud, Hugging Face Spaces ou Render. | 2026-11-30 |
| D15 | Évaluations reproductibles dans `scripts/`, sans toucher au modèle | Les notebooks dépendent de Google Drive. Les scripts testent une forêt temporaire en mémoire, jamais enregistrée. | `resultats/RESUME.md`, 2026-12-18 |
| D16 | **Second brain** dans le dépôt public (`AGENTS.md` + `brain/`) | Que n'importe quel agent IA comprenne le projet. Règle à appliquer à tous les projets de l'utilisateur. | demande de l'utilisateur, 2026-12-24 |
| D17 | Ne pas commiter ni pousser sans la demande de l'utilisateur | Choix de l'utilisateur. | 2026-11, rappelé à chaque session |
| D18 | Animation 3D de l'accueil dessinée en **Canvas 2D, sans bibliothèque externe** (composant `st.components.v2`) | Marche sans connexion internet pendant la soutenance, rien à télécharger, moins de 2 ms de calcul par image (version enrichie : moins de 1 ms mesuré). C'est une illustration : l'outil analyse des enregistrements, hors ligne. Le même code est dans la maquette Claude Design. | `composants/voiture_3d.js`, demande de l'utilisateur, 2026-12-29 |
| D19 | Chronologie en **un seul graphique** : trafic en haut, score LOF en bas, sur une même échelle de 0 à 1 | Les deux graphiques empilés dépassaient de leur cadre ; des hauteurs fixes en pixels donnaient un graphique vide (voir `08_pieges.md`). Le zoom reste commun aux deux parties. | `app.py`, 2026-12-29 |
| D20 | Un épisode d'alerte est une **vraie attaque** si au moins une de ses fenêtres en alerte est étiquetée attaque, sinon une **fausse alerte** | Même découpage en épisodes que `alert_episodes` ; seulement pour les fichiers étiquetés R/T. | `autocan_core.verifier_episodes`, 2026-12-29 |
