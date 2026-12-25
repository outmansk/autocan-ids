# Résumé des nouvelles évaluations (AutoCAN IDS)

Tous les chiffres viennent des scripts de `scripts/`. Le modèle `models/autocan_ids.joblib` n'a pas été
modifié. Les réglages (k = 6, seuil LOF = 13,42) ont été choisis sur la validation ; le test n'a servi
qu'à mesurer, jamais à régler. Unité : la fenêtre de 100 ms. Validation = lignes 1,2 M → 1,6 M,
test = lignes 1,6 M → 2 M de chaque fichier HCRL.

## 1. Courbe précision-rappel sur la validation — `scripts/courbe_pr_validation.py`

- AUC-PR du modèle hybride (forêt OU LOF), 4 fichiers ensemble : **0,9999**
  (forêt seule 0,9999, LOF seul 0,9997). Par fichier : DoS 0,9998, Fuzzy, Gear, RPM 0,9999.
- Attention : 60 % des fenêtres de validation contiennent une attaque, donc un modèle au hasard aurait
  déjà une AUC-PR d'environ 0,60. Les données HCRL sont faciles ; l'AUC-PR seule ne départage pas grand-chose.
- Point retenu (k = 6, seuil 13,42) : précision **99,98 %**, rappel **99,56 %**, 1 fausse alerte en
  18,4 min (**0,054 / min**, objectif 0,05).
- Sur la grille k × seuil LOF, k = 4 donne un rappel un peu plus haut (99,85 %) mais 5 fausses alertes
  (0,27 / min) : k = 6 reste le bon compromis pour l'objectif de fausses alertes.
- Fichiers : `courbe_pr_validation.csv`, `grille_k_lof_validation.csv`, `auc_pr_validation.csv`,
  `courbe_pr_validation.html` (graphique). La courbe est aussi dans l'onglet Évaluation de l'app.

## 2. Référence simple « plus de X messages en 100 ms » — `scripts/reference_debit.py`

- X réglé sur la validation (plus petit X avec au plus 0,05 fausse alerte / min) : **X = 198**
  (une fenêtre normale contient 185 messages en médiane, 198 au maximum).
- Validation : rappel **16 %** (0 fausse alerte) contre 99,6 % pour le modèle. AUC-PR du compteur : 0,57,
  pas mieux que le hasard.
- Test, X figé : rappel **22 %** (DoS 6 %, Fuzzy 4 %, Gear 50 %, RPM 61 %) contre 99,3 % pour le modèle.
- Raison : pendant une attaque le bus est saturé, le nombre de messages par fenêtre augmente peu.
  Le modèle apporte donc beaucoup plus qu'un simple compteur.

## 3. Intervalles de confiance par bootstrap des épisodes (test) — `scripts/bootstrap_episodes.py`

2 000 tirages des épisodes avec remise, IC à 95 %.

| Attaque | Épisodes détectés | IC 95 % exact (Clopper-Pearson) | Rappel fenêtres | IC 95 % bootstrap |
|---|---|---|---|---|
| DoS | 45 / 45 | 92,1 % – 100 % | 99,56 % | 99,29 % – 99,81 % |
| Fuzzy | 48 / 48 | 92,6 % – 100 % | 98,50 % | 97,82 % – 99,05 % |
| Gear | 33 / 33 | 89,4 % – 100 % | 99,82 % | 99,56 % – 100 % |
| RPM | 31 / 31 | 88,8 % – 100 % | 99,91 % | 99,73 % – 100 % |
| **4 fichiers** | **157 / 157** | **97,7 % – 100 %** | **99,28 %** | **99,02 % – 99,51 %** |

Tous les épisodes sont détectés, donc le bootstrap du taux d'épisodes donne [100 % ; 100 %] ;
l'intervalle exact dit plus honnêtement qu'avec 157 épisodes on peut seulement garantir ≥ 97,7 %.

## 4. Cinq erreurs réelles du test — `scripts/erreurs_test.py` → `erreurs_test.md`

Sur le test : 3 fausses alertes (2 DoS, 1 Fuzzy) et 49 fenêtres d'attaque manquées (sur 6 774).
- 2 fausses alertes (fichier DoS) : trafic normal, mais des messages qui reviennent après une longue
  absence ou arrivent en avance → score LOF 63 et 22 (seuil 13,42). C'est le LOF qui se trompe.
- 3 attaques manquées : des fenêtres où l'enregistrement est presque vide (17 à 19 messages au lieu de
  ~185) avec 5 à 7 messages d'attaque, juste sous k = 6 ; et une fenêtre Gear en bord d'épisode avec
  1 seul message injecté (LOF 12,75, juste sous le seuil).
- 2 fausses alertes DoS sur 5,6 min de test font 0,36 / min sur ce fichier : à signaler, les docs
  donnaient 0,0 pour DoS (c'était la forêt seule).

## 5. Gear et RPM comme attaques inconnues — `scripts/attaques_inconnues.py`

Forêt temporaire entraînée sans l'attaque (mêmes réglages que le notebook 04, gardée en mémoire,
jamais enregistrée), LOF du modèle inchangé, test de l'attaque mise de côté.

| Attaque inconnue | Forêt sans elle | LOF | Hybride | Fausses alertes |
|---|---|---|---|---|
| Gear | 33/33 épisodes, rappel 99,1 % | 33/33, 99,7 % | 33/33, 99,7 % | 0 |
| RPM | 31/31, 99,7 % | 31/31, 99,9 % | 31/31, 99,9 % | 0 |
| Fuzzy (contrôle) | 0/48, 0 % | 48/48, 67,4 % | 48/48, 67,4 % | 0,16 / min |

Le contrôle Fuzzy redonne exactement les chiffres du notebook (0/48 et 48/48) : la méthode est fidèle.
Gear et RPM restent détectés même inconnus. Mais la forêt les annonce comme « Fuzzy » (99 % des fenêtres) :
elle détecte l'injection, pas le bon type. Fuzzy reste le cas difficile.

## 6. Interface — onglet Évaluation (`app.py`)

Ajouts : nombre d'épisodes détectés, courbe précision-rappel du fichier analysé avec AUC-PR et le
réglage courant en losange, et la courbe de validation HCRL (modèle contre compteur de messages).

## Relancer

```
.venv\Scripts\python.exe scripts\courbe_pr_validation.py
.venv\Scripts\python.exe scripts\reference_debit.py
.venv\Scripts\python.exe scripts\bootstrap_episodes.py
.venv\Scripts\python.exe scripts\erreurs_test.py
.venv\Scripts\python.exe scripts\attaques_inconnues.py Gear RPM Fuzzy
```

Les CSV HCRL sont cherchés dans un dossier `data/` au-dessus du projet (ou la variable `AUTOCAN_DATA`).
Le premier lancement crée un cache Parquet dans `data/cache_autocan/` (environ 30 s).
