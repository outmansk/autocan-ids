# 04 — Le modèle : forêt aléatoire, k = 6, LOF, seuil 13,42

Réglages lus dans `models/autocan_ids.joblib` (vérifiés le 2026-12-06) et dans le code des notebooks
03 et 04.

## 1. La forêt aléatoire — elle juge chaque message

**Entrées** : 4 variables par message.
- `can_id` : identifiant de l'envoyeur.
- `dlc` : nombre d'octets de données.
- `dt_same_id` : temps depuis le dernier message du même identifiant (−1 pour sa première apparition).
- `dt_prev` : temps depuis le message précédent, tous identifiants confondus.

Les octets de données ne sont pas utilisés (choix « B_sans_octets » du notebook 02).

**Réglages** : 50 arbres, critère de Gini, profondeur libre, au moins 3 messages par feuille.
Chaque arbre apprend sur un tirage de 300 000 messages et regarde 2 variables au hasard à chaque
nœud (`max_features="sqrt"`). Le poids de chaque classe vaut `n / (5 × n_classe)`
(`class_weight="balanced_subsample"`) : une erreur sur un message d'attaque coûte environ 15 fois
plus qu'une erreur sur un message normal.

**Décision** : chaque arbre donne une proportion par classe ; la forêt fait la moyenne et garde la
classe la plus probable (0 Normal, 1 DoS, 2 Fuzzy, 3 Gear, 4 RPM).

**Pourquoi ça marche** :
- DoS : l'identifiant 0x000 n'existe pas dans le trafic normal et arrive toutes les 0,3 ms.
- Gear et RPM : l'identifiant est normal, mais `dt_same_id` est beaucoup trop petit (0x316 : 10 ms
  normalement, environ 1 ms pendant l'attaque).
- Fuzzy : des identifiants jamais vus (`dt_same_id = −1`).

**Limite** : la forêt ne connaît que 5 réponses. Une attaque nouvelle est rangée dans une classe
connue, ou dans « Normal ».

## 2. La règle k = 6 — filtre de persistance

```
susp_rf(fenêtre) = nombre de messages de la fenêtre classés ≠ Normal
alerte_forêt     = susp_rf ≥ k        avec k = 6
```

**Pourquoi** : au niveau du message, la forêt se trompe parfois (Gear : 1 280 faux positifs en 49 s
dans le notebook 02). Mais ces erreurs sont isolées, alors qu'une vraie attaque produit beaucoup de
messages suspects d'affilée.

**Comment 6 a été choisi** (notebook 03, sur la validation) :
1. On a essayé k = 1 à 20.
2. On a gardé le **plus petit k** avec au plus 0,1 fausse alerte par minute.

Résultat : k = 6, avec 0 fausse alerte et un rappel de 99,3 % pour la forêt seule. Avec les seules
variables de temps, il aurait fallu k = 10.

## 3. Le LOF — il juge la fenêtre entière

**Entrées** : 6 variables par fenêtre de 100 ms.

| Variable | Calcul |
|---|---|
| `n_msgs` | nombre de messages |
| `n_ids` | nombre d'identifiants différents |
| `n_unknown` | messages dont l'identifiant n'est pas parmi les 27 connus |
| `frac_early` | part des messages arrivés à moins de 0,5 × leur période normale |
| `n_dlc_bad` | messages dont la longueur n'est pas l'habituelle |
| `min_ratio` | plus petit `dt_same_id / période` de la fenêtre |

**Normalisation** : `StandardScaler` appris sur les fenêtres normales. Dans le trafic normal,
`n_unknown`, `frac_early` et `n_dlc_bad` valent toujours 0 : leur écart-type est nul et scikit-learn
garde alors une échelle de 1. Chaque message inconnu ou trop rapide éloigne donc la fenêtre
directement de la zone normale.

**Entraînement** : `LocalOutlierFactor(n_neighbors=30, novelty=True)`, distance euclidienne, sur
**7 236 fenêtres normales uniques**. Le LOF ne voit aucune attaque.

**Calcul**, pour une fenêtre p et ses 30 plus proches voisines normales :

```
k-distance(o)    = distance de o à sa 30e voisine
reach-dist(p, o) = max(k-distance(o), d(p, o))
lrd(p)           = 1 / moyenne des reach-dist(p, o)        (densité locale)
LOF(p)           = moyenne des lrd(o) / lrd(p)
```

- LOF ≈ 1 : la fenêtre ressemble à ses voisines (normale).
- LOF ≫ 1 : elle est dans une zone bien moins dense (anomalie).

**Score utilisé** : `score_lof = −decision_function = LOF − 1,5` (décalage de scikit-learn avec
`contamination="auto"`). Les fenêtres normales de validation ont un score médian de −0,49 (LOF ≈ 1).

## 4. Le seuil 13,42

```
alerte_LOF = score_lof > 13,42     ⇔     LOF > 14,92
```

On sonne quand la fenêtre est environ **15 fois moins dense** que ses voisines normales.

**Comment il a été choisi** (notebook 04, sur la validation) :
1. On calcule le score de toutes les fenêtres normales de validation (4 fichiers, environ 18 min).
2. On autorise `max_fp = int(0,1 × 18) = 1` fausse alerte.
3. Le seuil vaut le **2e plus grand score normal** : au plus une fenêtre normale le dépasse.

Les scores normaux de validation valent 10,28 au quantile 99,9 % et 48,68 au maximum.

Premier essai raté : sans retirer les doublons, beaucoup de distances valaient 0, les densités
devenaient infinies, et le seuil obtenu était 6 792 380,99, ce qui est absurde. D'où le retrait des
doublons.

## 5. L'assemblage

```
alerte = alerte_forêt OU alerte_LOF
type   = classe de la forêt si elle sonne, sinon « Inconnue (anomalie) »
```

Les fenêtres en alerte séparées d'au plus 2 fenêtres sont regroupées en **épisodes**
(`alert_episodes`, gap = 2).

**À retenir** :
- La forêt est un **classifieur supervisé** (il apprend sur des exemples étiquetés), qui juge
  **par message** et reconnaît les attaques connues.
- Le LOF est un **détecteur de nouveauté non supervisé** (il n'apprend que le normal), qui juge
  **par fenêtre** et repère ce qui sort de l'ordinaire.
- Les deux seuils ont été réglés sur la validation, pour environ 0,1 fausse alerte par minute.
