"""Tâche 2 — Référence simple : « alerte si plus de X messages dans la fenêtre de 100 ms ».

X est réglé UNIQUEMENT sur la validation (lignes 1,2 M → 1,6 M des 4 fichiers) avec la même
règle que le projet : le plus petit X qui donne au plus 0,05 fausse alerte par minute.
Ensuite X est figé et appliqué une seule fois au test (1,6 M → 2 M), à côté du modèle hybride.

Sorties : resultats/reference_debit.csv, resultats/courbe_pr_reference_validation.csv
Lancer : .venv\\Scripts\\python.exe scripts\\reference_debit.py
"""
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, precision_recall_curve

import commun

OBJECTIF_FA_MIN = 0.05
B = commun.charger_modele()


def tables(nom_partie):
    cache = commun.dossier_donnees() / "cache_autocan" / f"fenetres_{nom_partie}.parquet"
    if cache.exists():
        return pd.read_parquet(cache)
    morceaux = []
    for nom in commun.ATTAQUES:
        _, wf = commun.fenetres(nom, nom_partie, B)
        morceaux.append(wf.assign(fichier=nom, minutes=wf.attrs["minutes"]))
    T = pd.concat(morceaux, ignore_index=True)
    T.to_parquet(cache)
    return T


def resultats(T, X, nom_partie):
    lignes = []
    groupes = [("4 fichiers", T)] + list(T.groupby("fichier"))
    for f, g in groupes:
        minutes = g.groupby("fichier").minutes.first().sum()
        regles = {f"Référence : plus de {X} messages / 100 ms": g.n_msgs > X,
                  "Hybride forêt (k = 6) OU LOF (13,42)": (g.susp_rf >= B["k_rf"]) | (g.score_lof > B["lof_thr"])}
        for meth, alert in regles.items():
            lignes.append({"partie": nom_partie, "fichier": f, "méthode": meth,
                           **commun.taux(alert, g.att, minutes)})
    return lignes


def main():
    V = tables("val")
    minutes_v = V.groupby("fichier").minutes.first().sum()
    normal = V.n_msgs[V.att == 0].to_numpy()
    # nombre de fausses alertes pour chaque X candidat = fenêtres normales avec plus de X messages
    candidats = np.arange(int(V.n_msgs.min()), int(V.n_msgs.max()) + 1)
    fa_min = np.array([(normal > x).sum() for x in candidats]) / minutes_v
    X = int(candidats[np.argmax(fa_min <= OBJECTIF_FA_MIN)])
    print(f"Validation : {minutes_v:.1f} min. Messages par fenêtre normale : médiane "
          f"{np.median(normal):.0f}, max {normal.max()}.")
    print(f"X retenu sur la validation = {X} (plus petit X avec ≤ {OBJECTIF_FA_MIN} FA/min)")

    att = V.att == 1
    p, r, t = precision_recall_curve(att, V.n_msgs)
    pd.DataFrame({"méthode": "Référence : nombre de messages", "rappel": r[:-1],
                  "précision": p[:-1], "seuil_messages": t}).to_csv(
        commun.RESULTATS / "courbe_pr_reference_validation.csv", index=False)
    print(f"AUC-PR du nombre de messages (validation) : {average_precision_score(att, V.n_msgs):.4f}")

    T = tables("test")
    out = pd.DataFrame(resultats(V, X, "validation") + resultats(T, X, "test"))
    out.insert(3, "X", X)
    out.to_csv(commun.RESULTATS / "reference_debit.csv", index=False)
    pd.set_option("display.width", 200)
    print(out.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
