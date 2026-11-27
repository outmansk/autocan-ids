# 📄 AutoCAN IDS — Ce qu'il faut mettre dans ton CV

---

## ✅ Option 1 — Ligne courte (rubrique Projets, format compact)

> Idéale si ton CV est en 1 page ou si l'espace est limité.

```
AutoCAN IDS | Python · Scikit-learn · Streamlit                     Nov. 2026
Prototype de détection d'intrusions sur bus CAN automobile par Machine Learning.
Modèle hybride Random Forest + LOF ; interface d'analyse hors-ligne avec export CSV.
```

---

## ✅ Option 2 — Bloc projet développé (format standard ingénieur)

> Format recommandé pour une candidature en cybersécurité, IA ou automobile.

---

### 📌 AutoCAN IDS — Système de Détection d'Intrusions sur Bus CAN Automobile
**Projet tutoré académique | Université Privée de Marrakech — 5e année Ingénieur**  
**Domaine :** Cybersécurité automobile · Machine Learning · Analyse de données embarquées  
**Période :** Novembre 2026

#### Description
Conception et développement d'un prototype logiciel de détection d'intrusions (IDS) sur le réseau CAN (Controller Area Network) d'un véhicule, à partir de fichiers d'enregistrement réels issus du dataset public **HCRL Car-Hacking**.

#### Réalisations techniques
- **Pipeline ML complet** : preprocessing, feature engineering temporel, entraînement, évaluation et déploiement
- **Modèle hybride à deux niveaux** :
  - **Random Forest supervisé** (50 arbres, 5 classes) pour la classification trame-par-trame des attaques connues (DoS, Fuzzy, Gear Spoofing, RPM Spoofing)
  - **Local Outlier Factor (LOF)** non-supervisé pour la détection d'anomalies inconnues (zero-day)
- **Feature engineering** orienté cybersécurité CAN : délais inter-trames, fréquence de répétition par ID, cohérence DLC, ratio de débit par fenêtre temporelle
- **Interface web interactive** développée avec Streamlit : upload de fichier, réglage des seuils, chronologie des alertes (Altair), export CSV et rapport JSON
- **Post-traitement des alertes** : regroupement en épisodes consolidés (début, fin, type, source, score LOF max)

#### Stack technique
`Python 3` · `Scikit-learn 1.6` · `Pandas` · `NumPy` · `Streamlit` · `Altair` · `Joblib`

#### Résultats & métriques
- Détection des 4 types d'attaques CAN documentées du dataset HCRL
- Évaluation au niveau fenêtre temporelle (100 ms) : rappel, fausses alertes/min
- Modèle pré-entraîné sur 2 M de trames par type d'attaque, découpage chronologique 60/20/20

---

## ✅ Option 3 — Format bullet points ATS (optimisé parsing automatique)

> À utiliser si tu postules via des plateformes RH (LinkedIn, Indeed, portails entreprises).

```
• Développé un IDS automobile en Python détectant 4 types d'attaques sur bus CAN
  (DoS, Fuzzy, Gear Spoofing, RPM Spoofing) avec un taux de rappel ≥ 90 %
• Implémenté un pipeline ML hybride (Random Forest supervisé + LOF non-supervisé)
  sur le dataset HCRL Car-Hacking (2 M de trames par classe d'attaque)
• Conçu une interface web de visualisation et d'analyse (Streamlit + Altair)
  avec export de rapports JSON et alertes CSV pour ingénieurs de validation
• Appliqué des méthodes de feature engineering temporel sur données CAN :
  délais inter-trames, cohérence DLC, fréquence d'apparition par identifiant
```

---

## 🏷️ Mots-clés à ne pas oublier (pour le référencement ATS)

> Colle ces termes dans la rubrique **Compétences** ou dans la description projet pour maximiser la visibilité auprès des recruteurs et des algorithmes de tri.

**IA / ML :**
`Machine Learning` · `Classification supervisée` · `Détection d'anomalies` · `Random Forest` · `Local Outlier Factor` · `Scikit-learn` · `Feature Engineering`

**Cybersécurité :**
`Intrusion Detection System (IDS)` · `Cybersécurité automobile` · `CAN Bus` · `Attack Detection` · `DoS` · `Zero-day detection`

**Développement :**
`Python` · `Streamlit` · `Pandas` · `NumPy` · `Altair` · `Joblib` · `Data Visualization`

**Données :**
`HCRL Car-Hacking Dataset` · `Analyse de trafic réseau` · `Time-series` · `Données embarquées`

---

## 🎯 Selon ton secteur cible — adapte le titre

| Tu vises... | Titre à utiliser |
|:---|:---|
| Cybersécurité | `Prototype IDS automobile — Détection d'intrusions sur CAN par ML` |
| IA / Data Science | `Pipeline ML hybride (RF + LOF) — Classification de trames CAN` |
| Industrie automobile | `Système de détection d'anomalies réseau CAN — Prototype HCRL` |
| Développement logiciel | `Application Python d'analyse de cybersécurité embarquée (Streamlit)` |
| Stage généraliste | `AutoCAN IDS — Projet IA appliquée à la sécurité automobile` |

---

## 💬 Ce que tu peux dire à l'oral en entretien

> Si un recruteur te demande de parler de ce projet :

**Version 30 secondes (pitch rapide) :**
> *"J'ai développé un système de détection d'intrusions pour le réseau CAN d'une voiture. Le CAN c'est le réseau interne qui fait communiquer tous les calculateurs du véhicule. J'ai entraîné un modèle hybride — un Random Forest pour les attaques connues, et un LOF pour détecter des anomalies inconnues — sur un dataset public de cybersécurité automobile, et j'ai créé une interface web complète pour analyser des fichiers CAN et visualiser les alertes."*

**Ce qui montre ta valeur ajoutée :**
- Tu as travaillé sur des **données réelles** (HCRL Car-Hacking, millions de trames)
- Tu as pris des **décisions d'architecture** (hybride RF + LOF, fenêtrage temporel)
- Tu as livré un **produit utilisable** de bout en bout, pas juste un notebook
- Tu connais la **contrainte industrielle** : minimiser les fausses alertes, pas seulement maximiser la précision

---

## 📎 Ce qu'il faut avoir sur GitHub pour accompagner le CV

> Si tu mets un lien GitHub dans ton CV, assure-toi d'avoir :

- [ ] Un `README.md` clair avec capture d'écran du dashboard
- [ ] Un `requirements.txt` à jour
- [ ] Le script `lancer_app.bat` ou équivalent Linux
- [ ] Une section **"Résultats"** avec les métriques obtenues
- [ ] Le script d'entraînement (ou au moins la description de la démarche)
- [ ] ⚠️ **Ne pas uploader** `autocan_ids.joblib` si > 100 Mo (utilise Git LFS ou fournis des instructions pour le régénérer)
