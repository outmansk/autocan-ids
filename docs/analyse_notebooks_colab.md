# 📓 Analyse des 4 Notebooks Colab — AutoCAN IDS

> Documentation exhaustive du code, des expériences et des outputs réels des 4 notebooks Google Colab ayant permis d'entraîner et d'évaluer le système **AutoCAN IDS**.

---

## 🔗 Liens d'accès direct

| Notebook | Lien Colab | Rôle principal |
|:---|:---:|:---|
| **Dossier Drive complet** | [📁 Ouvrir dans Google Drive](https://drive.google.com/drive/u/0/folders/1sspQo9zaZBq56QyEJr3PuC39p9AtmVHS) | Racine du projet Colab, données et modèles |
| **Notebook 01** | [📓 01_chargement_exploration.ipynb](https://colab.research.google.com/drive/1odYwAjmj-E72LfdOY_rhb7kvPfEQudxu) | Ingestion des données, features temporelles & EDA |
| **Notebook 02** | [📓 02_modeles.ipynb](https://colab.research.google.com/drive/14pJ_u9YYqwSwpvsw0n-wAJOmUeChO8YD) | Comparaison binaire Baseline / Arbre / Forêt (DoS & Gear) |
| **Notebook 03** | [📓 03_multiclasse_fenetres.ipynb](https://colab.research.google.com/drive/1zKYR_iIzNUST6Hg6cfoCJ0EwEE0LkjOI) | Multi-classe 5 classes, fenêtrage 100 ms & optimisation de $k$ |
| **Notebook 04** | [📓 04_attaque_inconnue_LOF.ipynb](https://colab.research.google.com/drive/1ym25VoVvCu70f90-o70Pc3CdLWhWgr7d) | Détection zero-day (LOF vs Isolation Forest) & export du bundle final |

---

## Vue d'ensemble : comment les 4 notebooks s'enchaînent

```
[01_chargement_exploration.ipynb](https://colab.research.google.com/drive/1odYwAjmj-E72LfdOY_rhb7kvPfEQudxu)
        │  Produit : dos_500k.parquet, gear_500k.parquet, normal_500k.parquet
        ▼
[02_modeles.ipynb](https://colab.research.google.com/drive/14pJ_u9YYqwSwpvsw0n-wAJOmUeChO8YD)
        │  Produit : resultats_v1.csv, resultats_seuil_v1.csv
        ▼
[03_multiclasse_fenetres.ipynb](https://colab.research.google.com/drive/1zKYR_iIzNUST6Hg6cfoCJ0EwEE0LkjOI)
        │  Produit : dos_2M.parquet, fuzzy_2M.parquet, gear_2M.parquet, rpm_2M.parquet
        │            choix_k_validation.csv, resultats_finaux_fenetres.csv
        ▼
[04_attaque_inconnue_LOF.ipynb](https://colab.research.google.com/drive/1ym25VoVvCu70f90-o70Pc3CdLWhWgr7d)
        │  Produit : autocan_ids.joblib ← LE MODÈLE FINAL
        │            resultats_attaque_inconnue_v2.csv, resultats_episodes.csv
        ▼
   autocan_app/ (application Streamlit locale)
```

---

## 📓 Notebook 1 — [01_chargement_exploration.ipynb](https://colab.research.google.com/drive/1odYwAjmj-E72LfdOY_rhb7kvPfEQudxu)
**Rôle : Comprendre les données, les charger, créer les premières features**  
**Lien direct :** `https://colab.research.google.com/drive/1odYwAjmj-E72LfdOY_rhb7kvPfEQudxu`

### Ce qu'il fait (cellule par cellule)

**① Monte Google Drive et localise le dataset**
```python
PROJECT = "/content/drive/MyDrive/PROJET AUTO SCAN - CAN"
ZIP = f"{PROJECT}/9) Car-Hacking Dataset.zip"
```
> Output : `✅ Zip trouvé : ... (953 Mo)`

**② Extrait uniquement les fichiers nécessaires du zip**
```python
!unzip -o -q "{ZIP}" DoS_dataset.csv gear_dataset.csv normal_run_data/... -d {DATA}
```
> Fichiers extraits : `DoS_dataset.csv (182 Mo)`, `gear_dataset.csv (220 Mo)`, `normal_run_data.txt (84 Mo)`

**③ Définit `load_attack_file()` — le parseur CSV**
Lit le format Car-Hacking. Gère le fait que l'étiquette R/T est **en position variable** (`3 + DLC`).
```python
label = raw.to_numpy()[np.arange(len(raw)), 3 + dlc]  # position dynamique !
```

**④ Définit `load_normal_file()` — le parseur TXT**
Lit le fichier `normal_run_data.txt` dont le format est différent :
```
Timestamp: 1479121434.850202  ID: 0350  000  DLC: 8  05 28 84 66 6d 00 00 a2
```

**⑤ Charge 500 000 lignes et affiche des statistiques**
```
DoS     lignes=500,000  attaques=20.9%  IDs=27  durée=442s
Gear    lignes=500,000  attaques=17.6%  IDs=26  durée=263s
Normal  lignes=500,000  attaques=0.0%   IDs=27  durée=256s
```
> **Découverte clé :** L'attaque DoS utilise l'ID `0x0`, l'attaque Gear utilise l'ID `0x43f`.

**⑥ Analyse de l'ID 0x43f (Gear Spoofing)**
```
Normal : dt_same_id moyen = 5.8 ms (période normale de ce capteur)
Attaque: dt_same_id moyen = 1.5 ms (messages injectés 4× plus vite)
```
> C'est pourquoi `dt_same_id` est une feature clé : elle capture l'accélération anormale.

**⑦ Crée `add_time_features()` — les deux délais temporels**
```python
df["dt_same_id"] = df.groupby("can_id")["timestamp"].diff().fillna(-1)
df["dt_prev"]    = df["timestamp"].diff().fillna(0)
```

**⑧ Produit la figure `attaques_dans_le_temps.png`**
Montre visuellement comment les attaques ressemblent dans le trafic.

**⑨ Sauvegarde les 3 fichiers Parquet dans le Drive**
```
dos_500k.parquet (7.1 Mo), gear_500k.parquet (7.1 Mo), normal_500k.parquet (7.3 Mo)
```

---

## 📓 Notebook 2 — [02_modeles.ipynb](https://colab.research.google.com/drive/14pJ_u9YYqwSwpvsw0n-wAJOmUeChO8YD)
**Rôle : Comparer 3 modèles × 3 jeux de features, choisir le meilleur**  
**Lien direct :** `https://colab.research.google.com/drive/14pJ_u9YYqwSwpvsw0n-wAJOmUeChO8YD`

### Ce qu'il fait

**① Découpage chronologique strict (jamais aléatoire)**
```python
def chrono_split(df, train=0.6, val=0.2):
    # Début = train, milieu = val, fin = test → aucune fuite temporelle
```
```
DoS:  train=300,000 (22.5% att.) | val=100,000 (18.2%) | test=100,000 (19.1%)
Gear: train=300,000 (17.6% att.) | val=100,000 (16.1%) | test=100,000 (18.9%)
```

**② Définit les 3 jeux de features**
```python
"A_complet":     ["can_id", "dlc", "b0".."b7", "dt_same_id", "dt_prev"]  # 12 features
"B_sans_octets": ["can_id", "dlc", "dt_same_id", "dt_prev"]              # 4 features ← RETENU
"C_temps_seul":  ["dt_same_id", "dt_prev"]                               # 2 features
```

**③ Entraîne et évalue 3 × 3 = 9 combinaisons**

Résultats sur le jeu de TEST :
| Données | Features | Modèle | Rappel | F1 | µs/msg |
|:---:|:---:|:---:|:---:|:---:|:---:|
| DoS | A_complet | Forêt | **100%** | **100%** | 1.53 |
| DoS | **B_sans_octets** | **Forêt** | **100%** | **100%** | **0.82** |
| DoS | C_temps_seul | Forêt | 97.2% | 97.4% | 2.51 |
| Gear | A_complet | Forêt | **100%** | **100%** | 1.38 |
| Gear | B_sans_octets | Forêt | 98.3% | 95.9% | 1.81 |

**④ Analyse les fausses alertes brutes (niveau trame)**
```
DoS  B_sans_octets : 0 fausses alertes en 92s → 0.0/s
DoS  C_temps_seul  : 445 fausses alertes en 92s → 4.8/s   ← trop !
Gear B_sans_octets : 1,280 fausses alertes en 49s → 26.1/s ← trop !
```
> **Découverte importante :** Les fausses alertes de Gear/B sont à 99% **dans des fenêtres d'attaque** → elles seront absorbées par le filtrage par fenêtres dans le notebook 03.

**⑤ Teste les seuils de probabilité RF**
Cherche le seuil qui respecte taux_FP ≤ 0.1% sur la validation :
```
DoS  B_sans_octets  → seuil = 0.0  (seuil par défaut, parfait)
DoS  C_temps_seul   → seuil = 0.975 (rappel = 91%)
Gear B_sans_octets  → seuil = 1.0   (rappel = 72%  ← insuffisant)
```
> **Conclusion :** Pour Gear, le seuil de probabilité seul ne suffit pas → il faut le filtrage par fenêtre.

**⑥ Produit les figures**
- `matrices_confusion_v1.png` : grille 2×3 (DoS/Gear × A/B/C)

---

## 📓 Notebook 3 — [03_multiclasse_fenetres.ipynb](https://colab.research.google.com/drive/1zKYR_iIzNUST6Hg6cfoCJ0EwEE0LkjOI)
**Rôle : Passer en multi-classe (5 classes), fenêtrage temporel, optimisation de k**  
**Lien direct :** `https://colab.research.google.com/drive/1zKYR_iIzNUST6Hg6cfoCJ0EwEE0LkjOI`

### Ce qu'il fait

**① Charge les 4 fichiers d'attaque en 2 millions de lignes chacun**
```
DoS    2,000,000 lignes | attaques 21.8% | durée 1707s
Fuzzy  2,000,000 lignes | attaques 17.9% | durée 1548s
Gear   2,000,000 lignes | attaques 16.8% | durée 1112s
RPM    2,000,000 lignes | attaques 17.3% | durée 1079s
```
> Total : **8 millions de trames** traitées

**② Crée les labels multi-classes**
```python
CLASS = {"Normal": 0, "DoS": 1, "Fuzzy": 2, "Gear": 3, "RPM": 4}
df["y"] = np.where(df.is_attack == 1, CLASS[name], 0)
```

**③ Découpage chronologique + fusion en train global**
```
Classes à l'entraînement :
Normal    3,909,151 messages
DoS         260,490
Fuzzy       223,152
Gear        203,969
RPM         203,238
```
> Le déséquilibre est géré par `class_weight="balanced_subsample"` dans la Forêt.

**④ Entraîne la Forêt multi-classe**
```python
RandomForestClassifier(n_estimators=50, max_samples=300_000,
                       min_samples_leaf=3, class_weight="balanced_subsample")
```
```
B_sans_octets entraîné en 58s
C_temps_seul  entraîné en 52s
```

**⑤ Évalue sur le test — Rapport de classification complet**
```
Config B_sans_octets :
              precision  recall  f1-score   support
Normal          0.999   0.990    0.994    1,314,466
DoS             1.000   1.000    1.000       84,650
Fuzzy           0.968   0.980    0.974       58,550
Gear            0.933   0.995    0.963       70,359
RPM             0.913   0.995    0.952       71,975
accuracy                         0.990
```

**⑥ Implémente le fenêtrage de 100ms + fonction `window_score()`**
```python
WIN = 0.1   # 100 ms
w = ((te.timestamp - te.timestamp.min()) // WIN).astype(int)
# Une fenêtre = alerte si elle contient ≥ k trames suspectes
```

**⑦ Cherche k optimal sur la validation**
Critère : FA/min ≤ 0.1 (au plus 1 fausse alerte toutes les 10 minutes)
```
B_sans_octets → k choisi = 6    (FA/min = 0.0 sur validation)
C_temps_seul  → k choisi = 10   (FA/min = 0.0 sur validation)
```
> Produit : `choix_k.png` et `choix_k_validation.csv`

**⑧ Résultats finaux sur le TEST avec k optimal**
```
B_sans_octets k=6 :
  DoS   → rappel 99.4%  FA/min 0.0  type_correct 100%
  Fuzzy → rappel 98.3%  FA/min 0.16 type_correct 100%
  Gear  → rappel 99.7%  FA/min 0.0  type_correct 100%
  RPM   → rappel 99.7%  FA/min 0.0  type_correct 100%
```
> Produit : `resultats_finaux_fenetres.csv`

---

## 📓 Notebook 4 — [04_attaque_inconnue_LOF.ipynb](https://colab.research.google.com/drive/1ym25VoVvCu70f90-o70Pc3CdLWhWgr7d)
**Rôle : Tester le LOF + produire le modèle final**  
**Lien direct :** `https://colab.research.google.com/drive/1ym25VoVvCu70f90-o70Pc3CdLWhWgr7d`

### Ce qu'il fait

**① Calcule les features de fenêtre (niveau macro)**
```python
LOF_FEATS = ["n_msgs", "n_ids", "n_unknown", "frac_early", "n_dlc_bad", "min_ratio"]
```

Comparaison normal vs attaque (extrait du tableau) :
```
         n_msgs  n_ids  n_unknown  frac_early  ...
DoS  0   177.4   24.0       0.0       0.0       ← trafic normal
     1    77.0   16.3      40.5       0.0       ← DoS (beaucoup d'IDs inconnus=0x0)
Fuzzy 0  190.6   25.1       0.0       0.0
      1  111.0   59.0      39.8       ...       ← Fuzzy (explosion du n_ids)
```

**② Entraîne le LOF uniquement sur les fenêtres normales**
```python
# 2,375,274 messages normaux → 12,963 fenêtres normales (44,2 % de doublons) → 7,236 fenêtres uniques dans le modèle final
lof = LocalOutlierFactor(n_neighbors=30, novelty=True).fit(scaler.transform(Xn))
```
> Le LOF ne voit **jamais** d'attaque à l'entraînement → détection purement comportementale.

**③ Calibre le seuil LOF sur la validation**
```python
# Seuil = au plus 0.1 FA/min sur la validation
LOF_THR = 13.422   # seuil final retenu
```
> Les scores normaux ont une médiane de **-0.49**, les attaques de **19 à 20** → bien séparés.

**④ Compare aussi avec Isolation Forest**

| Méthode | Fuzzy (inconnue) | DoS (inconnu) |
|:---:|:---:|:---:|
| Forêt seule | **0%** | 59.4% |
| **LOF** | **67.4%** | **83%** |
| Isolation Forest | 10.8% | 15.8% |
| **Hybride Forêt+LOF** | **67.4%** | **86%** |
| Hybride Forêt+Isolation Forest | 10.8% | 64.9% |

> **LOF >> Isolation Forest** pour ce problème → le choix du LOF est justifié par l'expérience.

**⑤ Évaluation par épisodes d'attaque (niveau applicatif)**
```
Fuzzy (inconnu) :
  Forêt seule   :  0/48 épisodes détectés ❌
  LOF           : 48/48 épisodes détectés ✅  délai médian 0ms
  Hybride       : 48/48 épisodes détectés ✅
```

**⑥ 🏆 Crée et sauvegarde le modèle final**
```python
# Réentraîne la Forêt sur les 4 attaques (cette fois TOUTES incluses)
rf_final = RandomForestClassifier(n_estimators=50, ...).fit(tr_all[FEATS_B], tr_all["y"])

bundle = {
    "version": "AutoCAN-IDS v1.0",
    "rf": rf_final, "feats_rf": FEATS_B, "k_rf": 6,
    "lof": lof, "scaler": scaler, "lof_feats": LOF_FEATS, "lof_thr": 13.422,
    "period": PERIOD, "dlc_usual": DLC_USUAL,
    "classes": {0:"Normal", 1:"DoS", 2:"Fuzzy", 3:"Gear", 4:"RPM"},
    ...
}
joblib.dump(bundle, path, compress=3)
```
> Output : `✅ Modèle enregistré : 8 Mo | scikit-learn 1.6.1`

---

## 🔗 Ce que chaque notebook produit dans le Drive

| Notebook | Lien direct Colab | Fichiers produits dans le Drive |
|:---|:---:|:---|
| `01_chargement_exploration` | [📓 Ouvrir Colab](https://colab.research.google.com/drive/1odYwAjmj-E72LfdOY_rhb7kvPfEQudxu) | `dos_500k.parquet`, `gear_500k.parquet`, `normal_500k.parquet`, `attaques_dans_le_temps.png` |
| `02_modeles` | [📓 Ouvrir Colab](https://colab.research.google.com/drive/14pJ_u9YYqwSwpvsw0n-wAJOmUeChO8YD) | `resultats_v1.csv`, `resultats_seuil_v1.csv`, `matrices_confusion_v1.png` |
| `03_multiclasse_fenetres` | [📓 Ouvrir Colab](https://colab.research.google.com/drive/1zKYR_iIzNUST6Hg6cfoCJ0EwEE0LkjOI) | `dos_2M.parquet`, `fuzzy_2M.parquet`, `gear_2M.parquet`, `rpm_2M.parquet`, `choix_k_validation.csv`, `resultats_fenetres_v1.csv`, `resultats_finaux_fenetres.csv`, `choix_k.png`, `confusion_multiclasse_B_sans_octets.png`, `confusion_multiclasse_C_temps_seul.png` |
| `04_attaque_inconnue_LOF` | [📓 Ouvrir Colab](https://colab.research.google.com/drive/1ym25VoVvCu70f90-o70Pc3CdLWhWgr7d) | `resultats_attaque_inconnue.csv`, `resultats_attaque_inconnue_v2.csv`, `resultats_episodes.csv`, `attaque_inconnue.png`, `attaque_inconnue_v2.png`, **`models/autocan_ids.joblib`** ← modèle final |

---

## 🏆 Les décisions clés que tu as prises

| Décision | Choix | Justification par les données |
|:---|:---:|:---|
| Jeu de features | **B_sans_octets** | 100% F1 sur DoS, bon sur Gear, 2× plus rapide que A |
| Modèle supervisé | **Random Forest** | Bat l'Arbre sur les cas difficiles |
| Seuil k | **k = 6** | Premier k avec 0 fausse alerte sur validation |
| Modèle non-supervisé | **LOF** | 6× plus fort qu'Isolation Forest sur Fuzzy inconnu |
| Fenêtre temporelle | **100 ms** | Réactivité immédiate, bruit absorbé par k |
| Découpage données | **Chronologique 60/20/20** | Évite toute fuite temporelle |
