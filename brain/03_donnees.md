# 03 — Les données

## Source

Jeu **HCRL Car-Hacking** (Hacking and Countermeasure Research Lab) : trafic CAN réel d'**un seul
véhicule**, avec des attaques injectées. Pas de données personnelles.

Les 4 fichiers sont dans `../data/` (hors dépôt, trop gros pour GitHub).

| Fichier | Lignes au total | Attaques dans les 2 M premières lignes | Ce que fait l'attaque |
|---|---:|---:|---|
| `DoS_dataset.csv` | 3 665 771 | 21,8 % | inondation : identifiant 0x000 (que des zéros) environ toutes les 0,3 ms |
| `Fuzzy_dataset.csv` | 3 838 860 | 17,9 % | identifiants et données au hasard |
| `gear_dataset.csv` | 4 443 142 | 16,8 % | faux messages de rapport de boîte (identifiant 0x43F) |
| `RPM_dataset.csv` | 4 621 702 | 17,3 % | faux messages de régime moteur (identifiant 0x316), environ toutes les 1 ms |

Sources : nombre de lignes vérifié le 2026-12-02 ; % d'attaques = sortie du notebook 03 ; exemples
d'identifiants vérifiés sur de vrais messages (`docs/EXEMPLES_REELS_FORET_LOF.md`).

## Format d'une ligne

`horodatage, identifiant (hexa), DLC, octet0 … octet7, drapeau`

- Drapeau `R` = normal, `T` = attaque (injecté).
- Si le DLC est inférieur à 8, il y a moins d'octets et le drapeau est en colonne 3 + DLC
  (géré par `read_can`).

## Ce qu'on utilise

1. Les **2 000 000 premières lignes** de chaque fichier, soit 8 millions de messages au total.
   - La raison n'est pas écrite dans les notebooks. Hypothèse : la mémoire de Colab, et le même poids
     pour chaque attaque.
2. **Tri par temps**. Vérifié le 2026-12-02 : aucun message dans le désordre dans les 2 M premières
   lignes, et aucune ligne après 2 M n'est plus ancienne. Prendre les 2 M premières lignes revient
   donc à prendre le début de l'enregistrement.
3. **Découpage chronologique dans chaque fichier** :

| Partie | Lignes | Rôle |
|---|---|---|
| Entraînement (60 %) | 0 → 1 200 000 | la forêt et le LOF apprennent |
| Validation (20 %) | 1 200 000 → 1 600 000 | on règle k, le seuil LOF et la référence |
| Test (20 %) | 1 600 000 → 2 000 000 | on mesure, une seule fois |

4. Les 4 parties « entraînement » sont regroupées pour entraîner **une seule forêt** (5 classes).
5. Tout ce qui apprend se calcule **sur l'entraînement uniquement** : la période normale et la longueur
   habituelle de chaque identifiant, la normalisation et le LOF. Le LOF n'apprend que sur les fenêtres
   **sans aucune attaque**. Vérifié dans le code du notebook 04.

Les lignes **après 2 000 000** n'ont jamais servi, ni à apprendre ni à tester. Elles peuvent servir de
second test. Un essai a été fait sur RPM, lignes 3 000 000 → 3 400 000 : rappel 99,82 %, 0 fausse
alerte (fichier `docs/verification_autocan_v1.csv`, non suivi par git, à confirmer avant de le citer).

## Messages d'entraînement par classe (notebook 03)

| Normal | DoS | Fuzzy | Gear | RPM |
|---:|---:|---:|---:|---:|
| 3 909 151 | 260 490 | 223 152 | 203 969 | 203 238 |

Le déséquilibre est compensé par `class_weight="balanced_subsample"` (voir `04_modele.md`).

## Profil du trafic normal

- Une fenêtre normale de 100 ms contient environ **185 messages** (médiane), au plus 198, venant de
  **24 identifiants**.
- **27 identifiants** sont connus (dictionnaire appris sur le trafic normal d'entraînement).
- 2 375 274 messages normaux d'entraînement donnent 12 963 fenêtres normales, dont 44,2 % en double.
  Il reste **7 236 fenêtres uniques**, qui sont celles du LOF (notebook 04, cellules 1, 3 et 8).

## Durées

- Validation : environ **18 minutes** au total pour les 4 fichiers.
- Test : DoS 336,4 s, Fuzzy 383,4 s, Gear 207,1 s, RPM 201,3 s, soit **18,8 minutes**.
