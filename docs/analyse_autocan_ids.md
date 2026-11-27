# 🚗 AutoCAN IDS — Analyse complète du projet

> **Projet :** AutoCAN IDS — Détection d'intrusions sur le bus CAN automobile par Machine Learning  
> **Niveau :** Cycle Ingénieur 5e année — Université Privée de Marrakech  
> **Prototype :** Analyse hors-ligne de fichiers CAN enregistrés  

---

## 🗂️ Structure complète du projet

```
autocan_app/
│
├── autocan_core.py          ← 🧠 Cœur IA : parsing, features, détection
├── app.py                   ← 🖥️ Interface utilisateur (Streamlit)
├── requirements.txt         ← 📦 Dépendances Python
├── lancer_app.bat           ← ▶️ Script de démarrage Windows
│
├── .streamlit/
│   └── config.toml          ← ⚙️ Configuration du serveur Streamlit
│
└── models/
    └── autocan_ids.joblib   ← 📦 Bundle ML pré-entraîné (Random Forest + LOF)
```

---

## 📁 Fichier 1 — `autocan_core.py` (6 069 octets)
**Rôle : Cœur algorithmique — Toute l'intelligence artificielle**

C'est le fichier le plus important du projet. Il est totalement **indépendant de l'interface** et contient toute la logique de traitement. Il est découpé en 5 blocs fonctionnels :

### Bloc 1 — Lecture des données (`read_can`, `_read_csv`, `_read_txt`)

```python
def read_can(file_bytes, nrows=None, skip=0):
    """Lit un fichier Car-Hacking (.csv) ou normal_run_data (.txt)."""
```

**Ce que ça fait :**
- Lit deux formats de fichiers CAN enregistrés sur le dataset HCRL Car-Hacking :
  - **Format `.csv`** (Car-Hacking Dataset standard) — colonnes : `timestamp, can_id, dlc, b0..b7, label`
  - **Format `.txt`** (normal_run_data) — format texte ligne par ligne
- Détecte automatiquement le format en lisant les 200 premiers octets.
- Produit un DataFrame unifié : `timestamp, can_id, dlc, b0, b1, ..., b7`
- Renvoie aussi un booléen `has_labels` : vrai si le fichier contient des étiquettes R/T (R = Regular, T = attaque).

