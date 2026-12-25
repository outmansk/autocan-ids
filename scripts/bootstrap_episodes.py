"""Tâche 3 — Intervalles de confiance à 95 % par bootstrap des épisodes d'attaque (TEST).

Réglages figés (k = 6, seuil LOF 13,42, choisis sur la validation). Sur le test (1,6 M → 2 M),
on découpe les fenêtres d'attaque en épisodes (même définition que le notebook 04), puis on
tire 2 000 fois les épisodes avec remise. Pour chaque tirage : taux d'épisodes détectés et
rappel des fenêtres d'attaque. IC = percentiles 2,5 % et 97,5 %.
Quand tous les épisodes sont détectés, le bootstrap donne [100 % ; 100 %] : on ajoute donc
l'intervalle exact de Clopper-Pearson, plus honnête avec peu d'épisodes.

Sortie : resultats/bootstrap_episodes.csv
Lancer : .venv\\Scripts\\python.exe scripts\\bootstrap_episodes.py [val|test]
"""
import sys

import numpy as np
import pandas as pd
from scipy.stats import beta

import commun

N_TIRAGES, GRAINE = 2000, 42
B = commun.charger_modele()


def clopper_pearson(x, n, a=0.05):
    lo = beta.ppf(a / 2, x, n - x + 1) if x > 0 else 0.0
    hi = beta.ppf(1 - a / 2, x + 1, n - x) if x < n else 1.0
    return lo, hi


def bootstrap(ep, rng):
    det, fa, fd = ep.détecté.to_numpy(float), ep.fen_attaque.to_numpy(), ep.fen_détectées.to_numpy()
    idx = rng.integers(0, len(ep), size=(N_TIRAGES, len(ep)))
    taux_ep = det[idx].mean(1)
    rappel = fd[idx].sum(1) / fa[idx].sum(1)
    q = lambda v: np.percentile(v, [2.5, 97.5])  # noqa: E731
    return q(taux_ep), q(rappel)


def main(nom_partie="test"):
    rng = np.random.default_rng(GRAINE)
    lignes = []
    tous = {}
    for nom in commun.ATTAQUES:
        _, wf = commun.fenetres(nom, nom_partie, B)
        att, wid = wf.att.to_numpy(), wf.index.to_numpy()
        for meth, alert in {"Hybride": wf.alert, "Forêt seule": wf.alert_rf,
                            "LOF seul": wf.alert_lof}.items():
            ep = commun.detection_episodes(alert.to_numpy(), att, wid, B["win"])
            tous.setdefault(meth, []).append(ep)
            lignes.append(ligne(nom, meth, ep, rng))
    for meth, eps in tous.items():
        lignes.append(ligne("4 fichiers", meth, pd.concat(eps, ignore_index=True), rng))
    out = pd.DataFrame(lignes)
    out.insert(0, "partie", nom_partie)
    out.to_csv(commun.RESULTATS / f"bootstrap_episodes{'' if nom_partie == 'test' else '_' + nom_partie}.csv",
               index=False)
    pd.set_option("display.width", 250)
    print(out.round(4).to_string(index=False))


def ligne(nom, meth, ep, rng):
    n, x = len(ep), int(ep.détecté.sum())
    (e_lo, e_hi), (r_lo, r_hi) = bootstrap(ep, rng)
    cp_lo, cp_hi = clopper_pearson(x, n)
    return {"fichier": nom, "méthode": meth, "épisodes": n, "détectés": x, "taux épisodes": x / n,
            "IC95 bootstrap bas": e_lo, "IC95 bootstrap haut": e_hi,
            "IC95 Clopper-Pearson bas": cp_lo, "IC95 Clopper-Pearson haut": cp_hi,
            "rappel fenêtres": ep.fen_détectées.sum() / ep.fen_attaque.sum(),
            "rappel IC95 bas": r_lo, "rappel IC95 haut": r_hi,
            "délai médian (ms)": ep.délai_ms.median()}


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "test")
