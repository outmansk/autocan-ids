"""Tâche 1 — Courbe précision-rappel et AUC-PR sur la VALIDATION (lignes 1,2 M → 1,6 M).

On fait varier k (nombre de messages suspects pour la forêt) et le seuil LOF, puis on place
le réglage retenu (k = 6, seuil 13,42) sur la courbe. Unité : la fenêtre de 100 ms.

Deux façons de faire varier les réglages :
  * une grille k × seuil LOF (chaque case = un point précision/rappel) ;
  * un score combiné  s = max(suspects / 6 ; score LOF / 13,42) : relever le seuil t de ce score
    multiplie k et le seuil LOF par t en même temps. Le réglage retenu est t = 1.
    L'AUC-PR (précision moyenne, sklearn) est calculée sur ce score.

Sorties dans resultats/ : courbe_pr_validation.csv, grille_k_lof_validation.csv,
auc_pr_validation.csv, courbe_pr_validation.html.
Lancer : .venv\\Scripts\\python.exe scripts\\courbe_pr_validation.py
"""
import altair as alt
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, precision_recall_curve

import commun
from commun import core

B = commun.charger_modele()
K0, THR0 = B["k_rf"], B["lof_thr"]


def fenetres_validation():
    morceaux = []
    for nom in commun.ATTAQUES:
        _, wf = commun.fenetres(nom, "val", B)
        morceaux.append(wf.assign(fichier=nom, minutes=wf.attrs["minutes"]))
        print(f"  {nom:5s} : {len(wf):,} fenêtres, {int(wf.att.sum()):,} avec attaque")
    return pd.concat(morceaux, ignore_index=True)


def main():
    print("Fenêtres de validation…")
    V = fenetres_validation()
    V.to_parquet(commun.dossier_donnees() / "cache_autocan" / "fenetres_val.parquet")
    minutes = V.groupby("fichier").minutes.first().sum()
    att = V.att.to_numpy() == 1

    # --- AUC-PR de chaque score (toutes les fenêtres de validation des 4 fichiers) ---
    scores = {"Hybride forêt OU LOF (score combiné)": core.score_combine(V, K0, THR0),
              "Forêt seule (nb de messages suspects)": V.susp_rf.to_numpy(float),
              "LOF seul (score LOF)": np.nan_to_num(V.score_lof.to_numpy(float), posinf=1e12)}
    lignes_auc = []
    for nom, s in scores.items():
        lignes_auc.append({"fichier": "4 fichiers", "score": nom,
                           "AUC-PR": average_precision_score(att, s)})
    for f, g in V.groupby("fichier"):
        lignes_auc.append({"fichier": f, "score": "Hybride forêt OU LOF (score combiné)",
                           "AUC-PR": average_precision_score(g.att == 1, core.score_combine(g, K0, THR0))})
    auc = pd.DataFrame(lignes_auc)

    # --- courbe du score combiné ---
    p, r, t = precision_recall_curve(att, scores["Hybride forêt OU LOF (score combiné)"])
    courbe = pd.DataFrame({"méthode": "Hybride forêt OU LOF", "rappel": r[:-1],
                           "précision": p[:-1], "t": t, "k": t * K0, "seuil_lof": t * THR0})

    # --- grille k × seuil LOF ---
    grille = []
    seuils = [2, 3, 4, 5, 6, 8, 10, 12, THR0, 15, 20, 30, 50, 100, np.inf]
    for k in [1, 2, 3, 4, 5, 6, 8, 10, 15, 20, 30, 50]:
        for thr in seuils:
            alert = (V.susp_rf >= k) | (V.score_lof > thr)
            m = commun.taux(alert, att, minutes)
            grille.append({"k": k, "seuil_lof": thr, **m})
    grille = pd.DataFrame(grille)

    retenu = grille[(grille.k == K0) & (grille.seuil_lof == THR0)].iloc[0]
    print("\nAUC-PR (validation) :")
    print(auc.round(4).to_string(index=False))
    print(f"\nRéglage retenu k = {K0}, seuil LOF = {THR0:.2f} : précision {retenu['précision']:.4f}, "
          f"rappel {retenu.rappel:.4f}, {retenu.FA} fausses alertes ({retenu['FA/min']:.3f}/min)")
    meilleur = grille.assign(f1=2 * grille["précision"] * grille.rappel / (grille["précision"] + grille.rappel))
    print("\n5 meilleurs réglages de la grille selon F1 (pour situer le réglage retenu) :")
    print(meilleur.sort_values("f1", ascending=False).head(5).round(4).to_string(index=False))

    courbe.to_csv(commun.RESULTATS / "courbe_pr_validation.csv", index=False)
    grille.to_csv(commun.RESULTATS / "grille_k_lof_validation.csv", index=False)
    auc.to_csv(commun.RESULTATS / "auc_pr_validation.csv", index=False)

    # --- graphique ---
    aff = courbe.iloc[np.unique(np.linspace(0, len(courbe) - 1, 400).astype(int))]
    ligne = alt.Chart(aff).mark_line().encode(
        x=alt.X("rappel:Q", scale=alt.Scale(domain=[0.9, 1], clamp=True)),
        y=alt.Y("précision:Q", scale=alt.Scale(domain=[0.98, 1], clamp=True)))
    pts_grille = alt.Chart(grille.replace(np.inf, 1e9)).mark_circle(size=25, opacity=.35, color="gray").encode(
        x="rappel:Q", y="précision:Q", tooltip=["k", "seuil_lof", "précision", "rappel", "FA/min"])
    pt = alt.Chart(pd.DataFrame([retenu])).mark_point(size=180, color="red", filled=True, shape="diamond").encode(
        x="rappel:Q", y="précision:Q", tooltip=["k", "seuil_lof", "précision", "rappel", "FA/min"])
    titre = f"Validation HCRL — AUC-PR hybride = {auc['AUC-PR'].iloc[0]:.3f} (losange : k = 6, seuil 13,42)"
    (pts_grille + ligne + pt).properties(width=600, height=400, title=titre).save(
        commun.RESULTATS / "courbe_pr_validation.html")
    print("\nFichiers écrits dans resultats/")


if __name__ == "__main__":
    main()
