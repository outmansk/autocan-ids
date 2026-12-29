# 10 — Journal du projet

Une ligne par session de travail. Les plus récentes en bas. Dates absolues.

| Date | Ce qui a été fait | Où / résultat |
|---|---|---|
| 2026-11-13 | Modèle final entraîné et enregistré (forêt 5 classes + LOF, k = 6, seuil 13,42) | notebook 04 → `models/autocan_ids.joblib` |
| 2026-11-27 | Premier commit et envoi sur GitHub (app, cœur, modèle, notebooks, docs) | commit 70ad874 |
| 2026-11-30 | Refonte de l'interface Streamlit (barre latérale, chronologie des épisodes, 4 onglets, thème clair et sombre) | `app.py`, `.streamlit/config.toml` |
| 2026-11-30 | Explication complète du projet, consignes pour les agents, feuille de réponses à la grille (PDF court et long) | `docs/EXPLICATION_PROJET.md`, `docs/CONTEXT.md`, `CLAUDE.md`, `docs/*.pdf` |
| 2026-12-02 | Vérifié : les fichiers HCRL sont déjà triés par temps ; les 2 M premières lignes sont le début de l'enregistrement | `03_donnees.md` |
| 2026-12-08 | Exemples réels : DoS détecté par la forêt seule, début RPM par le LOF seul ; comptage « qui détecte quoi » | `docs/EXEMPLES_REELS_FORET_LOF.md` |
| 2026-12-11 | Commit et envoi : nouvelle interface et documentation | commit 3a5666b |
| 2026-12-16 | Rapport hebdomadaire d'avancement rempli dans le modèle Word de l'encadrante (75 %), puis envoyé par l'équipe | hors dépôt |
| 2026-12-18 | Trois sessions parallèles : rapports, développement, README | branches `claude/*` |
| 2026-12-18 | Évaluations reproductibles : courbe précision-rappel, AUC-PR, compteur X = 198, bootstrap, 5 erreurs, Gear et RPM inconnues ; courbe ajoutée dans l'onglet Évaluation | `scripts/`, `resultats/`, `app.py` |
| 2026-12-23 | Erreur découverte : nos documents disaient que Gear et RPM n'étaient pas testées comme attaques inconnues, alors que le notebook 04 les teste | `08_pieges.md` |
| 2026-12-24 | Analyse complète du projet. Second brain créé (`AGENTS.md` + `brain/`). Trouvé : 0,36 fausse alerte / min sur DoS pour le système complet, et une fausse alerte de démarrage dans l'app (RPM, t = 0) | `brain/`, branche `claude/fervent-joliot-9129fe`, non commité |
| 2026-12-24 | Corrections P0 : les 2 PDF régénérés (système complet, 4 attaques inconnues), 4 docs `.md` corrigés, rapport corrigé, texte oral et brouillons de mails corrigés, mail de correction préparé ; correction du README demandée à sa session. Constat : les PDF ne contenaient pas la phrase sur Gear et RPM, seulement l'erreur sur les fausses alertes | `docs/`, branche `claude/fervent-joliot-9129fe`, non commité |
| 2026-12-25 | App de la branche lancée dans le navigateur (config `autocan-dev`, port 8766) : analyse DoS de la partie test, onglet Évaluation et courbe précision-rappel vérifiés, sans erreur. Trouvé : l'écran d'accueil affiche encore « ≤ 0,16 » fausse alerte / min | `app.py`, `.claude/launch.json` |
| 2026-12-25 | Écran d'accueil corrigé : « 0 à 0,36 » fausse alerte / min, avec le détail par attaque dans l'aide ; aides ajoutées sur les 4 indicateurs (source et niveau de mesure). Vérifié dans le navigateur | `app.py` |
| 2026-12-25 | Branche `claude/fervent-joliot-9129fe` commitée, fusionnée dans `main` et poussée sur GitHub : évaluations, onglet Évaluation, docs et PDF corrigés, second brain. Le README corrigé n'est pas inclus | `main` |
| 2026-12-25 | Rapport hebdomadaire de la semaine du 21 au 25 décembre rempli dans le modèle Word (avancement estimé 85 %, à confirmer par l'équipe) | hors dépôt |
| 2026-12-28 | Tour complet du tableau de bord (fichiers de test DoS et Fuzzy, thèmes clair et sombre, écran 1280 px) ; 5 améliorations proposées à l'utilisateur, qui a choisi la 4, la 1 et la 3, plus une animation 3D | branche `claude/dashboard-dfd267` |
| 2026-12-29 | Accueil : voiture 3D animée (bus CAN, faux message repéré), d'abord maquettée dans Claude Design. Épisodes marqués « vraie attaque » ou « fausse alerte », vue « Erreurs seulement », bilan détaillé de la partie test lu dans `resultats/`, nombres au format français, graphique de chronologie qui tient dans son cadre, sélection remise à zéro à chaque analyse, menu sans « Deploy ». Vérifié dans le navigateur (DoS, Fuzzy, thèmes, 1280 px) et sans navigateur (DoS, RPM, fichier sans étiquettes) : aucune erreur | `app.py`, `autocan_core.py`, `composants/`, `.streamlit/config.toml` |
| 2026-12-29 | Animation 3D enrichie à la demande de l'utilisateur : la voiture se dessine à l'ouverture, sol quadrillé, faisceaux des phares, bandeaux lumineux, jantes, rétroviseurs, traînées des messages, éclats, onde rouge et léger zoom quand l'attaque est repérée, bande « fenêtres de 100 ms », rotation à la souris et noms des calculateurs au survol. Moins de 1 ms de calcul par image ; console vide ; maquette Claude Design mise à jour avec le même code | `composants/voiture_3d.js` |
| 2026-12-29 | Tout le travail du tableau de bord commité sur la branche `claude/dashboard-dfd267`, à la demande de l'utilisateur (ni fusionné dans `main`, ni poussé) | branche `claude/dashboard-dfd267` |
| 2026-12-29 | Branche `claude/dashboard-dfd267` fusionnée dans `main` (avance rapide) et poussée sur GitHub, à la demande de l'utilisateur. Les notes non commitées d'une autre session (rapport hebdomadaire, 85 %) ont été gardées telles quelles dans le dossier principal | `main`, commit bcba4ac |
