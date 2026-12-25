# 🚗 AutoCAN IDS — Contexte complet du projet

> **Ce fichier est destiné à l'IA (et aux développeurs) pour comprendre immédiatement le projet sans avoir à tout relire.**

---

## 🎓 Qui, quoi, pourquoi

- **Projet :** AutoCAN IDS — Détection d'intrusions sur bus CAN automobile par Machine Learning
- **Étudiant :** Cycle Ingénieur 5ᵉ année, Université Privée de Marrakech
- **Cours :** IA pour les secteurs intelligents
- **Date :** Novembre 2026
- **État :** Projet avancé — entraînement terminé, application fonctionnelle, rapport en cours

---

## 🗂️ Structure complète du projet

```
autocan_app/                          ← DOSSIER RACINE (ici)
│
├── autocan_core.py                   ← 🧠 Cœur IA : parsing CAN, features, détection
├── app.py                            ← 🖥️  Interface Streamlit (interface utilisateur)
├── lancer_app.bat                    ← ▶️  Démarrage Windows en 1 clic
├── requirements.txt                  ← 📦 Dépendances Python (scikit-learn==1.6.1 fixé)
├── .streamlit/config.toml            ← ⚙️  Upload max 500 Mo
├── models/
│   └── autocan_ids.joblib            ← 🤖 Modèle ML pré-entraîné (7.7 Mo)
└── docs/                             ← 📚 Documentation et analyses (ce dossier)
    ├── README_PROJET.md              ← CE FICHIER — vue d'ensemble
    ├── analyse_autocan_ids.md        ← Analyse technique détaillée du code
    ├── analyse_notebooks_colab.md    ← Analyse des 4 notebooks Colab
    ├── analyse_drive_complet.md      ← Analyse du Google Drive
    ├── analyse_complete_colab.md     ← Résultats complets des expériences
    ├── presentation_prof.md          ← Guide de présentation pour la prof
    └── cv_autocan_ids.md             ← Contenu CV + pitch oral
```

---

## 🔬 Les 4 notebooks Colab (entraînement)

Le travail d'entraînement a été fait sur Google Colab, dossier Drive :
`/PROJET AUTO SCAN - CAN/`

| Notebook | Rôle | Produit |
|:---|:---|:---|
| `01_chargement_exploration.ipynb` | Parsing CSV/TXT, features temporelles, EDA | `*_500k.parquet`, figure chronologie |
| `02_modeles.ipynb` | Comparaison Baseline / Arbre / Forêt × 3 jeux de features | `resultats_v1.csv`, matrices confusion |
| `03_multiclasse_fenetres.ipynb` | Multi-classe 5 classes, fenêtrage 100ms, optimisation k | `*_2M.parquet`, `resultats_finaux_fenetres.csv` |
| `04_attaque_inconnue_LOF.ipynb` | LOF zero-day, comparaison LOF vs Isolation Forest, **modèle final** | `autocan_ids.joblib` ✅ |

---

## 🤖 Le modèle pré-entraîné (`models/autocan_ids.joblib`)

Contenu du bundle :

| Clé | Valeur |
|:---|:---|
| `version` | `AutoCAN-IDS v1.0` |
| `date` | `2026-11-13` |
| `rf` | `RandomForestClassifier` — 50 arbres, 5 classes |
| `feats_rf` | `['can_id', 'dlc', 'dt_same_id', 'dt_prev']` |
| `k_rf` | `6` (seuil de persistance par fenêtre) |
| `lof` | `LocalOutlierFactor` — 30 voisins, `novelty=True` |
| `lof_thr` | `13.42` (calibré sur validation) |
| `win` | `0.1` s (fenêtre de 100 ms) |
| `classes` | `{0:Normal, 1:DoS, 2:Fuzzy, 3:Gear, 4:RPM}` |
| `period` | Périodes nominales de 27 IDs CAN connus |
| `donnees` | `HCRL Car-Hacking, 2M lignes/fichier, 60/20/20 chronologique` |

---

## 🏆 Résultats finaux (config B_sans_octets + k=6, sur jeu de TEST)

| Attaque | Rappel fenêtres | Fausses alertes/min | Type correct |
|:---:|:---:|:---:|:---:|
| DoS | **99.4%** | **0.0** | **100%** |
| Fuzzy | **98.3%** | 0.16 | **100%** |
| Gear | **99.7%** | **0.0** | **100%** |
| RPM | **99.7%** | **0.0** | **100%** |

