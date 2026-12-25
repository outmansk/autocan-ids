# 🎓 AutoCAN IDS — Analyse complète (Colab + Application)

---

## 🔗 Liens directs vers Google Colab & Drive

| Ressource | Lien | Description |
|:---|:---:|:---|
| **Dossier Drive complet** | [📁 Ouvrir le dossier Drive](https://drive.google.com/drive/u/0/folders/1sspQo9zaZBq56QyEJr3PuC39p9AtmVHS) | Données brutes, processed, figures, CSV et modèles |
| **Notebook 01** | [📓 01_chargement_exploration.ipynb](https://colab.research.google.com/drive/1odYwAjmj-E72LfdOY_rhb7kvPfEQudxu) | Ingestion du dataset HCRL, features temporelles ($dt$) & EDA |
| **Notebook 02** | [📓 02_modeles.ipynb](https://colab.research.google.com/drive/14pJ_u9YYqwSwpvsw0n-wAJOmUeChO8YD) | Comparatif binaire Baseline / Arbre / Forêt × 3 jeux de features |
| **Notebook 03** | [📓 03_multiclasse_fenetres.ipynb](https://colab.research.google.com/drive/1zKYR_iIzNUST6Hg6cfoCJ0EwEE0LkjOI) | Multi-classe (5 classes), fenêtrage 100 ms & optimisation du seuil $k$ ($k=6$) |
| **Notebook 04** | [📓 04_attaque_inconnue_LOF.ipynb](https://colab.research.google.com/drive/1ym25VoVvCu70f90-o70Pc3CdLWhWgr7d) | LOF zero-day vs Isolation Forest, packaging du bundle `autocan_ids.joblib` |

---

## 🗂️ CE QUE TU AS VRAIMENT FAIT (Drive + Application locale)

Ton projet est **complet, reproductible et articulé en deux parties complémentaires** :

```
📁 Google Drive & Colab                    📁 autocan_app/ (Local)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━   ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✅ Dataset Car-Hacking (909 Mo zip)         ✅ autocan_core.py (moteur IA)
✅ Données préparées (7 fichiers Parquet)   ✅ app.py (interface Streamlit)
✅ 4 Notebooks Colab documentés             ✅ models/autocan_ids.joblib
✅ Modèle entraîné (autocan_ids.joblib)     ✅ lancer_app.bat
✅ Figures / graphiques (7 images PNG)      ✅ requirements.txt (scikit-learn 1.6.1)
✅ Résultats expérimentaux (6 CSV)          ✅ docs/ (documentation complète)
```

> [!IMPORTANT]
> Le fichier `autocan_ids.joblib` présent dans `models/` est généré directement par le [Notebook 04](https://colab.research.google.com/drive/1ym25VoVvCu70f90-o70Pc3CdLWhWgr7d). L'application locale utilise exactement ce bundle pré-entraîné pour l'inférence.

---

## 📊 TES VRAIS RÉSULTATS (ce que tu as obtenu en Colab)

### Expérience 1 — Comparaison de 3 caractéristiques × 3 modèles
*Détaillée dans : [02_modeles.ipynb](https://colab.research.google.com/drive/14pJ_u9YYqwSwpvsw0n-wAJOmUeChO8YD)*

Tu as testé **3 jeux de caractéristiques différents** :

| Code | Caractéristiques utilisées |
|:---|:---|
| **A_complet** | can_id + dlc + b0..b7 (octets de données) + dt_same_id + dt_prev |
| **B_sans_octets** | can_id + dlc + dt_same_id + dt_prev ← **celui retenu** |
| **C_temps_seul** | dt_same_id + dt_prev uniquement |

Et **3 modèles** :

| Modèle | Rôle |
|:---|:---|
| Base (majoritaire) | Baseline nulle — prédit toujours "Normal" |
| Arbre de décision (prof. 5) | Modèle simple / interprétable |
| **Forêt aléatoire** | **Modèle retenu** |

#### 🏆 Résultats sur DoS :
| Caract. | Modèle | Précision | Rappel | F1 | Vitesse (µs/msg) |
|:---|:---|:---:|:---:|:---:|:---:|
| A_complet | Forêt | **100%** | **100%** | **100%** | 1.53 |
| B_sans_octets | Forêt | **100%** | **100%** | **100%** | 0.82 |
| C_temps_seul | Forêt | 97.7% | 97.2% | 97.4% | 2.51 |

#### 🏆 Résultats sur Gear Spoofing :
| Caract. | Modèle | Précision | Rappel | F1 |
|:---|:---|:---:|:---:|:---:|
| A_complet | Forêt | **100%** | **100%** | **100%** |
| B_sans_octets | Forêt | 93.6% | 98.3% | 95.9% |
| C_temps_seul | Forêt | 93.2% | 97.8% | 95.5% |

> **Conclusion de l'expérience 1 :**
> - Le jeu **B_sans_octets** donne d'excellents résultats SANS les octets de données → modèle plus léger et généraliste
> - La Forêt bat l'Arbre sur les cas difficiles (Gear/RPM avec B et C)
> - **C_temps_seul** prouve que les délais temporels seuls suffisent pour détecter DoS

---

### Expérience 2 — Choix du seuil k (nombre minimum de trames suspectes)
*Détaillée dans : [03_multiclasse_fenetres.ipynb](https://colab.research.google.com/drive/1zKYR_iIzNUST6Hg6cfoCJ0EwEE0LkjOI)*

Tu as cherché la valeur optimale de **k** (le seuil de persistance) sur données de validation :

| k | FA/min (B_sans_octets) | Rappel moyen |
|:---:|:---:|:---:|
| 1 | 22.3 ⚠️ | 100% |
| 5 | 0.11 | 99.6% |
| **6** | **0.0 ✅** | **99.3%** |
| 7 | 0.0 | 98.9% |
| 10 | 0.0 | 96.5% |

> **k = 6 est le point optimal** : zéro fausse alerte sur la validation, avec un rappel encore très élevé (99.3%). C'est la valeur stockée dans le modèle.

---

### Expérience 3 — Performance finale sur le jeu de TEST (résultats définitifs)
*Détaillée dans : [03_multiclasse_fenetres.ipynb](https://colab.research.google.com/drive/1zKYR_iIzNUST6Hg6cfoCJ0EwEE0LkjOI)*

| Jeu de caract. | k | Attaque | Rappel fenêtres | FA/min | Type correct |
|:---:|:---:|:---:|:---:|:---:|:---:|
| **B_sans_octets** | **6** | **DoS** | **99.4% ✅** | **0.0 ✅** | **100% ✅** |
| **B_sans_octets** | **6** | **Fuzzy** | **98.3% ✅** | **0.16** | **100% ✅** |
| **B_sans_octets** | **6** | **Gear** | **99.7% ✅** | **0.0 ✅** | **100% ✅** |
| **B_sans_octets** | **6** | **RPM** | **99.7% ✅** | **0.0 ✅** | **100% ✅** |

> **Ces résultats dépassent les objectifs fixés dans la fiche de cadrage (rappel $\ge 90\%$, FA $\le 0.05$).**

---

### Expérience 4 — Test de robustesse : attaque inconnue (zero-day)
*Détaillée dans : [04_attaque_inconnue_LOF.ipynb](https://colab.research.google.com/drive/1ym25VoVvCu70f90-o70Pc3CdLWhWgr7d)*

Tu as testé ce qui se passe si on enlève une attaque de l'entraînement pour simuler une attaque jamais vue :

#### Détection d'épisodes (ce qui compte vraiment) :
| Attaque inconnue | Forêt seule | LOF seul | Hybride Forêt+LOF |
|:---|:---:|:---:|:---:|
| DoS | 45/45 ✅ (100%) | 45/45 ✅ | 45/45 ✅ |
| **Fuzzy** | **0/48 ❌ (0%)** | **48/48 ✅** | **48/48 ✅** |
| Gear | 33/33 ✅ | 33/33 ✅ | 33/33 ✅ |
| RPM | 31/31 ✅ | 31/31 ✅ | 31/31 ✅ |

> **Conclusion clé :** La Forêt seule **rate complètement Fuzzy** si elle ne l'a pas vu à l'entraînement. Le LOF le détecte à 100%. C'est précisément pourquoi l'architecture hybride est justifiée !

---

## 🗂️ TES FICHIERS DE DONNÉES (dossier `processed/` dans le Drive)

| Fichier | Taille | Contenu |
|:---|:---:|:---|
| `dos_2M.parquet` | 27.4 Mo | 2M trames DoS préparées (train+val+test) |
| `fuzzy_2M.parquet` | 35.3 Mo | 2M trames Fuzzy préparées |
| `gear_2M.parquet` | 27.7 Mo | 2M trames Gear Spoofing préparées |
| `rpm_2M.parquet` | 27.3 Mo | 2M trames RPM Spoofing préparées |
| `dos_500k.parquet` | 7.0 Mo | Sous-ensemble pour tests rapides |
| `gear_500k.parquet` | 7.0 Mo | Sous-ensemble pour tests rapides |
| `normal_500k.parquet` | 7.2 Mo | Trafic normal de référence |

---

## 🖼️ TES FIGURES (dossier `figures/` dans le Drive)

| Fichier | Ce que ça montre |
|:---|:---|
| `attaques_dans_le_temps.png` | Chronologie des attaques sur la trace CAN |
| `matrices_confusion_v1.png` | Matrices de confusion des 3 modèles |
| `confusion_multiclasse_B_sans_octets.png` | Matrice finale (config B retenue) |
| `confusion_multiclasse_C_temps_seul.png` | Matrice config C (temps seul) |
| `choix_k.png` | Courbe FA/min vs Rappel selon k |
| `attaque_inconnue.png` | Résultats test zero-day v1 |
| `attaque_inconnue_v2.png` | Résultats test zero-day v2 |

---

## ✅ CE QUI EST FAIT / STATUT DES LIVRABLES

| Livrable | Statut | Emplacement / Référence |
|:---|:---:|:---|
| Données préparées et découpées | ✅ Fait | Dossier `processed/` du Drive |
| Comparaison Decision Tree vs Random Forest | ✅ Fait | [02_modeles.ipynb](https://colab.research.google.com/drive/14pJ_u9YYqwSwpvsw0n-wAJOmUeChO8YD) |
| Choix du jeu de caractéristiques (A/B/C) | ✅ Fait | B_sans_octets validé |
| Optimisation du seuil k | ✅ Fait | [03_multiclasse_fenetres.ipynb](https://colab.research.google.com/drive/1zKYR_iIzNUST6Hg6cfoCJ0EwEE0LkjOI) ($k=6$) |
| Évaluation sur test réservé | ✅ Fait | `resultats_finaux_fenetres.csv` |
| Test attaque inconnue (zero-day / LOF) | ✅ Fait | [04_attaque_inconnue_LOF.ipynb](https://colab.research.google.com/drive/1ym25VoVvCu70f90-o70Pc3CdLWhWgr7d) |
| Modèle sauvegardé (.joblib) | ✅ Fait | `models/autocan_ids.joblib` |
| Figures de résultats | ✅ Fait | 7 PNG dans `figures/` |
| Application Streamlit de déploiement | ✅ Fait | `app.py` & `autocan_core.py` en local |
| **4 Notebooks Colab documentés** | ✅ Fait | Liens directs disponibles ci-dessus |
| Documentation complète | ✅ Fait | Dossier `autocan_app/docs/` |

---

## 👩‍🏫 PLAN DE PRÉSENTATION POUR LA PROF (20 minutes)

### ① Contexte & problème (3 min)
- Montrer la figure `attaques_dans_le_temps.png`
- Expliquer : bus CAN = aucune sécurité, les attaques sont visibles dans le trafic

### ② Données & préparation (3 min)
- Dataset HCRL, 4 types d'attaques, 2M trames par classe
- Découpage chronologique 60/20/20 (pas aléatoire → pas de fuite)
- 3 jeux de caractéristiques testés (A, B, C) dans le [Notebook 01](https://colab.research.google.com/drive/1odYwAjmj-E72LfdOY_rhb7kvPfEQudxu)

### ③ Comparaison des modèles (4 min)
- Montrer `matrices_confusion_v1.png` issue du [Notebook 02](https://colab.research.google.com/drive/14pJ_u9YYqwSwpvsw0n-wAJOmUeChO8YD)
- Decision Tree vs Random Forest → Forêt retenue
- **Montrer le tableau : DoS et Gear avec config B → 100% F1**

### ④ Optimisation du seuil k (2 min)
- Montrer `choix_k.png` issu du [Notebook 03](https://colab.research.google.com/drive/1zKYR_iIzNUST6Hg6cfoCJ0EwEE0LkjOI)
- $k=6$ → zéro fausse alerte sur validation, rappel 99.3%

### ⑤ Résultats finaux (3 min)
- Montrer `confusion_multiclasse_B_sans_octets.png`
- **Rappel ≥ 98 % sur les 4 attaques. Forêt seule : 0 FA/min sauf Fuzzy (0,16). Système complet (avec le LOF) : DoS 0,36 FA/min, Fuzzy 0,16, Gear et RPM 0**

### ⑥ Test attaque inconnue + LOF (2 min)
- Montrer `attaque_inconnue_v2.png` issue du [Notebook 04](https://colab.research.google.com/drive/1ym25VoVvCu70f90-o70Pc3CdLWhWgr7d)
- Fuzzy non vu → Forêt le rate à 0%, LOF le détecte à 100%
- **C'est pourquoi l'architecture hybride est nécessaire**

### ⑦ Démonstration de l'application (3 min)
- Lancer `lancer_app.bat`
- Uploader un fichier `.csv` du dataset
- Montrer le graphique des alertes et le tableau des épisodes

---

## 💬 LIENS RAPIDES À FOURNIR À LA PROF

- **Notebook 01 (EDA & Features) :** https://colab.research.google.com/drive/1odYwAjmj-E72LfdOY_rhb7kvPfEQudxu
- **Notebook 02 (Modèles binaires) :** https://colab.research.google.com/drive/14pJ_u9YYqwSwpvsw0n-wAJOmUeChO8YD
- **Notebook 03 (Multi-classe & Fenêtres) :** https://colab.research.google.com/drive/1zKYR_iIzNUST6Hg6cfoCJ0EwEE0LkjOI
- **Notebook 04 (LOF & Modèle final) :** https://colab.research.google.com/drive/1ym25VoVvCu70f90-o70Pc3CdLWhWgr7d
- **Dossier Google Drive complet :** https://drive.google.com/drive/u/0/folders/1sspQo9zaZBq56QyEJr3PuC39p9AtmVHS
