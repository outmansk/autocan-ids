"""Outils partagés par les scripts d'évaluation (lecture HCRL, découpage, fenêtres).

Découpage identique aux notebooks 03 et 04 : 2 000 000 premières lignes de chaque fichier,
triées par temps, puis 60 % entraînement / 20 % validation / 20 % test
(lignes 0-1,2 M / 1,2-1,6 M / 1,6-2 M). Les intervalles de temps (dt_same_id, dt_prev)
sont calculés sur les 2 M lignes avant le découpage, comme dans les notebooks.

Les CSV HCRL sont cherchés dans un dossier `data/` au-dessus du projet (ou AUTOCAN_DATA).
Une copie Parquet est gardée dans `data/cache_autocan/` pour aller plus vite (hors dépôt).
"""
import os
import sys
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))
import autocan_core as core  # noqa: E402

ATTAQUES = {"DoS": ("DoS_dataset.csv", 1), "Fuzzy": ("Fuzzy_dataset.csv", 2),
            "Gear": ("gear_dataset.csv", 3), "RPM": ("RPM_dataset.csv", 4)}
N_LIGNES = 2_000_000
PARTS = {"train": (0.0, 0.6), "val": (0.6, 0.8), "test": (0.8, 1.0)}
RESULTATS = RACINE / "resultats"
RESULTATS.mkdir(exist_ok=True)


def dossier_donnees():
    if os.environ.get("AUTOCAN_DATA"):
        return Path(os.environ["AUTOCAN_DATA"])
    for p in [RACINE, *RACINE.parents]:
        if (p / "data" / "DoS_dataset.csv").exists():
            return p / "data"
    sys.exit("Données HCRL introuvables : placez les CSV dans ../data ou définissez AUTOCAN_DATA.")


def charger_modele():
    return joblib.load(RACINE / "models" / "autocan_ids.joblib")  # lecture seule


def charger(nom):
    """Les 2 M premières lignes du fichier, triées, avec caractéristiques de temps et étiquette y."""
    cache = dossier_donnees() / "cache_autocan" / f"{nom.lower()}_2M.parquet"
    if cache.exists():
        return pd.read_parquet(cache)
    t0 = time.time()
    fichier, classe = ATTAQUES[nom]
    df, _ = core.read_can((dossier_donnees() / fichier).read_bytes(), nrows=N_LIGNES)
    df["ligne_csv"] = np.arange(1, len(df) + 1)  # numéro de ligne dans le CSV (aucune ligne vide)
    df = core.add_time_features(df)
    df["y"] = np.where(df.is_attack == 1, classe, 0)
    cache.parent.mkdir(exist_ok=True)
    df.to_parquet(cache, index=False)
    print(f"  {nom} : {len(df):,} lignes lues en {time.time() - t0:.0f} s (cache créé)")
    return df


def partie(df, nom_partie):
    a, b = PARTS[nom_partie]
    return df.iloc[int(len(df) * a):int(len(df) * b)].reset_index(drop=True)


def fenetres(nom, nom_partie, B, rf=None):
    """(messages, fenêtres) d'une partie d'un fichier, analysés avec le modèle (ou une autre forêt)."""
    part = partie(charger(nom), nom_partie)
    msgs, wf = core.analyse_fenetres(part, B, rf=rf)
    wf.attrs["minutes"] = (part.timestamp.max() - part.timestamp.min()) / 60
    return msgs, wf


def taux(alert, att, minutes):
    alert, att = np.asarray(alert, bool), np.asarray(att) == 1
    tp, fp, fn = (alert & att).sum(), (alert & ~att).sum(), (~alert & att).sum()
    return {"précision": tp / (tp + fp) if tp + fp else np.nan,
            "rappel": tp / (tp + fn) if tp + fn else np.nan,
            "FA": int(fp), "FA/min": fp / minutes}


def detection_episodes(alert, att, wid, win):
    """Pour chaque épisode d'attaque : détecté ?, fenêtres d'attaque, fenêtres détectées, délai (ms)."""
    alert = np.asarray(alert, bool)
    rows = []
    for s, e in core.episodes_attaque(att):
        seg_att = np.asarray(att[s:e + 1]) == 1
        hits = np.flatnonzero(alert[s:e + 1])
        rows.append({"début_fenêtre": int(wid[s]), "détecté": len(hits) > 0,
                     "fen_attaque": int(seg_att.sum()),
                     "fen_détectées": int((alert[s:e + 1] & seg_att).sum()),
                     "délai_ms": (wid[s + hits[0]] - wid[s]) * win * 1000 if len(hits) else np.nan})
    return pd.DataFrame(rows)