> Ces chiffres sont ceux de la **forêt seule**. Avec le **système complet** (forêt OU LOF, comme dans l'app), sur le même test : rappel 99,56 % / 98,50 % / 99,82 % / 99,91 % et fausses alertes 0,36 / 0,16 / 0 / 0 par minute (DoS / Fuzzy / Gear / RPM).
>
> Objectifs de la fiche de cadrage : rappel ≥ 90 % ✅ ; fausses alertes ≤ 0,05/min ✅ pour Gear et RPM, ❌ pour Fuzzy (0,16) et DoS (0,36 avec le LOF).

---

## ⚙️ Pipeline de détection (`autocan_core.py`)

```
Fichier CAN (.csv ou .txt)
        │
        ▼ read_can()
DataFrame : timestamp, can_id, dlc, b0..b7
        │
        ▼ add_time_features()
+ dt_same_id (délai depuis même ID)
+ dt_prev    (délai depuis trame précédente)
        │
        ├──────────────────────────────────────┐
        ▼                                      ▼
MOTEUR 1 : Random Forest                window_features()
  → classe chaque trame                   → 6 stats par fenêtre 100ms
  → pred : 0=Normal, 1=DoS...             → n_msgs, n_ids, n_unknown...
        │                                      │
        ▼                                      ▼
Agrégation par fenêtre                   MOTEUR 2 : LOF
  susp_rf >= k=6 → alert_rf               score_lof > 13.42 → alert_lof
        │                                      │
        └──────────────┬───────────────────────┘
                       ▼
              alert = alert_rf OR alert_lof
              source = "Forêt" | "LOF" | "Forêt + LOF"
              type   = "DoS" | "Fuzzy" | "Gear" | "RPM" | "Inconnue (anomalie)"
                       │
                       ▼
              alert_episodes() — regroupe en épisodes lisibles
              evaluate()       — métriques si étiquettes disponibles
```

---

## 📊 Données utilisées

| Fichier | Source | Taille | Contenu |
|:---|:---|:---:|:---|
| `DoS_dataset.csv` | HCRL Car-Hacking | 182 Mo | ~3.5M trames, 20.9% d'attaques |
| `Fuzzy_dataset.csv` | HCRL Car-Hacking | 190 Mo | Attaques avec IDs/données aléatoires |
| `gear_dataset.csv` | HCRL Car-Hacking | 220 Mo | Gear Spoofing (ID 0x43f) |
| `RPM_dataset.csv` | HCRL Car-Hacking | 229 Mo | RPM Spoofing |
| `normal_run_data.txt` | HCRL | 84 Mo | Trafic 100% normal |

**Découpage chronologique strict (jamais aléatoire) :**
- 60% → Entraînement
- 20% → Validation (choix de k et seuil LOF)
- 20% → Test (résultats finaux, jamais touché avant)

---

## 🚀 Comment lancer l'application

```batch
# Windows : double-clic sur
lancer_app.bat

# Ou en ligne de commande :
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Ouvre automatiquement http://localhost:8501

---

## ⚠️ Points importants à ne pas oublier

- **scikit-learn est fixé à 1.6.1** dans `requirements.txt` — ne pas mettre à jour sinon le `.joblib` ne se charge plus
- Le `.venv` doit être créé avec `python -m venv .venv` puis `pip install -r requirements.txt`
- Le fichier `autocan_ids.joblib` est le résultat du notebook 04 — il est **déjà entraîné**, pas besoin de relancer Colab
- Format d'entrée supporté : fichiers `.csv` du Car-Hacking Dataset ou `.txt` du normal_run_data

---

## 📌 Liens utiles

- **Google Drive du projet :** `https://drive.google.com/drive/u/0/folders/1sspQo9zaZBq56QyEJr3PuC39p9AtmVHS`
- **Notebook 01 :** `https://colab.research.google.com/drive/1odYwAjmj-E72LfdOY_rhb7kvPfEQudxu`
- **Notebook 02 :** `https://colab.research.google.com/drive/14pJ_u9YYqwSwpvsw0n-wAJOmUeChO8YD`
- **Notebook 03 :** `https://colab.research.google.com/drive/1zKYR_iIzNUST6Hg6cfoCJ0EwEE0LkjOI`
- **Notebook 04 :** `https://colab.research.google.com/drive/1ym25VoVvCu70f90-o70Pc3CdLWhWgr7d`
- **Dataset HCRL :** `https://ocslab.hksecurity.net/Dataset/car-hacking-dataset`
