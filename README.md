# 🚗 AutoCAN IDS — Automotive CAN Bus Intrusion Detection System

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![Scikit-Learn 1.6.1](https://img.shields.io/badge/Scikit--Learn-1.6.1-orange.svg)](https://scikit-learn.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.40%2B-FF4B4B.svg)](https://streamlit.io/)
[![Dataset HCRL](https://img.shields.io/badge/Dataset-HCRL%20Car--Hacking-green.svg)](https://ocslab.hksecurity.net/Dataset/car-hacking-dataset)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

> **AutoCAN IDS** est un système de détection d'intrusions (IDS) hybride pour bus CAN automobile combinant apprentissage supervisé (**Random Forest**) et détection d'anomalies non-supervisée (**Local Outlier Factor — LOF**) avec une interface interactive **Streamlit**.

---

## 📌 Contexte & Problématique

Le réseau **CAN (Controller Area Network)** est le bus de communication standard interconnectant les dizaines de calculateurs électroniques (ECU) d'un véhicule moderne. Dépourvu nativement d'authentification et de chiffrement, il est vulnérable à des attaques physiques (via la prise diagnostic OBD-II) ou sans-fil (télématique, Wi-Fi, Bluetooth).

**AutoCAN IDS** analyse les trames CAN en temps réel ou hors-ligne pour :
1. **Identifier avec précision les signatures d'attaques connues** (DoS, Fuzzy, Gear Spoofing, RPM Spoofing).
2. **Détecter les attaques inconnues (Zero-Day)** grâce au profilage statistique du trafic nominal.
3. **Restreindre les fausses alertes à quasi-zéro** grâce à un fenêtrage temporel et un seuil de persistance ($k = 6$).

---

## 🏛️ Architecture du Système

Le système repose sur une **double barrière de détection** (Dual-Engine) :

```mermaid
flowchart TD
    subgraph Ingestion["1. Ingestion & Prétraitement"]
        A["Enregistrement CAN (.csv / .txt)"] --> B["read_can()"]
        B --> C["Extraction des caractéristiques temporelles : dt_same_id, dt_prev"]
    end

    subgraph DualEngine["2. Moteur Hybride de Détection"]
        C --> D["MOTEUR 1 : Random Forest (Supervisé)<br/>Entrées : can_id, dlc, dt_same_id, dt_prev<br/>Prédit : Normal, DoS, Fuzzy, Gear, RPM"]
        D --> E["Seuil de persistance (k = 6 messages suspects / 100 ms)"]
        
        C --> F["Agrégation macroscopique (Fenêtre 100 ms)<br/>n_msgs, n_ids, n_unknown, frac_early, n_dlc_bad, min_ratio"]
        F --> G["MOTEUR 2 : Local Outlier Factor (LOF Non-supervisé)<br/>Entraîné UNIQUEMENT sur le trafic sain"]
    end

    subgraph Decision["3. Décision & Restitution"]
        E & G --> H["Fusion logique : alert_rf OR alert_lof"]
        H --> I["alert_episodes() : Regroupement temporel avec hystérésis"]
        I --> J["Interface Web Streamlit (Chronologie Altair, Métriques, Exports)"]
    end
```

---

## 📊 Résultats Expérimentaux (Sur le jeu de test HCRL)

Évaluation réalisée selon un protocole chronologique strict (60% entraînement / 20% validation / 20% test réservé) sur plus de 8 millions de trames :

| Famille d'Attaque | Rappel (Fenêtres de 100 ms) | Fausses Alertes / min | Précision du Type | Détection Zero-Day (LOF) |
|:---|:---:|:---:|:---:|:---:|
| **DoS (Déni de Service)** | **99.4 %** | **0.00** | **100 %** | **100 %** (45/45 épisodes) |
| **Fuzzy (Injection aléatoire)** | **98.3 %** | 0.16 | **100 %** | **100 %** (48/48 épisodes) |
| **Gear Spoofing (Rapport de boîte)** | **99.7 %** | **0.00** | **100 %** | **100 %** (33/33 épisodes) |
| **RPM Spoofing (Régime moteur)** | **99.7 %** | **0.00** | **100 %** | **100 %** (31/31 épisodes) |

> 💡 **Preuve de l'apport du LOF :** Si l'attaque Fuzzy est retirée de l'apprentissage de la Forêt aléatoire, la Forêt seule la détecte à **0 %**. Le moteur LOF compense immédiatement en détectant **100 % des épisodes**, validant ainsi l'architecture hybride.

---

## 📓 Notebooks de Recherche & Entraînement

L'ensemble de la démarche expérimentale et de modélisation est disponible sous forme de notebooks reproductibles :

| Notebook | Lien Google Colab | Fichier local | Description |
|:---|:---:|:---:|:---|
| **01 — EDA & Features** | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/drive/1odYwAjmj-E72LfdOY_rhb7kvPfEQudxu) | [`notebooks/01_chargement_exploration.ipynb`](notebooks/01_chargement_exploration.ipynb) | Ingestion des données, calcul des intervalles temporels, EDA |
| **02 — Modèles Binaires** | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/drive/14pJ_u9YYqwSwpvsw0n-wAJOmUeChO8YD) | [`notebooks/02_modeles.ipynb`](notebooks/02_modeles.ipynb) | Comparatif Baseline vs Arbre vs Forêt sur 3 configurations de features |
| **03 — Multi-classe & Fenêtrage** | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/drive/1zKYR_iIzNUST6Hg6cfoCJ0EwEE0LkjOI) | [`notebooks/03_multiclasse_fenetres.ipynb`](notebooks/03_multiclasse_fenetres.ipynb) | Classification 5 classes, optimisation du seuil $k=6$ |
| **04 — Détection Zero-Day (LOF)** | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/drive/1ym25VoVvCu70f90-o70Pc3CdLWhWgr7d) | [`notebooks/04_attaque_inconnue_LOF.ipynb`](notebooks/04_attaque_inconnue_LOF.ipynb) | Benchmark LOF vs Isolation Forest, packaging du bundle `.joblib` |

