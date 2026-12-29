# AGENTS.md — AutoCAN IDS

> Point d'entrée pour **tout agent IA** (Claude Code, Codex, Cursor, Copilot, Gemini…).
> Lis ce fichier en entier, puis [`brain/README.md`](brain/README.md). Le dossier `brain/` est le
> **second brain** du projet : la source de vérité. Si un autre document dit autre chose, c'est
> `brain/` qui a raison, et l'autre document est à corriger.

## Le projet en 5 lignes

AutoCAN IDS détecte des attaques sur le bus CAN d'une voiture à partir d'enregistrements (analyse
hors ligne). Deux détecteurs : une **forêt aléatoire** reconnaît les attaques connues (DoS, Fuzzy,
Gear, RPM) message par message ; un **LOF**, appris uniquement sur le trafic normal, signale les
fenêtres de 100 ms anormales (attaques inconnues). Le système sonne si l'un des deux sonne. Interface
**Streamlit**. Projet académique en cours, binôme Outman Skikin et Oussama Zouini.

## Règles à ne jamais enfreindre

1. Ne jamais réentraîner ni modifier `models/autocan_ids.joblib` (modèle final).
2. `scikit-learn==1.6.1` est figé (version du modèle enregistré) : ne pas le mettre à jour.
3. Les seuils (k, seuil LOF, seuil de la référence…) se règlent **sur la validation** (lignes
   1 200 000 → 1 600 000), jamais en regardant le test (lignes 1 600 000 → 2 000 000). Le test sert
   une seule fois, à mesurer.
4. Tout chiffre écrit doit venir d'une source vérifiable (notebook, script, fichier de résultats) :
   voir [`brain/05_resultats.md`](brain/05_resultats.md). Ne jamais recopier un chiffre d'un ancien
   document sans le vérifier : plusieurs étaient faux (voir [`brain/08_pieges.md`](brain/08_pieges.md)).
5. Le dépôt GitHub est **public** : rien de privé (mails, noms de tiers, entretiens, chemins personnels).
6. Ne pas commiter ni pousser sans la demande explicite de l'utilisateur.
7. Documentation et interface en **français**. L'utilisateur préfère des explications simples, avec
   peu de jargon, et ne veut pas dire que le projet est terminé tant qu'il ne l'est pas.

## Commandes

- Lancer l'app : `.venv\Scripts\python.exe -m streamlit run app.py` (ou `lancer_app.bat`).
  Python 3.12, Windows.
- Refaire les évaluations : commandes dans [`resultats/RESUME.md`](resultats/RESUME.md)
  (scripts dans `scripts/`).
- Données HCRL : `../data/*.csv`, **hors dépôt** (190 à 240 Mo chacune), ou dossier indiqué par la
  variable d'environnement `AUTOCAN_DATA`.

## Où est quoi

| Chemin | Rôle |
|---|---|
| `autocan_core.py` | lecture des fichiers, caractéristiques, détection, évaluation |
| `app.py` | interface Streamlit uniquement |
| `composants/` | composants d'interface sur mesure (animation 3D de l'accueil) |
| `models/autocan_ids.joblib` | modèle final : forêt + LOF + réglages (ne pas toucher) |
| `notebooks/01` → `04` | entraînement et expériences (Google Colab) |
| `scripts/`, `resultats/` | évaluations reproductibles en local et leurs résultats |
| `docs/` | documents pour humains (explication complète, rendus PDF) |
| `brain/` | **second brain** : tout ce qu'un agent doit savoir |

## Tenir le second brain à jour (en fin de chaque session)

1. [`brain/07_etat_et_priorites.md`](brain/07_etat_et_priorites.md) : ce qui est fait, en cours, à faire.
2. [`brain/10_journal.md`](brain/10_journal.md) : une ligne par session, avec une date absolue.
3. Nouveau chiffre → `05_resultats.md` (avec sa source). Nouvelle décision → `06_decisions.md`.
   Erreur ou piège découvert → `08_pieges.md`.
