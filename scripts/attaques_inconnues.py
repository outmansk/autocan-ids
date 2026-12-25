"""Tâche 5 — Gear et RPM traités comme des attaques INCONNUES (script à part).

Le modèle enregistré connaît déjà Gear et RPM : pour simuler une attaque jamais vue, on
entraîne ici une forêt TEMPORAIRE sans cette attaque (mêmes réglages que le notebook 04 :
50 arbres, max_samples 300 000, min_samples_leaf 3, class_weight balanced_subsample,
random_state 42), sur les parties d'entraînement (lignes 0 → 1,2 M) des 3 autres fichiers.
Cette forêt reste en mémoire : models/autocan_ids.joblib n'est ni modifié ni réécrit.
Le LOF du modèle est réutilisé tel quel : il n'a appris que du trafic normal.
k = 6 et le seuil 13,42 restent ceux choisis sur la validation.
Évaluation sur le test (1,6 M → 2 M) du fichier de l'attaque mise de côté.

Sortie : resultats/attaques_inconnues.csv
Lancer : .venv\\Scripts\\python.exe scripts\\attaques_inconnues.py [Gear RPM Fuzzy DoS]
         (par défaut Gear et RPM ; Fuzzy sert de contrôle : le notebook donnait forêt 0/48, LOF 48/48)
"""
import sys
import time

import pandas as pd
from sklearn.ensemble import RandomForestClassifier

import commun

B = commun.charger_modele()


def foret_sans(x):
    tr = pd.concat([commun.partie(commun.charger(n), "train") for n in commun.ATTAQUES if n != x],
                   ignore_index=True)
    rf = RandomForestClassifier(n_estimators=50, max_samples=300_000, min_samples_leaf=3,
                                class_weight="balanced_subsample", n_jobs=-1, random_state=42)
    return rf.fit(tr[B["feats_rf"]], tr["y"])


def main(attaques):
    lignes = []
    for x in attaques:
        t0 = time.time()
        rf = foret_sans(x)
        _, wf = commun.fenetres(x, "test", B, rf=rf)
        att, wid, minutes = wf.att.to_numpy(), wf.index.to_numpy(), wf.attrs["minutes"]
        for meth, alert in {"Forêt sans cette attaque": wf.alert_rf,
                            "LOF (trafic normal seul)": wf.alert_lof,
                            "Hybride forêt OU LOF": wf.alert}.items():
            ep = commun.detection_episodes(alert.to_numpy(), att, wid, B["win"])
            lignes.append({"attaque inconnue": x, "méthode": meth,
                           **commun.taux(alert, att, minutes),
                           "épisodes": len(ep), "épisodes détectés": int(ep.détecté.sum()),
                           "délai médian (ms)": ep.délai_ms.median()})
        # type annoncé par la forêt sur les fenêtres d'attaque en alerte (l'attaque n'existe pas pour elle)
        types = wf.loc[wf.alert & (wf.att == 1), "type"].value_counts(normalize=True).round(3).to_dict()
        print(f"{x} traité en {time.time() - t0:.0f} s — types annoncés sur les attaques détectées : {types}")
    out = pd.DataFrame(lignes)
    out.to_csv(commun.RESULTATS / "attaques_inconnues.csv", index=False)
    pd.set_option("display.width", 200)
    print(out.round(4).to_string(index=False))


if __name__ == "__main__":
    main(sys.argv[1:] or ["Gear", "RPM"])
