# 🎓 Présentation du projet AutoCAN IDS — Guide pour la soutenance

---

## 🚗 C'EST QUOI LE PROJET ? (Explication simple)

> **Problème réel :** Une voiture moderne contient jusqu'à 100 calculateurs électroniques (moteur, freins, boîte de vitesses, airbags...) qui communiquent entre eux via un réseau appelé **bus CAN**. Ce réseau **n'a aucune sécurité native** (pas d'authentification, pas de chiffrement) : n'importe qui connecté à la prise OBD ou à un calculateur compromis peut injecter des messages frauduleux.

> **Solution développée :** AutoCAN IDS est un **système de détection d'intrusions (IDS)** complet combinant :
> 1. Un moteur d'apprentissage supervisé (**Random Forest**) pour identifier les attaques connues (DoS, Fuzzy, Gear Spoofing, RPM Spoofing).
> 2. Un moteur non-supervisé (**Local Outlier Factor — LOF**) pour détecter les attaques inédites (zero-day).
> 3. Une **interface web locale (Streamlit)** pour charger les enregistrements CAN, visualiser la chronologie des alertes et exporter les rapports.

---

## 📍 OÙ SONT LES SCRIPTS ET L'ENTRAÎNEMENT ?

> **Tout existe et est désormais disponible à la fois en ligne sur Google Colab et en local dans votre projet !**

| Composant | Rôle | Emplacement en ligne (Colab) | Emplacement local |
|:---|:---|:---:|:---:|
| **Notebook 01** | Exploration des données (EDA) & calcul des features temporelles ($dt$) | [📓 01_chargement_exploration.ipynb](https://colab.research.google.com/drive/1odYwAjmj-E72LfdOY_rhb7kvPfEQudxu) | [`notebooks/01_chargement_exploration.ipynb`](file:///c:/Users/PC/Desktop/5%20eme%20annes%20guere/IA%20pour%20les%20secteurs%20intelligents/autocan_app/notebooks/01_chargement_exploration.ipynb) |
| **Notebook 02** | Comparaison des modèles (Baseline vs Arbre de décision vs Random Forest) | [📓 02_modeles.ipynb](https://colab.research.google.com/drive/14pJ_u9YYqwSwpvsw0n-wAJOmUeChO8YD) | [`notebooks/02_modeles.ipynb`](file:///c:/Users/PC/Desktop/5%20eme%20annes%20guere/IA%20pour%20les%20secteurs%20intelligents/autocan_app/notebooks/02_modeles.ipynb) |
| **Notebook 03** | Entraînement multi-classe (5 classes), fenêtrage 100 ms & optimisation de $k=6$ | [📓 03_multiclasse_fenetres.ipynb](https://colab.research.google.com/drive/1zKYR_iIzNUST6Hg6cfoCJ0EwEE0LkjOI) | [`notebooks/03_multiclasse_fenetres.ipynb`](file:///c:/Users/PC/Desktop/5%20eme%20annes%20guere/IA%20pour%20les%20secteurs%20intelligents/autocan_app/notebooks/03_multiclasse_fenetres.ipynb) |
| **Notebook 04** | Entraînement LOF (zero-day) + **génération du bundle `autocan_ids.joblib`** | [📓 04_attaque_inconnue_LOF.ipynb](https://colab.research.google.com/drive/1ym25VoVvCu70f90-o70Pc3CdLWhWgr7d) | [`notebooks/04_attaque_inconnue_LOF.ipynb`](file:///c:/Users/PC/Desktop/5%20eme%20annes%20guere/IA%20pour%20les%20secteurs%20intelligents/autocan_app/notebooks/04_attaque_inconnue_LOF.ipynb) |
| **Modèle final** | Fichier sérialisé utilisé par l'application pour prédire sans réentraîner | `models/autocan_ids.joblib` sur Google Drive | [`models/autocan_ids.joblib`](file:///c:/Users/PC/Desktop/5%20eme%20annes%20guere/IA%20pour%20les%20secteurs%20intelligents/autocan_app/models/autocan_ids.joblib) |

---

## 🏗️ ARCHITECTURE DU SYSTÈME (à présenter à la prof)

```mermaid
flowchart TD
    subgraph Phase_1["PHASE 1 : RECHERCHE & ENTRAÎNEMENT (Colab & notebooks/)"]
        A["Dataset HCRL (Car-Hacking)"] --> B["Notebook 01 : Ingestion & EDA"]
        B --> C["Notebook 02 : Benchmark Arbre vs Forêt"]
        C --> D["Notebook 03 : Multi-classe & Seuil k=6"]
        D --> E["Notebook 04 : Moteur LOF & Sauvegarde"]
        E --> F["models/autocan_ids.joblib (8 Mo)"]
    end

    subgraph Phase_2["PHASE 2 : DÉPLOIEMENT & INFÉRENCE (autocan_app/)"]
        F --> G["autocan_core.py (Moteur Hybride RF + LOF)"]
        H["Fichier CAN à analyser (.csv / .txt)"] --> G
        G --> I["app.py (Tableau de bord Streamlit)"]
        I --> J["Visualisation Altair & Alertes consolidées"]
        I --> K["Exports CSV / JSON"]
    end
```

---

## ⭐ LA PARTIE LA PLUS IMPORTANTE : `analyse()` dans `autocan_core.py`

Le cœur algorithmique repose sur une **double barrière de détection** :

```python
def analyse(df, B, k=None, lof_thr=None):
    # 1. MOTEUR SUPERVISÉ : Random Forest (trame par trame sur 4 features)
    df["pred"] = B["rf"].predict(df[["can_id", "dlc", "dt_same_id", "dt_prev"]])
    
    # 2. SEUIL DE PERSISTANCE TEMPORELLE (filtrage du bruit par fenêtre de 100 ms)
    wf["alert_rf"] = wf.susp_rf >= k  # k = 6 messages suspects
    
    # 3. MOTEUR NON-SUPERVISÉ : Local Outlier Factor (anomalies macroscopiques)
    wf["score_lof"] = -B["lof"].decision_function(...)
    wf["alert_lof"] = wf.score_lof > thr  # seuil = 13.42
    
    # 4. FUSION DES DÉCISIONS
    wf["alert"] = wf.alert_rf | wf.alert_lof
```

**Pourquoi deux moteurs complémentaires ?**
- Le **Random Forest** est entraîné sur les signatures d'attaques connues : il est ultra-précis et identifie exactement le type (DoS, Fuzzy, Gear, RPM).
- Le **LOF** apprend uniquement le comportement du trafic sain : si une attaque inédite (zero-day) survient, le LOF détecte l'écart statistique même si la Forêt n'a jamais vu l'attaque.

---

## 🎯 DÉROULÉ RECOMMANDÉ DE LA SOUTENANCE (15 à 20 min)

### 1. Contexte & Problématique (2 min)
- Spécificités du bus CAN automobile : bus broadcast non authentifié.
- Enjeu : détecter les perturbations avant qu'elles n'atteignent des fonctions critiques (freinage, direction).

### 2. Exploration des données — [Notebook 01](https://colab.research.google.com/drive/1odYwAjmj-E72LfdOY_rhb7kvPfEQudxu) (3 min)
- Présentation du dataset HCRL Car-Hacking (Corée).
- Mise en évidence de l'anomalie temporelle :
  - Sur Gear Spoofing (`0x43f`), l'intervalle $\Delta t$ nominal est de **5.8 ms**, alors qu'en phase d'attaque il chute à **1.5 ms** (injection agressive).
- Création des caractéristiques clés : `dt_same_id` et `dt_prev`.

### 3. Comparatif des modèles — [Notebook 02](https://colab.research.google.com/drive/14pJ_u9YYqwSwpvsw0n-wAJOmUeChO8YD) (3 min)
- Découpage temporel chronologique strict 60/20/20 (aucune fuite du futur vers le passé).
- Comparaison entre Baseline, Arbre de décision et Random Forest sur 3 configurations de features ($A$, $B$, $C$).
- Choix de la configuration **$B$ (sans octets de données)** : $F_1 = 100\%$ sur DoS, $F_1 = 96\%$ sur Gear, avec une vitesse d'inférence de **0.82 µs par trame**.

### 4. Modèle multi-classe & fenêtrage temporel — [Notebook 03](https://colab.research.google.com/drive/1zKYR_iIzNUST6Hg6cfoCJ0EwEE0LkjOI) (4 min)
- Entraînement sur 8 millions de trames (5 classes).
- Fenêtrage temporel de $100\text{ ms}$.
- Optimisation du seuil de persistance : à $k=6$, les fausses alertes tombent à **0.0 alerte/min** sur la validation avec un rappel de **99.3%**.

### 5. Détection zero-day (LOF) — [Notebook 04](https://colab.research.google.com/drive/1ym25VoVvCu70f90-o70Pc3CdLWhWgr7d) (3 min)
- Démonstration du protocole *Leave-One-Attack-Out* :
  - Si l'attaque Fuzzy est retirée de l'apprentissage de la Forêt, celle-ci la rate à **0%**.
  - Le LOF, lui, détecte **100% des épisodes de Fuzzy** grâce à l'explosion du nombre d'IDs distincts par fenêtre.
  - Sauvegarde du modèle complet dans `autocan_ids.joblib`.

### 6. Démonstration live de l'application (4 min)
- Lancement de `lancer_app.bat`.
- Import d'un fichier de test du dataset.
- Présentation du tableau de bord Streamlit : métriques globales, chronologie interactive Altair, tableau des épisodes consolidés et exports de rapports d'exécution.

---

## 📊 RÉSULTATS OBTENUS SUR LE JEU DE TEST RÉSERVÉ

| Famille d'attaque | Rappel par fenêtre | Fausses alertes / min | Précision du type identifié |
|:---|:---:|:---:|:---:|
| **DoS** | **99.4 %** | **0.00** | **100 %** |
| **Fuzzy** | **98.3 %** | 0.16 | **100 %** |
| **Gear Spoofing** | **99.7 %** | **0.00** | **100 %** |
| **RPM Spoofing** | **99.7 %** | **0.00** | **100 %** |

---

## 💡 RÉPONSES AUX QUESTIONS CLÉS DU JURY

**"Pourquoi un Random Forest et pas un réseau de neurones profond (LSTM/CNN) ?"**
> "Le Random Forest offre un temps d'inférence extrêmement bas (moins de 1 microseconde par trame), ce qui est compatible avec les calculateurs embarqués de type microcontrôleur automobile (ex: AURIX TC3xx). De plus, il est facilement interprétable et évite le surapprentissage fréquent des réseaux profonds sur ces datasets."

**"Pourquoi agréger par fenêtres de 100 ms au lieu d'alerter à chaque trame ?"**
> "Une trame isolée peut subir un léger retard physique dû à l'arbitrage CAN (jitter légitime). Exiger $k=6$ trames suspectes dans une fenêtre de 100 ms permet d'éliminer la quasi-totalité des fausses alertes sans compromettre le temps de réaction humain ou système."

**"Pourquoi avoir deux modèles (Forêt + LOF) ?"**
> "La Forêt aléatoire est spécialisée sur les attaques qu'elle a déjà apprises. Le LOF est entraîné uniquement sur du trafic normal : il n'a besoin d'aucun exemple d'attaque pour détecter une anomalie de débit ou d'identifiant, ce qui protège contre les attaques zero-day."