---

## 📁 Structure du Répertoire

```
autocan_app/
│
├── autocan_core.py            # Cœur IA : parsing CAN, features temporelles, détection
├── app.py                     # Interface Web interactive Streamlit
├── lancer_app.bat             # Script de démarrage rapide sous Windows
├── requirements.txt           # Dépendances Python (scikit-learn==1.6.1)
├── .gitignore                 # Exclusion des fichiers venv, cache et gros volumes
│
├── models/
│   └── autocan_ids.joblib     # Modèle pré-entraîné complet (RF + LOF + scaler + références)
│
├── notebooks/                 # Les 4 notebooks Jupyter d'expérimentation
│   ├── 01_chargement_exploration.ipynb
│   ├── 02_modeles.ipynb
│   ├── 03_multiclasse_fenetres.ipynb
│   └── 04_attaque_inconnue_LOF.ipynb
│
├── docs/                      # Documentation technique complète
│   ├── README_PROJET.md
│   ├── CONTEXT.md
│   ├── presentation_prof.md   # Guide complet de présentation pour la soutenance
│   ├── analyse_complete_colab.md
│   └── cv_autocan_ids.md      # Fiche de valorisation CV et pitch oral
│
└── .streamlit/
    └── config.toml            # Configuration upload (maxUploadSize = 500 Mo)
```

---

## 🚀 Installation & Exécution Locale

### 1. Cloner le dépôt
```bash
git clone https://github.com/outmansk/autocan-ids.git
cd autocan-ids
```

### 2. Créer l'environnement virtuel et installer les dépendances
```bash
python -m venv .venv

# Sous Windows :
.venv\Scripts\activate

# Sous Linux/MacOS :
source .venv/bin/activate

pip install -r requirements.txt
```

### 3. Lancer l'application
```bash
# Sous Windows (en un clic) :
double-cliquer sur lancer_app.bat

# En ligne de commande :
streamlit run app.py
```
L'interface s'ouvre automatiquement à l'adresse : `http://localhost:8501`

---

## 🛠️ Stack Technique

- **Langage :** Python 3.10+
- **Machine Learning :** Scikit-Learn 1.6.1 (`RandomForestClassifier`, `LocalOutlierFactor`, `StandardScaler`)
- **Data & Traitement :** Pandas, NumPy, PyArrow, Joblib
- **Interface & DataViz :** Streamlit, Altair, Matplotlib
- **Dataset :** [HCRL Car-Hacking Dataset](https://ocslab.hksecurity.net/Dataset/car-hacking-dataset) (Korea University)

---

## 👤 Auteur

**Outman SKIKIN**  
*Élève Ingénieur en 5ᵉ année — Université Privée de Marrakech (UPM)*  
Spécialité : Intelligence Artificielle pour les Secteurs Intelligents  
- GitHub : [@outmansk](https://github.com/outmansk)
- Google Drive du projet : [Dossier Drive AutoCAN](https://drive.google.com/drive/u/0/folders/1sspQo9zaZBq56QyEJr3PuC39p9AtmVHS)
