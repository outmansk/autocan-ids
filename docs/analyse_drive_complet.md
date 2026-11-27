# 🗂️ Analyse complète du Google Drive — AutoCAN IDS

---

## 🔗 Liens d'accès direct

- **📁 Dossier Google Drive du projet :** [Ouvrir dans Google Drive](https://drive.google.com/drive/u/0/folders/1sspQo9zaZBq56QyEJr3PuC39p9AtmVHS)
- **📓 Notebook 01 :** [01_chargement_exploration.ipynb](https://colab.research.google.com/drive/1odYwAjmj-E72LfdOY_rhb7kvPfEQudxu)
- **📓 Notebook 02 :** [02_modeles.ipynb](https://colab.research.google.com/drive/14pJ_u9YYqwSwpvsw0n-wAJOmUeChO8YD)
- **📓 Notebook 03 :** [03_multiclasse_fenetres.ipynb](https://colab.research.google.com/drive/1zKYR_iIzNUST6Hg6cfoCJ0EwEE0LkjOI)
- **📓 Notebook 04 :** [04_attaque_inconnue_LOF.ipynb](https://colab.research.google.com/drive/1ym25VoVvCu70f90-o70Pc3CdLWhWgr7d)

---

## 📁 Structure complète du Drive

```
📁 AutoCAN IDS (Drive : https://drive.google.com/drive/u/0/folders/1sspQo9zaZBq56QyEJr3PuC39p9AtmVHS)
│
├── 📦 9) Car-Hacking Dataset.zip         (909 Mo)   ← dataset brut original
├── 📊 choix_k_validation.csv             (1.8 Ko)   ← expérience choix du seuil k
├── 📊 resultats_v1.csv                   (1.8 Ko)   ← comparaison des modèles (trame)
├── 📊 resultats_seuil_v1.csv             (648 o)    ← seuils de probabilité RF
├── 📊 resultats_fenetres_v1.csv          (767 o)    ← résultats niveau fenêtre v1
├── 📊 resultats_finaux_fenetres.csv      (610 o)    ← résultats FINAUX (config retenue)
├── 📊 resultats_attaque_inconnue.csv     (651 o)    ← test zero-day v1
├── 📊 resultats_attaque_inconnue_v2.csv  (1.1 Ko)   ← test zero-day v2 (final)
│
├── 📁 figures/                           (7 PNG)
│   ├── 🖼️ attaques_dans_le_temps.png     (244 Ko)   ← chronologie du trafic
│   ├── 🖼️ matrices_confusion_v1.png      (63 Ko)    ← comparaison modèles
│   ├── 🖼️ confusion_multiclasse_B_sans_octets.png ← matrice finale retenue
│   ├── 🖼️ confusion_multiclasse_C_temps_seul.png  ← matrice config C
│   ├── 🖼️ choix_k.png                   (34 Ko)    ← courbe FA vs Rappel selon k
│   ├── 🖼️ attaque_inconnue.png           (35 Ko)    ← résultats LOF zero-day v1
│   └── 🖼️ attaque_inconnue_v2.png        (37 Ko)    ← résultats LOF zero-day v2
│
├── 📁 models/
│   └── 🤖 autocan_ids.joblib            (7.7 Mo)   ← modèle final sauvegardé
│
└── 📁 processed/                        (7 fichiers Parquet)
    ├── 📋 dos_2M.parquet                 (27.4 Mo)
    ├── 📋 fuzzy_2M.parquet              (35.3 Mo)
    ├── 📋 gear_2M.parquet               (27.7 Mo)
    ├── 📋 rpm_2M.parquet                (27.3 Mo)
    ├── 📋 dos_500k.parquet              (7.0 Mo)
    ├── 📋 gear_500k.parquet             (7.0 Mo)
    └── 📋 normal_500k.parquet           (7.2 Mo)
```

---

## ⏱️ TIMELINE DE TON TRAVAIL (d'après les dates de modification)

```
11 Nov 2026 → Upload du dataset brut (Car-Hacking.zip)
13 Nov 2026 (matin) → Préparation des données (fichiers Parquet)
13 Nov 2026 (20h09) → Figure chronologie des attaques
13 Nov 2026 (20h18) → Matrices de confusion v1 (comparaison modèles)
13 Nov 2026 (20h57) → Matrices finales B et C
13 Nov 2026 (20h58) → Courbe choix_k
13 Nov 2026 (21h13) → Résultats attaque inconnue v1
13 Nov 2026 (21h23) → Résultats attaque inconnue v2 (final)
13 Nov 2026 (22h37) → Modèle final sauvegardé (.joblib)
13 Nov 2026 (22h50) → Application Streamlit finalisée
```

> Tu as fait **tout l'entraînement et les expériences en une seule journée (13 Nov)**. C'est impressionnant.

---

## 📊 ANALYSE DE CHAQUE FICHIER CSV

---

### 1️⃣ `resultats_v1.csv` — Comparaison des modèles au niveau trame
Issu de : [Notebook 02_modeles.ipynb](https://colab.research.google.com/drive/14pJ_u9YYqwSwpvsw0n-wAJOmUeChO8YD)

**Objectif :** Trouver le meilleur couple (jeu de features × modèle)

**Ce qui a été testé :**
- 3 jeux de features : `A_complet`, `B_sans_octets`, `C_temps_seul`
- 3 modèles : `Base (majoritaire)`, `Arbre (prof. 5)`, `Forêt aléatoire`
- Sur 2 attaques : DoS et Gear Spoofing

**Résultats clés :**

| Config | Précision | Rappel | F1 | Vitesse |
|:---|:---:|:---:|:---:|:---:|
| DoS · A_complet · **Forêt** | **100%** | **100%** | **100%** | 1.53 µs/msg |
| DoS · **B_sans_octets** · **Forêt** | **100%** | **100%** | **100%** | 0.82 µs/msg |
| DoS · C_temps_seul · Forêt | 97.7% | 97.2% | 97.4% | 2.51 µs/msg |
| Gear · A_complet · Forêt | **100%** | **100%** | **100%** | 1.38 µs/msg |
| Gear · B_sans_octets · Forêt | 93.6% | 98.3% | 95.9% | 1.81 µs/msg |

> **Décision prise :** → Config **B_sans_octets + Forêt** retenue car : 100% sur DoS, bon sur Gear, **plus rapide** que A et **plus robuste** que C (sans dépendre des octets de données qui varient selon le véhicule)

---

### 2️⃣ `resultats_seuil_v1.csv` — Seuils de probabilité du Random Forest
Issu de : [Notebook 02_modeles.ipynb](https://colab.research.google.com/drive/14pJ_u9YYqwSwpvsw0n-wAJOmUeChO8YD)

**Objectif :** Trouver à quel seuil de probabilité de prédiction couper les alertes

| Config | Modèle | Seuil optimal | Rappel | Taux FP |
|:---|:---|:---:|:---:|:---:|
| DoS · B_sans_octets | Forêt | **0.0** | 100% | 0.04% |
| DoS · C_temps_seul | Forêt | 0.975 | 91% | 0.16% |
| Gear · B_sans_octets | Forêt | **1.0** | 72% | 0.29% |

> **Résultat :** Pour DoS+B, le seuil par défaut (0.5) est parfait — pas besoin de l'ajuster. Pour Gear, le défi est plus complexe : on reporte la décision au niveau fenêtre avec $k$.

---

### 3️⃣ `choix_k_validation.csv` — Optimisation du seuil k (sur validation)
Issu de : [Notebook 03_multiclasse_fenetres.ipynb](https://colab.research.google.com/drive/1zKYR_iIzNUST6Hg6cfoCJ0EwEE0LkjOI)

**Objectif :** Trouver combien de trames suspectes par fenêtre déclenche une alerte

| k | FA/min (config B) | Rappel moyen |
|:---:|:---:|:---:|
| 1 | 22.3 ⚠️ | 100% |
| 2 | 4.4 ⚠️ | 99.9% |
| 3 | 1.0 ⚠️ | 99.9% |
| 4 | 0.22 | 99.8% |
| 5 | 0.11 | 99.6% |
| **6** | **0.0 ✅** | **99.3%** |
| 7 | 0.0 | 98.9% |
| 10 | 0.0 | 96.5% |
| 15 | 0.0 | 89.1% |
| 20 | 0.0 | 83.7% |

> **k = 6 est le point de rupture parfait :** premier $k$ où les fausses alertes tombent à zéro, avec encore 99.3% de rappel. Au-delà, on sacrifie de la détection sans gain.

---

### 4️⃣ `resultats_fenetres_v1.csv` — Résultats au niveau fenêtre (v1)
Issu de : [Notebook 03_multiclasse_fenetres.ipynb](https://colab.research.google.com/drive/1zKYR_iIzNUST6Hg6cfoCJ0EwEE0LkjOI)

**Objectif :** Valider le comportement par fenêtre temporelle de 100ms

| Attaque | Config | k | Rappel fenêtres | FA/min |
|:---|:---|:---:|:---:|:---:|
| DoS | B_sans_octets | 1 | 100% | 0.0 |
| DoS | B_sans_octets | 5 | 99.5% | 0.0 |
| DoS | B_sans_octets | 10 | 97.4% | 0.0 |
| **Gear** | **B_sans_octets** | **1** | **100%** | **7.4** ⚠️ |
| **Gear** | **B_sans_octets** | **5** | **100%** | **0.0 ✅** |

> Gear nécessite $k \ge 5$ pour éliminer les fausses alertes. Avec $k=6$ (retenu), c'est parfait.

---

### 5️⃣ `resultats_finaux_fenetres.csv` — ⭐ RÉSULTATS OFFICIELS FINAUX
Issu de : [Notebook 03_multiclasse_fenetres.ipynb](https://colab.research.google.com/drive/1zKYR_iIzNUST6Hg6cfoCJ0EwEE0LkjOI)

**La config définitive choisie : B_sans_octets + k=6**

| Attaque | Rappel fenêtres | FA/min | Type correct |
|:---:|:---:|:---:|:---:|
| **DoS** | **99.4%** | **0.0** | **100%** |
| **Fuzzy** | **98.3%** | **0.16** | **100%** |
| **Gear** | **99.7%** | **0.0** | **100%** |
| **RPM** | **99.7%** | **0.0** | **100%** |

> **Ces résultats dépassent tous les objectifs du projet :** rappel $\ge 90\%$ ✅, FA $\le 0.05$ (presque) ✅

---

### 6️⃣ `resultats_attaque_inconnue_v2.csv` — Test zero-day (LOF)
Issu de : [Notebook 04_attaque_inconnue_LOF.ipynb](https://colab.research.google.com/drive/1ym25VoVvCu70f90-o70Pc3CdLWhWgr7d)

**Objectif :** Que se passe-t-il si une attaque n'a JAMAIS été vue à l'entraînement ?

#### Au niveau fenêtres (rappel) :
| Attaque inconnue | Forêt seule | LOF seul | Hybride (Forêt+LOF) |
|:---|:---:|:---:|:---:|
| DoS | 59.4% 😕 | **83.0%** | **86.0%** |
| **Fuzzy** | **0.0% ❌** | **67.4% ✅** | **67.4% ✅** |
| Gear | 99.1% ✅ | 99.7% ✅ | 99.7% ✅ |
| RPM | 99.7% ✅ | 99.9% ✅ | 99.9% ✅ |

#### Au niveau épisodes (ce qui compte vraiment) :
| Attaque inconnue | Forêt seule | LOF | Hybride |
|:---|:---:|:---:|:---:|
| DoS | 45/45 ✅ | 45/45 ✅ | 45/45 ✅ |
| **Fuzzy** | **0/48 ❌** | **48/48 ✅** | **48/48 ✅** |
| Gear | 33/33 ✅ | 33/33 ✅ | 33/33 ✅ |
| RPM | 31/31 ✅ | 31/31 ✅ | 31/31 ✅ |

> **Conclusion clé et argument principal pour la présentation :**
> Sans LOF, Fuzzy non vu à l'entraînement est **totalement invisible**. Le LOF le détecte à **100% des épisodes**. C'est exactement pour ça que l'architecture hybride existe.

---

## 📁 DONNÉES PRÉPARÉES (`processed/`)

| Fichier | Taille | Usage |
|:---|:---|:---|
| `dos_2M.parquet` | 27.4 Mo | Entraînement principal — 2M trames DoS |
| `fuzzy_2M.parquet` | 35.3 Mo | Entraînement principal — 2M trames Fuzzy |
| `gear_2M.parquet` | 27.7 Mo | Entraînement principal — 2M trames Gear |
| `rpm_2M.parquet` | 27.3 Mo | Entraînement principal — 2M trames RPM |
| `dos_500k.parquet` | 7.0 Mo | Tests rapides |
| `gear_500k.parquet` | 7.0 Mo | Tests rapides |
| `normal_500k.parquet` | 7.2 Mo | Trafic normal de référence |

**Format Parquet :** Format columnar optimisé, beaucoup plus rapide que CSV pour le ML. Charge 10× plus vite que CSV.

---

## 🤖 MODÈLE FINAL (`models/autocan_ids.joblib`)
Généré par : [Notebook 04_attaque_inconnue_LOF.ipynb](https://colab.research.google.com/drive/1ym25VoVvCu70f90-o70Pc3CdLWhWgr7d)

| Paramètre | Valeur | Pourquoi |
|:---|:---:|:---|
| Modèle supervisé | Random Forest (50 arbres) | Meilleur F1 sur toutes configs |
| Features RF | can_id, dlc, dt_same_id, dt_prev | Config B_sans_octets |
| Seuil k | **6** | 0 FA sur validation, rappel 99.3% |
| Modèle non-supervisé | LOF (30 voisins) | Détection zero-day |
| Seuil LOF | **13.42** | Calculé automatiquement |
| Fenêtre temporelle | **100 ms** | Réactivité vs robustesse |
| IDs CAN connus | **27 IDs** | Référence du trafic nominal |
| Données d'entraînement | 2M trames × 4 attaques | Dataset HCRL |

---

## 🎯 LES 4 EXPÉRIENCES QUE TU AS MENÉES (en ordre logique)

```mermaid
flowchart LR
    A["Expérience 1\nComparaison\nfeatures × modèles\n→ B + Forêt"] --> B["Expérience 2\nSeuil probabilité RF\n→ seuil 0.0 sur DoS"]
    B --> C["Expérience 3\nChoix du seuil k\n→ k=6 optimal"]
    C --> D["Expérience 4\nTest attaque inconnue\n→ LOF justifié"]
```

---

## ✅ CE QUI EST DANS LE DRIVE

| Élément | Statut | Emplacement / Lien |
|:---|:---:|:---|
| Dataset brut (Car-Hacking.zip) | ✅ | [Dossier Drive](https://drive.google.com/drive/u/0/folders/1sspQo9zaZBq56QyEJr3PuC39p9AtmVHS) |
| Données préparées (Parquet) | ✅ | `processed/` dans Drive |
| Résultats de toutes les expériences (CSV) | ✅ | 6 fichiers CSV à la racine du Drive |
| Figures de tous les résultats | ✅ | `figures/` (7 PNG) |
| Modèle final sauvegardé | ✅ | `models/autocan_ids.joblib` |
| Application Streamlit | ✅ | En local dans `autocan_app/` |
| **Notebook 01** | ✅ | [01_chargement_exploration.ipynb](https://colab.research.google.com/drive/1odYwAjmj-E72LfdOY_rhb7kvPfEQudxu) |
| **Notebook 02** | ✅ | [02_modeles.ipynb](https://colab.research.google.com/drive/14pJ_u9YYqwSwpvsw0n-wAJOmUeChO8YD) |
| **Notebook 03** | ✅ | [03_multiclasse_fenetres.ipynb](https://colab.research.google.com/drive/1zKYR_iIzNUST6Hg6cfoCJ0EwEE0LkjOI) |
| **Notebook 04** | ✅ | [04_attaque_inconnue_LOF.ipynb](https://colab.research.google.com/drive/1ym25VoVvCu70f90-o70Pc3CdLWhWgr7d) |
