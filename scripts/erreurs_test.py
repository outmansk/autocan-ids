"""Tâche 4 — 5 erreurs réelles du modèle sur le TEST, avec leurs messages CAN.

Réglages figés (k = 6, seuil LOF 13,42). Une erreur = une fenêtre de 100 ms où l'alerte ne
correspond pas à la vérité (R/T) : fausse alerte (trafic normal signalé) ou attaque manquée.
Choix automatique et reproductible, sans tri à la main :
  * les 2 fausses alertes les plus nettes (plus grand score LOF, puis plus de suspects forêt) ;
  * les 3 fenêtres d'attaque manquées qui contiennent le plus de messages d'attaque,
    en prenant au plus une par fichier tant que c'est possible.

Sortie : resultats/erreurs_test.md (lignes CSV d'origine + prédiction de la forêt par message)
Lancer : .venv\\Scripts\\python.exe scripts\\erreurs_test.py
"""
import numpy as np
import pandas as pd

import commun

B = commun.charger_modele()
NOMS = B["classes"]
MAX_MSGS = 14


def hexa(v):
    return "" if v < 0 else f"{v:02x}"


def tableau_messages(m, att_mode):
    # messages d'attaque ou suspects d'abord, puis le reste dans l'ordre du temps
    prio = (m.is_attack == 1) | (m.pred != 0)
    m = pd.concat([m[prio], m[~prio]]).head(MAX_MSGS).sort_values("timestamp")
    lignes = ["| ligne CSV | horodatage | ID | DLC | données | étiquette | forêt | Δt même ID (ms) |",
              "|---:|---:|:---:|:---:|:---|:---:|:---:|---:|"]
    for r in m.itertuples():
        data = " ".join(hexa(getattr(r, f"b{i}")) for i in range(r.dlc))
        dt = "—" if r.dt_same_id < 0 else f"{r.dt_same_id * 1000:.2f}"
        lignes.append(f"| {r.ligne_csv:,} | {r.timestamp:.6f} | {r.can_id:04x} | {r.dlc} | {data} | "
                      f"{'T' if r.is_attack else 'R'} | {NOMS[r.pred]} | {dt} |")
    return "\n".join(lignes)


def main():
    erreurs, messages = [], {}
    for nom in commun.ATTAQUES:
        msgs, wf = commun.fenetres(nom, "test", B)
        messages[nom] = msgs
        n_att = msgs.groupby("w").is_attack.sum()
        e = wf[wf.alert != (wf.att == 1)].copy()
        e["fichier"], e["n_att_msgs"] = nom, n_att.reindex(e.index).to_numpy()
        e["erreur"] = np.where(e.att == 1, "Attaque manquée", "Fausse alerte")
        erreurs.append(e)
        print(f"  {nom:5s} : {int((e.erreur == 'Fausse alerte').sum())} fausses alertes, "
              f"{int((e.erreur == 'Attaque manquée').sum())} fenêtres d'attaque manquées")
    E = pd.concat(erreurs).reset_index()

    fa = E[E.erreur == "Fausse alerte"].sort_values(["score_lof", "susp_rf"], ascending=False).head(2)
    fn = E[E.erreur == "Attaque manquée"].sort_values("n_att_msgs", ascending=False)
    choix_fn = fn.drop_duplicates("fichier").head(3)
    if len(choix_fn) < 3:
        choix_fn = pd.concat([choix_fn, fn.drop(choix_fn.index)]).head(3)
    choix = pd.concat([fa, choix_fn])

    out = ["# 5 erreurs réelles sur le jeu de test (lignes 1 600 000 → 2 000 000)", "",
           "Généré par `scripts/erreurs_test.py`. Réglages figés : k = 6, seuil LOF = 13,42, fenêtre 100 ms.",
           f"Erreurs au total sur le test : {int((E.erreur == 'Fausse alerte').sum())} fausses alertes et "
           f"{int((E.erreur == 'Attaque manquée').sum())} fenêtres d'attaque manquées (4 fichiers).", ""]
    for i, r in enumerate(choix.itertuples(), 1):
        m = messages[r.fichier]
        m = m[m.w == r.w]
        out += [f"## {i}. {r.erreur} — fichier {r.fichier}, t = {r.t_start:.1f} s après le début du test", "",
                f"- Messages dans la fenêtre : {r.n_msgs} (dont {int(r.n_att_msgs)} étiquetés attaque « T »)",
                f"- Messages jugés suspects par la forêt : {r.susp_rf} (alerte forêt si ≥ {B['k_rf']})",
                f"- Score LOF : {r.score_lof:.2f} (alerte LOF si > {B['lof_thr']:.2f})",
                f"- IDs différents : {r.n_ids}, IDs inconnus : {r.n_unknown}, messages en avance : "
                f"{r.frac_early:.0%}, DLC anormaux : {r.n_dlc_bad}, plus petit rapport à la période : {r.min_ratio:.2f}",
                "", tableau_messages(m, r.att), ""]
    (commun.RESULTATS / "erreurs_test.md").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(l for l in out if l.startswith("## ")))
    print("Écrit : resultats/erreurs_test.md")


if __name__ == "__main__":
    main()
