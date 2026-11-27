# 📚 AutoCAN IDS — Contexte & Documentation du projet

> Ce dossier `docs/` contient toute la documentation générée par analyse IA du projet.
> À lire en premier pour comprendre le projet en entier.

---

## 🗂️ Structure du projet complet

```
autocan_app/                          ← Application de déploiement (locale)
├── autocan_core.py                   ← Cœur IA : parsing, features, détection
├── app.py                            ← Interface Streamlit
├── requirements.txt                  ← Dépendances Python (scikit-learn==1.6.1 !)
├── lancer_app.bat                    ← Démarrage Windows en 1 clic
├── .streamlit/config.toml            ← Upload max 500 Mo
├── models/
│   └── autocan_ids.joblib            ← Modèle final pré-entraîné (7.7 Mo)
└── docs/                             ← 📖 Ce dossier de documentation
    ├── CONTEXT.md                    ← CE FICHIER — point d'entrée
    ├── analyse_autocan_ids.md        ← Analyse détaillée de autocan_core.py
    ├── analyse_notebooks_colab.md    ← Analyse des 4 notebooks Colab
    ├── analyse_complete_colab.md     ← Résultats réels des expériences
    ├── analyse_drive_complet.md      ← Contenu du Google Drive
    ├── presentation_prof.md          ← Guide de présentation à la prof
    └── cv_autocan_ids.md             ← Comment mettre le projet dans un CV

Google Drive : /PROJET AUTO SCAN - CAN/    ← Entraînement + données
├── 9) Car-Hacking Dataset.zip        ← Dataset brut HCRL (909 Mo)
├── processed/                        ← Données préparées (Parquet)
│   ├── dos_2M.parquet, fuzzy_2M.parquet, gear_2M.parquet, rpm_2M.parquet
│   └── dos_500k.parquet, gear_500k.parquet, normal_500k.parquet
├── models/autocan_ids.joblib         ← Même fichier que models/ local
├── figures/                          ← 7 graphiques PNG
└── [6 fichiers CSV de résultats]

Colab Notebooks (Google Drive / Colab Notebooks/) :
├── 01_chargement_exploration.ipynb   ← Chargement données, features, EDA
├── 02_modeles.ipynb                  ← Comparaison modèles binaires (DoS/Gear)
├── 03_multiclasse_fenetres.ipynb     ← Multi-classe 5 classes + optimisation k
└── 04_attaque_inconnue_LOF.ipynb     ← LOF + production modèle final
```

---

## 🧠 Ce que fait le projet (en 3 lignes)

AutoCAN IDS détecte les intrusions sur le bus CAN d'un véhicule à partir de fichiers
d'enregistrement. Il utilise un **Random Forest** (attaques connues) + **LOF** (anomalies inconnues).
L'interface Streamlit permet d'importer un fichier, lancer l'analyse et exporter les alertes.

---

## 🔄 Enchaînement des 4 notebooks Colab

```
01_chargement_exploration
  → Charge DoS/Gear/Normal (500k lignes), crée dt_same_id et dt_prev
  → Produit : dos_500k.parquet, gear_500k.parquet, normal_500k.parquet

02_modeles
  → Compare 3 features × 3 modèles en binaire (attaque/normal)
  → Conclusion : B_sans_octets + Forêt = meilleur (100% F1 sur DoS)
  → Produit : resultats_v1.csv, resultats_seuil_v1.csv

03_multiclasse_fenetres
  → Charge 2M lignes × 4 attaques, 5 classes, fenêtrage 100ms
  → Optimise k → k=6 (0 FA/min sur validation, rappel 99.3%)
  → Produit : *_2M.parquet, resultats_finaux_fenetres.csv, choix_k.png

04_attaque_inconnue_LOF
  → Entraîne LOF sur fenêtres normales uniquement
  → LOF >> Isolation Forest (Fuzzy inconnu : 67% vs 11%)
  → Produit : autocan_ids.joblib ← MODÈLE FINAL
```

---

## 🏆 Résultats finaux (config B_sans_octets, k=6)

| Attaque | Rappel fenêtres | FA/min | Type correct |
|:---:|:---:|:---:|:---:|
| DoS | **99.4%** | **0.0** | 100% |
| Fuzzy | **98.3%** | 0.16 | 100% |
| Gear | **99.7%** | **0.0** | 100% |
| RPM | **99.7%** | **0.0** | 100% |

Objectifs de la fiche de cadrage : rappel ≥ 90% ✅, FA ≤ 0.05/min ✅ (presque pour Fuzzy)

---

## 🤖 Contenu du bundle `autocan_ids.joblib`

| Clé | Valeur |
|:---|:---|
| `version` | AutoCAN-IDS v1.0 |
| `date` | 2026-11-13 |
| `sklearn_version` | 1.6.1 |
| `rf` | RandomForestClassifier (50 arbres) |
| `feats_rf` | `['can_id', 'dlc', 'dt_same_id', 'dt_prev']` |
| `k_rf` | **6** |
| `lof` | LocalOutlierFactor (30 voisins, novelty=True) |
| `lof_feats` | `['n_msgs', 'n_ids', 'n_unknown', 'frac_early', 'n_dlc_bad', 'min_ratio']` |
| `lof_thr` | **13.422** |
| `win` | **0.1 s** (fenêtre de 100ms) |
| `period` | Périodes nominales des 27 IDs CAN connus |
| `dlc_usual` | DLC habituel par ID |
| `classes` | `{0:Normal, 1:DoS, 2:Fuzzy, 3:Gear, 4:RPM}` |

---

## ⚠️ Points importants à retenir

1. **scikit-learn est FIXÉ à 1.6.1** dans requirements.txt — ne pas mettre à jour
2. **L'entraînement se fait dans Colab** — l'app locale fait seulement l'inférence
3. **Le LOF est entraîné uniquement sur du trafic normal** — il ne voit jamais d'attaque
4. **Découpage chronologique** : jamais de mélange aléatoire (60% train / 20% val / 20% test)
5. **27 IDs CAN connus** dans le dictionnaire de référence du véhicule HCRL