**Points techniques :**
- Table de correspondance hexadécimale précalculée (`HEX`) pour accélérer le décodage des charges utiles.
- Les octets de charge utile absents (si DLC < 8) sont remplacés par `-1` pour être distingués d'un octet `0x00` valide.
- Supporte les paramètres `nrows` et `skip` pour travailler sur des sous-ensembles de très grands fichiers (jusqu'à 5 M lignes).

---

### Bloc 2 — Création de caractéristiques temporelles (`add_time_features`)

```python
def add_time_features(df):
    """Intervalle depuis le dernier message du même ID et depuis le message précédent."""
```

**Ce que ça fait :**
- Calcule deux délais temporels pour chaque trame :
  - `dt_same_id` : temps depuis la dernière trame portant le **même CAN ID**. Clé pour détecter les injections à haute fréquence (DoS).
  - `dt_prev` : temps depuis la trame **précédente** quel que soit l'ID. Reflète la charge globale du bus.
- Respecte la **causalité temporelle** : n'utilise que le passé, sans regarder dans le futur.

> [!IMPORTANT]
> Ces deux features sont les entrées principales du Random Forest au niveau trame.

---

### Bloc 3 — Caractéristiques de fenêtre (`window_features`)

```python
def window_features(df, B):
    """Caractéristiques génériques par fenêtre (utilisées par le LOF)."""
```

**Ce que ça fait :**
- Découpe la trace en fenêtres temporelles de 100 ms.
- Pour chaque fenêtre, calcule 6 indicateurs statistiques :

| Feature | Signification | Attaque ciblée |
|:---|:---|:---|
| `n_msgs` | Nombre de trames dans la fenêtre | DoS (explosion de volume) |
| `n_ids` | Nombre d'IDs CAN distincts | Fuzzy (IDs aléatoires) |
| `n_unknown` | Trames avec un ID jamais vu en nominal | Tout type d'injection |
| `frac_early` | % de trames arrivant trop tôt (< 50% de leur période) | DoS, injections périodiques |
| `n_dlc_bad` | Trames avec DLC incohérent par rapport au nominal | Fuzzy, Gear, RPM |
| `min_ratio` | Ratio min(dt / période_nominale) | Injections à haute fréquence |

---

### Bloc 4 — Moteur de détection hybride (`analyse`)

```python
def analyse(df, B, k=None, lof_thr=None):
    """Forêt aléatoire (attaques connues) + LOF (anomalies), décision par fenêtre."""
```

**C'est le cœur du système.** Il implémente une **double barrière de détection** :

```
                 ┌─────────────────────────────────┐
   Trame CAN ───►│  MOTEUR 1 : Random Forest (RF)   │
                 │  Entrées : can_id, dlc,           │
                 │            dt_same_id, dt_prev    │
                 │  Sortie  : Normal / DoS / Fuzzy   │
                 │           / Gear / RPM             │
                 └────────────┬────────────────────┘
                              │ Comptage par fenêtre
                              ▼
                 ┌─────────────────────────────────┐
                 │ susp_rf ≥ k (k=6) ?              │
                 │ → alert_rf = True                 │
                 └────────────┬────────────────────┘
                              │
                              ▼
                 ┌─────────────────────────────────┐
   Fenêtre  ───►│  MOTEUR 2 : LOF (non-supervisé)  │
                 │  Entrées : n_msgs, n_ids,         │
                 │            n_unknown, frac_early, │
                 │            n_dlc_bad, min_ratio   │
                 │  Sortie  : score_lof              │
                 └────────────┬────────────────────┘
                              │
                              ▼
                 ┌─────────────────────────────────┐
                 │ score_lof > seuil (13.42) ?       │
                 │ → alert_lof = True                │
                 └────────────┬────────────────────┘
                              │
                              ▼
              alert = alert_rf OR alert_lof
              source = "Forêt" | "LOF" | "Forêt + LOF"
              type   = "DoS" | "Fuzzy" | ... | "Inconnue (anomalie)"
```

**Paramètres du modèle pré-entraîné :**
- **Random Forest** : 50 arbres, profondeur libre, entraîné sur HCRL Car-Hacking (60/20/20 chronologique).
- **LOF** : 30 voisins, seuil automatique recalibré à 13.42.
- **27 IDs CAN connus** dans le dictionnaire de référence.
- **Données d'entraînement** : 2 millions de lignes par fichier d'attaque, découpage 60/20/20.

---

### Bloc 5 — Post-traitement (`alert_episodes`, `evaluate`)

**`alert_episodes`** : Regroupe les fenêtres en alerte consécutives en **épisodes lisibles**.
- Tolérance de 2 fenêtres (200 ms) pour fusionner des alertes proches.
- Résultat : tableau avec `début (s)`, `fin (s)`, `durée (s)`, `type`, `source`, `fenêtres`, `score LOF max`.

**`evaluate`** : Calcule les métriques de performance si les étiquettes sont présentes.
- `rappel (fenêtres)` : proportion des fenêtres d'attaque réellement détectées.
- `fausses alertes / min` : métrique clé pour l'acceptabilité industrielle.

---

## 📁 Fichier 2 — `app.py` (4 869 octets)
**Rôle : Interface utilisateur web interactive (Streamlit)**

C'est la **façade visuelle** du système. L'utilisateur interagit uniquement avec ce fichier. Il est découpé en plusieurs sections :

### Section 1 — Chargement du modèle

```python
@st.cache_resource
def load_bundle(path=MODEL_PATH):
    return joblib.load(path)
```

Le modèle est chargé **une seule fois** grâce au cache Streamlit. Il n'est rechargé que si le serveur redémarre.

### Section 2 — Barre latérale (Sidebar)

```
╔═══════════════════════════╗
║ 1. Fichier                ║
║   📂 Uploader (.csv/.txt) ║
║   Commencer à la ligne    ║
║   Nb max de messages      ║
║                           ║
║ 2. Réglages               ║
║   k (seuil RF)   [slider] ║
║   Seuil LOF      [input]  ║
║                           ║
║   [Bouton ANALYSER]       ║
╚═══════════════════════════╝
```

### Section 3 — Métriques de résumé

5 indicateurs affichés dès que l'analyse est terminée :
- Nombre de messages lus
- Durée totale de l'enregistrement
- Nombre d'IDs CAN uniques
- Nombre d'IDs inconnus
- Nombre d'épisodes d'alerte

### Section 4 — Visualisation Altair

Graphique interactif chronologique :
- Courbe grise : densité de trafic (messages / fenêtre)
- Points colorés : fenêtres en alerte, avec tooltip (type, source, score LOF)

### Section 5 — Évaluation (si étiquettes disponibles)

Affiche les 4 métriques clés : fenêtres d'attaque, rappel, fausses alertes, fausses alertes/min.

### Section 6 — Exports

Trois boutons de téléchargement :
1. `alertes.csv` — tableau des épisodes d'alerte
2. `fenetres.csv` — toutes les fenêtres avec leurs scores
3. `rapport_execution.json` — métadonnées complètes de l'analyse

---

## 📁 Fichier 3 — `models/autocan_ids.joblib` (7.7 Mo)
**Rôle : Bundle ML pré-entraîné — Le cerveau figé**

C'est un dictionnaire Python sérialisé par `joblib`. Il contient **tout** ce dont le système a besoin pour analyser un nouveau fichier :

| Clé | Contenu | Rôle |
|:---|:---|:---|
| `version` | `"AutoCAN-IDS v1.0"` | Traçabilité |
| `date` | `"2026-11-13"` | Traçabilité |
| `sklearn_version` | Numéro de version | Compatibilité |
| `rf` | Objet `RandomForestClassifier` | Moteur supervisé |
| `feats_rf` | `['can_id', 'dlc', 'dt_same_id', 'dt_prev']` | Features RF |
| `k_rf` | `6` | Seuil de persistance |
| `lof` | Objet `LocalOutlierFactor` | Moteur non-supervisé |
| `scaler` | Objet `StandardScaler` | Normalisation LOF |
| `lof_feats` | `['n_msgs', 'n_ids', ...]` | Features LOF |
| `lof_thr` | `13.42` | Seuil de décision LOF |
| `win` | `0.1` (secondes) | Taille de fenêtre |
| `period` | Série des périodes nominales par ID | Référence temporelle |
| `dlc_usual` | DLC habituel par ID | Référence structurelle |
| `classes` | `{0:'Normal', 1:'DoS', 2:'Fuzzy', 3:'Gear', 4:'RPM'}` | Étiquettes de classe |
| `donnees` | Description des données source | Reproductibilité |

> [!NOTE]
> Ce fichier est le résultat de la phase d'entraînement. Sans lui, le système ne peut pas démarrer (`st.stop()` est appelé).

---

## 📁 Fichier 4 — `requirements.txt` (65 octets)
**Rôle : Déclaration des dépendances Python**

```
streamlit       ← Interface web
pandas          ← Manipulation de données tabulaires
numpy           ← Calcul numérique vectorisé
altair          ← Visualisations déclaratives interactives
joblib          ← Sérialisation/désérialisation du modèle
pyarrow         ← Backend rapide pour pandas (Parquet, Arrow)
scikit-learn==1.6.1  ← ML (RF, LOF, StandardScaler) — version FIXÉE
```

> [!IMPORTANT]
> La version de scikit-learn est fixée à `1.6.1`. C'est **critique** : un modèle `.joblib` entraîné avec scikit-learn 1.6.1 ne peut pas être chargé avec une version différente sans risque d'erreur ou de comportement incorrect.

---

## 📁 Fichier 5 — `lancer_app.bat` (81 octets)
**Rôle : Script de démarrage Windows en un clic**

```batch
@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" -m streamlit run app.py
pause
```

**Ce que ça fait :**
1. Se positionne dans le répertoire du projet.
2. Utilise le Python de l'environnement virtuel local (`.venv`) — aucune installation globale requise.
3. Lance l'application Streamlit.
4. `pause` : maintient la fenêtre ouverte si une erreur survient, pour lire les messages.

---

## 📁 Fichier 6 — `.streamlit/config.toml` (29 octets)
**Rôle : Configuration du serveur Streamlit**

```toml
[server]
maxUploadSize = 500
```

**Ce que ça fait :** Augmente la limite de taille de fichier uploadable à **500 Mo** (défaut : 200 Mo). Indispensable car les fichiers CAN du dataset HCRL peuvent être volumineux.

---

## 🔄 Flux de données complet de bout en bout

```mermaid
flowchart TD
    A["👤 Utilisateur<br/>(Ingénieur test)"] -->|"Upload .csv/.txt"| B["app.py<br/>Sidebar"]
    B -->|"file_bytes + params"| C["autocan_core.py<br/>read_can()"]
    C -->|"DataFrame nettoyé"| D["add_time_features()"]
    D -->|"dt_same_id, dt_prev"| E["analyse()"]
    F["models/autocan_ids.joblib<br/>(RF + LOF + dictionnaires)"] -->|"Bundle B"| E
    E -->|"df avec pred par trame"| G["window_features()"]
    G -->|"wf : stats par fenêtre"| H["LOF.decision_function()"]
    E -->|"susp_rf par fenêtre"| I["Fusion alert_rf OR alert_lof"]
    H --> I
    I -->|"wf avec alertes"| J["alert_episodes()"]
    J -->|"épisodes consolidés"| K["app.py<br/>Affichage + Export"]
    K -->|"Dashboard interactif"| A
```

---

## 🎯 Synthèse : Pourquoi cette architecture est bien conçue

| Principe | Comment il est respecté |
|:---|:---|
| **Séparation des responsabilités** | `autocan_core.py` pur algorithme, `app.py` pure UI |
| **Pas de fuite de données** | Features calculées uniquement sur le passé |
| **Robustesse** | Double moteur RF + LOF : complémentaires, pas concurrents |
| **Reproductibilité** | Version scikit-learn fixée + bundle versionnée |
| **Utilisabilité** | Un double-clic sur `.bat` suffit |
| **Extensibilité** | Ajouter un 3e moteur dans `analyse()` sans toucher à l'UI |

---

## ⚠️ Limites identifiées

1. **Mémoire** : Toute la trace est chargée en RAM. Sur de très gros fichiers, utiliser `nrows`.
2. **LOF en production** : Le LOF de scikit-learn est en mode `novelty=False`, il ne peut pas prédire de nouveaux points normalement — ici contourné par `decision_function()` directement.
3. **Temps réel** : Ce prototype est **hors-ligne uniquement**. Une version temps réel nécessiterait une architecture streaming (ex. Kafka + Faust).
4. **IDs inconnus légitimes** : Un outil OBD branché génère des IDs inconnus qui pourraient déclencher le LOF (faux positif).
