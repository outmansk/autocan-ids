# 08 — Pièges et erreurs déjà faites

## Affirmations fausses à ne plus répéter

| Affirmation fausse | Ce qui est vrai | État de la correction |
|---|---|---|
| « Gear et RPM n'ont pas été testées comme attaques inconnues » | Le notebook 04 (cellule 10) les teste : 33/33 et 31/31 épisodes détectés, par la forêt sans elles comme par le LOF. La forêt les nomme « Fuzzy ». | Corrigé le 2026-12-24 dans le rapport (nouvelle version, hors dépôt). README de la branche `claude/amazing-boyd-71ba59` : correction demandée à sa session. **Le rapport du 2026-12-16 déjà envoyé contient l'erreur** : mail de correction à envoyer par l'équipe. Les 2 PDF de `docs/` ne contenaient pas cette phrase, mais ne citaient que Fuzzy comme attaque inconnue : complétés le 2026-12-24. |
| « 0 fausse alerte / min pour DoS, Gear et RPM » | Vrai pour la **forêt seule** (notebook 03). Le **système complet** fait 0,36 / min sur DoS (2 fausses alertes du LOF). | Corrigé le 2026-12-24 : 2 PDF de `docs/`, `docs/CONTEXT.md`, `docs/EXPLICATION_PROJET.md`, `docs/README_PROJET.md`, `docs/analyse_complete_colab.md`, rapport, texte oral, brouillons de mails. Les autres `docs/analyse_*.md` citent les chiffres du notebook 03 : vrais pour la forêt seule. |
| « 0 à 0,16 fausse alerte / min au maximum » | Pour le système complet : DoS 0,36, Fuzzy 0,16, Gear 0, RPM 0 ; 0,16 / min sur l'ensemble du test. | Corrigé le 2026-12-24 (mêmes fichiers). Le rapport déjà envoyé le contient : même mail de correction. Écran d'accueil de l'app (`app.py`) corrigé le 2026-12-25, dans `main` depuis la fusion du même jour. |
| « LOF entraîné sur 12 963 fenêtres normales uniques » | 12 963 fenêtres, dont 44,2 % de doublons : le modèle final utilise **7 236** fenêtres uniques. | corrigé dans `docs/analyse_notebooks_colab.md` le 2026-12-24 |
| « La forêt rate Gear et RPM inconnues » | Elle sonne (99,1 % et 99,7 % des fenêtres), mais avec le mauvais nom. Seul Fuzzy inconnu lui échappe (0/48). | — |
| « AUC-PR 0,9999, donc le modèle est parfait » | La base du hasard est d'environ 0,60 sur ces fenêtres. HCRL est un jeu facile et l'AUC-PR départage peu. | — |
| « 48/48 » et « 67,4 % » se contredisent | 48/48 = épisodes ; 67,4 % = fenêtres. Toujours dire le niveau de mesure. | — |

## Pièges de méthode

- **Ne jamais régler un seuil en regardant le test**, même pour réduire les fausses alertes Fuzzy ou
  DoS. On règle sur la validation (lignes 1 200 000 → 1 600 000), puis on mesure une fois sur le test.
- **Ne jamais réentraîner ni réenregistrer** `models/autocan_ids.joblib`. Pour un essai, entraîner une
  forêt temporaire en mémoire (comme `scripts/attaques_inconnues.py`).
- **Un seul véhicule** : ne jamais dire que le système marche sur toutes les voitures.
- Ne pas dire que le projet est **terminé** tant qu'il ne l'est pas.

## Pièges techniques

- **Fausse alerte de démarrage** : quand on analyse une tranche (par exemple à partir de la ligne
  1 600 000), la première apparition de chaque identifiant a `dt_same_id = −1`. La forêt peut alors
  voir une attaque dans la **toute première fenêtre**. Vu sur RPM (test, t = 0, 19 messages suspects).
  - Piste de correction : ne pas compter comme suspecte la première apparition d'un identifiant
    **connu** (dans `B["period"]`).
  - Ne surtout pas l'appliquer aux identifiants inconnus : c'est ainsi que Fuzzy est détecté.
  - Mesurer l'effet sur la validation.
- Les scripts calculent les variables de temps sur les 2 M lignes complètes, puis découpent. L'app,
  elle, lit seulement la tranche. D'où une fausse alerte RPM d'écart entre les deux.
- `scikit-learn` doit rester en 1.6.1, sinon le modèle peut ne pas se charger ou changer de résultats.
- **Vercel ne fait pas tourner Streamlit.**
- Console Windows en cp1252 : `print` d'accents ou de symboles plante sans `PYTHONIOENCODING=utf-8`.
  Avec `python -I`, cette variable est ignorée : utiliser `sys.stdout.reconfigure(encoding="utf-8")`.
- Outils absents sur le PC de l'équipe : `pandoc`, LibreOffice. Word est installé : conversion
  `.docx` → PDF possible via Word (PowerShell, objet COM).
- Les copies de travail des sessions parallèles sont dans `.claude/worktrees/` (ignoré par git) ;
  `git stash` est partagé entre elles.
- **Le dépôt est public** : rien de privé dans le code, les docs ou ce second brain.
