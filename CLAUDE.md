# AutoCAN IDS — consignes pour les assistants IA

Détecteur d'intrusions sur le bus CAN automobile : forêt aléatoire (attaques connues : DoS, Fuzzy,
Gear, RPM) + LOF (anomalies inconnues), interface Streamlit. Projet académique, analyse hors ligne.

- Explication complète : `docs/EXPLICATION_PROJET.md`. Point d'entrée court : `docs/CONTEXT.md`.
- `autocan_core.py` = lecture, caractéristiques, détection. `app.py` = interface Streamlit uniquement.
- L'entraînement se fait dans les notebooks Colab (`notebooks/`). L'app ne fait que l'inférence avec
  `models/autocan_ids.joblib` : ne pas réentraîner ni modifier ce fichier.
- `scikit-learn==1.6.1` est figé (version du modèle enregistré) : ne pas le mettre à jour.
- Lancer : `.venv\Scripts\python.exe -m streamlit run app.py` (ou `lancer_app.bat`). Python 3.12, Windows.
- Données HCRL dans `../data/*.csv` (hors dépôt, 190–240 Mo chacune). Partie test = lignes
  1 600 000 → 2 000 000 ; avant, ce sont des données d'entraînement/validation.
- Réglages validés : fenêtre 100 ms, k = 6, seuil LOF = 13,42.
- Thème dans `.streamlit/config.toml` (pas de CSS). Pas de déploiement sur Vercel : Streamlit
  Community Cloud, Hugging Face Spaces ou Render.
- Documentation et interface en français.
