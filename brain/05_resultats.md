# 05 — Résultats (tous les chiffres, avec leur source)

**Avant de citer un chiffre, dire son niveau de mesure :**
- **message**, **fenêtre de 100 ms** ou **épisode d'attaque** (une attaque complète) ;
- **forêt seule** ou **système complet** (forêt OU LOF, ce que fait l'app).

Deux chiffres de niveaux différents ne se contredisent pas : par exemple, 67,4 % des fenêtres et
48 épisodes sur 48 décrivent la même expérience.

## A. Système complet (forêt OU LOF) sur le test — le résultat de l'app

Test = lignes 1 600 000 → 2 000 000 de chaque fichier ; k = 6, seuil LOF = 13,42.

| Fichier | Durée | Fenêtres d'attaque | Manquées | Rappel (fenêtres) | Fausses alertes | Fausses alertes / min | Épisodes détectés |
|---|---:|---:|---:|---:|---:|---:|---:|
| DoS | 336,4 s | 2 058 | 9 | 99,56 % | 2 (LOF) | **0,36** | 45 / 45 |
| Fuzzy | 383,4 s | 2 465 | 37 | 98,50 % | 1 | 0,16 | 48 / 48 |
| Gear | 207,1 s | 1 140 | 2 | 99,82 % | 0 | 0 | 33 / 33 |
| RPM | 201,3 s | 1 111 | 1 | 99,91 % | 0 (*) | 0 | 31 / 31 |
| **Total** | 18,8 min | 6 774 | 49 | **99,28 %** | 3 | 0,16 | **157 / 157** |

(*) Une fausse alerte RPM de plus apparaît si l'on lit la tranche comme l'app : c'est la toute première
fenêtre (t = 0), un défaut de démarrage décrit dans [`08_pieges.md`](08_pieges.md).

Sources : `resultats/RESUME.md` (scripts `bootstrap_episodes.py` et `erreurs_test.py`), et deux
vérifications faites avec `analyse()` (2026-12-08 et 2026-12-24).

**Qui détecte quoi** (fenêtres d'attaque du test, 2026-12-08) :

| Fichier | Les deux | Forêt seule | LOF seul | Aucun |
|---|---:|---:|---:|---:|
| DoS | 1 706 | 340 | 3 | 9 |
| Fuzzy | 1 658 | 766 | 4 | 37 |
| Gear | 1 136 | 1 | 1 | 2 |
| RPM | 1 108 | 0 | 2 | 1 |

Sur les attaques connues, la forêt fait presque tout le travail. Le LOF rattrape quelques fenêtres,
surtout au début des attaques. De vrais exemples sont dans `docs/EXEMPLES_REELS_FORET_LOF.md`.

**Épisodes d'alerte affichés par l'app** (tranche lue comme l'app, k = 6, seuil 13,42 ; colonne
« Vérification », calcul `autocan_core.verifier_episodes`, vérifié le 2026-12-29) :

| Fichier | Épisodes d'alerte | Dont fausses alertes |
|---|---:|---:|
| DoS | 46 | 1 (t = 86,1 s, LOF seul ; l'autre fenêtre fausse, à 227,9 s, est collée à une attaque) |
| Fuzzy | 48 | 0 (sa fenêtre fausse est collée à une attaque) |
| Gear | 33 | 0 |
| RPM | 32 | 1 (t = 0, défaut de démarrage, voir `08_pieges.md`) |

## B. Forêt seule sur le test (notebook 03, k = 6)

| Attaque | Rappel (fenêtres) | Fausses alertes / min | Type correct |
|---|---:|---:|---:|
| DoS | 99,4 % | 0,0 | 100 % |
| Fuzzy | 98,3 % | 0,16 | 100 % |
| Gear | 99,7 % | 0,0 | 100 % |
| RPM | 99,7 % | 0,0 | 100 % |

**Attention** : le « 0 fausse alerte / min » de DoS vaut pour la **forêt seule**. Le système complet
fait 0,36 / min sur DoS, à cause du LOF (tableau A).

Au niveau du message (notebook 03, test, précision / rappel) : Normal 0,999 / 0,990 ; DoS 1,000 /
1,000 ; Fuzzy 0,968 / 0,980 ; Gear 0,933 / 0,995 ; RPM 0,913 / 0,995 ; exactitude 0,990.

## C. Attaques inconnues (« zero-day »)

La forêt est réentraînée **sans** une attaque, puis testée sur cette attaque.
Le LOF reste celui du modèle final, qui n'a vu aucune attaque.

**Par épisode** (notebook 04, cellule 10 ; délai médian 0 ms, délai maximal 100 ms) :

| Attaque inconnue | Forêt sans elle | LOF | Hybride |
|---|---:|---:|---:|
| DoS | 45 / 45 | 45 / 45 | 45 / 45 |
| Fuzzy | **0 / 48** | **48 / 48** | 48 / 48 |
| Gear | 33 / 33 | 33 / 33 | 33 / 33 |
| RPM | 31 / 31 | 31 / 31 | 31 / 31 |

**Par fenêtre** (rappel) :

| Attaque inconnue | Forêt sans elle | LOF | Isolation Forest | Hybride forêt + LOF | Source |
|---|---:|---:|---:|---:|---|
| Fuzzy | 0 % | 67,4 % | 10,8 % | 67,4 % | notebook 04 |
| DoS | 59,4 % | 83 % | 15,8 % | 86 % | notebook 04 |
| Gear | 99,1 % | 99,7 % | — | 99,7 % | `scripts/attaques_inconnues.py` |
| RPM | 99,7 % | 99,9 % | — | 99,9 % | `scripts/attaques_inconnues.py` |

À savoir :
- Pour Gear et RPM inconnues, la forêt **sonne** mais les appelle « Fuzzy » dans 99 % des fenêtres.
  Elle détecte l'injection, pas le bon type.
- **Fuzzy inconnu est le seul vrai cas difficile** : sans le LOF, la forêt ne voit rien.
- Contrôle : le script redonne exactement les chiffres Fuzzy du notebook (0/48 et 48/48).

## D. Validation : courbe précision-rappel et AUC-PR (`scripts/courbe_pr_validation.py`)

- AUC-PR du système complet, 4 fichiers ensemble : **0,9999** (forêt seule 0,9999, LOF seul 0,9997).
- **Base du hasard ≈ 0,60** : 60 % des fenêtres de validation contiennent une attaque. L'AUC-PR seule
  départage donc peu de choses : le jeu HCRL est « facile ».
- Point de réglage (k = 6, seuil 13,42) : précision **99,98 %**, rappel **99,56 %**, 1 fausse alerte
  en 18,4 min (**0,054 / min** ; objectif 0,05).
- k = 4 donnerait un rappel de 99,85 % mais 5 fausses alertes (0,27 / min) : k = 6 reste le bon compromis.
- Graphique : `resultats/courbe_pr_validation.html`, et l'onglet Évaluation de l'app.

## E. Références à battre

| Référence | Résultat | Source |
|---|---|---|
| « Toujours normal » (`DummyClassifier`) | rappel 0 % ; exactitude ≈ 81 % sur le test DoS (19,1 % d'attaques) | notebook 02 |
| « Alerte si plus de X messages en 100 ms », X = 198 réglé sur la validation | rappel 16 % en validation ; 22 % sur le test (DoS 6 %, Fuzzy 4 %, Gear 50 %, RPM 61 %) ; AUC-PR 0,57 (pas mieux que le hasard) | `scripts/reference_debit.py` |
| Modèle (système complet) | rappel 99,3 % sur le test | tableau A |

Pendant une attaque, le bus est saturé : le nombre de messages par fenêtre augmente peu. Un simple
compteur ne suffit donc pas.

## F. Incertitude (`scripts/bootstrap_episodes.py`, test, 2 000 tirages)

| Attaque | Épisodes détectés | IC 95 % exact (Clopper-Pearson) | Rappel fenêtres | IC 95 % bootstrap |
|---|---:|---|---:|---|
| DoS | 45 / 45 | 92,1 % – 100 % | 99,56 % | 99,29 % – 99,81 % |
| Fuzzy | 48 / 48 | 92,6 % – 100 % | 98,50 % | 97,82 % – 99,05 % |
| Gear | 33 / 33 | 89,4 % – 100 % | 99,82 % | 99,56 % – 100 % |
| RPM | 31 / 31 | 88,8 % – 100 % | 99,91 % | 99,73 % – 100 % |
| **Total** | **157 / 157** | **97,7 % – 100 %** | **99,28 %** | **99,02 % – 99,51 %** |

Avec 157 épisodes, on peut seulement garantir un taux d'épisodes détectés d'au moins 97,7 %.

## G. Erreurs analysées (`scripts/erreurs_test.py` → `resultats/erreurs_test.md`)

Sur le test : 3 fausses alertes et 49 fenêtres d'attaque manquées (sur 6 774).
- **2 fausses alertes DoS** (t = 86,1 s et 227,9 s) : trafic normal, mais des messages qui reviennent
  après une longue absence (environ 3,7 s) ou arrivent en avance. Scores LOF 22,2 et 63,1. C'est le
  LOF qui se trompe : un problème de **modèle**.
- **Attaques manquées** : des fenêtres presque vides (17 à 19 messages au lieu de 185) avec 5 à 7
  messages d'attaque, juste sous k = 6 ; et une fenêtre Gear en bord d'épisode avec 1 seul message
  injecté (score LOF 12,75, juste sous le seuil). C'est un problème de **données et de fenêtrage**
  (bords d'attaque, enregistrement creux).

## H. Essais du notebook 02 (binaire, 500 000 lignes DoS et Gear)

- Variables sans octets (B) : DoS rappel 100 %, F1 100 %, 0,82 µs par message ; Gear rappel 98,3 %, F1 95,9 %.
- Variables de temps seules (C) : 445 fausses alertes en 92 s sur DoS (trop).
- Gear B au niveau du message : 1 280 faux positifs en 49 s, mais 99 % dans des fenêtres d'attaque.
- Seuil de probabilité seul (taux de faux positifs ≤ 0,1 %) : rappel Gear 72 %, insuffisant. D'où le
  filtrage par fenêtre.

## I. Vitesse

Environ **0,8 µs par message** pour la forêt (notebook 02, variables B, DoS).
