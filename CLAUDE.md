# AutoCAN IDS — consignes pour Claude Code

Les consignes communes à tous les agents sont dans `AGENTS.md`, importé ici :

@AGENTS.md

## Spécifique à Claude Code

- Le second brain est dans `brain/` : commence par `brain/README.md`, puis `brain/07_etat_et_priorites.md`
  et `brain/08_pieges.md`. Mets-le à jour en fin de session (voir « Tenir le second brain à jour »).
- Thème de l'app dans `.streamlit/config.toml` (pas de CSS). Pas de déploiement sur Vercel :
  Streamlit Community Cloud, Hugging Face Spaces ou Render.
- Les copies de travail des sessions parallèles sont dans `.claude/worktrees/` (dossier ignoré par git).
  La pile `git stash` est partagée entre elles : ne jamais faire `git stash` / `git stash pop` sans étiquette.
- Console Windows : pour afficher des accents depuis Python, lancer avec `PYTHONIOENCODING=utf-8`
  (avec `python -I`, cette variable est ignorée : utiliser `sys.stdout.reconfigure(encoding="utf-8")`).
