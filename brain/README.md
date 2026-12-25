# Second brain — AutoCAN IDS

Ce dossier contient tout ce qu'un agent IA (ou un humain) doit savoir pour reprendre le projet **sans
relire l'historique des conversations**. C'est la **source de vérité** : si un autre document dit autre
chose, c'est ce dossier qui a raison, et l'autre document est à corriger.

Dernière mise à jour complète : 2026-12-24.

## Ordre de lecture (10 minutes)

1. [`01_projet.md`](01_projet.md) — le but, le contexte, l'équipe, la grille de l'encadrante, l'échéance.
2. [`07_etat_et_priorites.md`](07_etat_et_priorites.md) — où on en est, quoi faire maintenant.
3. [`08_pieges.md`](08_pieges.md) — les erreurs déjà faites, à ne pas refaire.
4. Puis selon la tâche : code → `02`, données → `03`, modèle → `04`, chiffres → `05`,
   « pourquoi on a fait ça » → `06`, vocabulaire → `09`, historique → `10`.

## Carte

| Fichier | Contenu |
|---|---|
| [`01_projet.md`](01_projet.md) | Problème, ce que fait le système, contexte académique, grille de l'encadrante |
| [`02_architecture.md`](02_architecture.md) | Chaîne de traitement, fichiers, fonctions, contenu du modèle, interface |
| [`03_donnees.md`](03_donnees.md) | Jeu HCRL, format, découpage 60/20/20, faits vérifiés sur les fichiers |
| [`04_modele.md`](04_modele.md) | Forêt aléatoire, règle k = 6, LOF, seuil 13,42 : comment ils marchent et ont été réglés |
| [`05_resultats.md`](05_resultats.md) | Tous les chiffres, avec leur niveau de mesure et leur source |
| [`06_decisions.md`](06_decisions.md) | Journal des décisions : quoi, pourquoi, source |
| [`07_etat_et_priorites.md`](07_etat_et_priorites.md) | État par point de la grille, branches, priorités, questions ouvertes |
| [`08_pieges.md`](08_pieges.md) | Erreurs déjà faites, chiffres à ne plus utiliser, pièges techniques |
| [`09_glossaire.md`](09_glossaire.md) | Vocabulaire expliqué simplement |
| [`10_journal.md`](10_journal.md) | Ce qui a été fait, session par session, avec dates |

## Règles d'écriture

- **Une information à un seul endroit.** Ailleurs, on met un lien.
- **Chaque chiffre a sa source** : notebook et cellule, script, ou fichier de `resultats/`.
- **Dire le niveau de mesure** d'un chiffre : message, fenêtre de 100 ms ou épisode d'attaque ;
  forêt seule ou système complet (forêt OU LOF). Sinon les chiffres semblent se contredire.
- **Dates absolues** (AAAA-MM-JJ), jamais « hier » ou « la semaine prochaine ».
- Distinguer **vérifié**, **à vérifier** et **hypothèse**.
- **Rien de privé** : le dépôt est public.
- Français simple, phrases courtes.

## Mise à jour en fin de session

1. `07_etat_et_priorites.md` : cocher ce qui est fait, ajouter ce qui a été découvert.
2. `10_journal.md` : une ligne datée (quoi, où, résultat).
3. Si besoin : `05` (nouveau chiffre + source), `06` (nouvelle décision), `08` (nouvelle erreur ou piège).

## Documents détaillés (pour les humains)

- [`../docs/EXPLICATION_PROJET.md`](../docs/EXPLICATION_PROJET.md) — explication complète et pédagogique.
- [`../docs/EXEMPLES_REELS_FORET_LOF.md`](../docs/EXEMPLES_REELS_FORET_LOF.md) — vrais exemples où un seul détecteur sonne.
- [`../resultats/RESUME.md`](../resultats/RESUME.md) — nouvelles évaluations (courbe précision-rappel,
  référence, incertitude, erreurs, attaques inconnues).
- `../docs/analyse_*.md` — anciennes analyses des notebooks. Certains chiffres y sont incomplets ou
  faux : vérifier dans `05_resultats.md` et `08_pieges.md`.
