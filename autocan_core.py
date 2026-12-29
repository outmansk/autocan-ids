"""Cœur d'AutoCAN IDS : lecture des fichiers CAN, caractéristiques et détection."""
import io

import numpy as np
import pandas as pd

HEX = {f"{i:02x}": i for i in range(256)}
HEX.update({k.upper(): v for k, v in HEX.items()})
BYTE_COLS = [f"b{i}" for i in range(8)]


# ---------- 1. Lecture ----------
def read_can(file_bytes, nrows=None, skip=0):
    """Lit un fichier Car-Hacking (.csv) ou normal_run_data (.txt).
    Renvoie (DataFrame, has_labels)."""
    head = file_bytes[:200].decode(errors="ignore")
    if head.startswith("Timestamp:"):
        return _read_txt(file_bytes, nrows, skip), False
    return _read_csv(file_bytes, nrows, skip)


def _read_csv(b, nrows, skip):
    raw = pd.read_csv(io.BytesIO(b), header=None, names=range(12), dtype=object,
                      nrows=nrows, skiprows=skip)
    raw = raw.dropna(subset=[0, 1, 2]).reset_index(drop=True)
    dlc = raw[2].astype(int).clip(0, 8).to_numpy()
    lab = raw.to_numpy(dtype=object)[np.arange(len(raw)), np.minimum(3 + dlc, 11)]
    has_labels = bool(np.isin(lab, ["R", "T"]).all())

    ids = {s: int(s, 16) for s in raw[1].unique()}
    df = pd.DataFrame({"timestamp": raw[0].astype(float),
                       "can_id": raw[1].map(ids).astype(int),
                       "dlc": dlc})
    for i in range(8):
        df[f"b{i}"] = raw[3 + i].where(i < dlc).map(HEX).fillna(-1).astype(int)
    if has_labels:
        df["is_attack"] = (lab == "T").astype(int)
    return df, has_labels


def _read_txt(b, nrows, skip):
    rows = []
    for i, line in enumerate(b.decode(errors="ignore").splitlines()):
        if i < skip:
            continue
        if nrows and len(rows) >= nrows:
            break
        t = line.split()
        if len(t) < 7:
            continue
        dlc = int(t[6])
        data = [int(x, 16) for x in t[7:7 + dlc]] + [-1] * (8 - dlc)
        rows.append([float(t[1]), int(t[3], 16), dlc, *data])
    return pd.DataFrame(rows, columns=["timestamp", "can_id", "dlc", *BYTE_COLS])


# ---------- 2. Caractéristiques ----------
def add_time_features(df):
    """Intervalle depuis le dernier message du même ID et depuis le message précédent (passé uniquement)."""
    df = df.sort_values("timestamp").reset_index(drop=True)
    df["dt_same_id"] = df.groupby("can_id")["timestamp"].diff().fillna(-1)
    df["dt_prev"] = df["timestamp"].diff().fillna(0)
    return df


def window_features(df, B):
    """Caractéristiques génériques par fenêtre (utilisées par le LOF)."""
    known = df.can_id.isin(B["period"].index)
    ratio = df.dt_same_id / df.can_id.map(B["period"])
    tmp = pd.DataFrame({
        "w": df.w,
        "can_id": df.can_id,
        "unknown": (~known).astype(int),
        "early": (known & (df.dt_same_id > 0) & (ratio < 0.5)).astype(int),
        "dlc_bad": (known & (df.dlc != df.can_id.map(B["dlc_usual"]))).astype(int),
        "ratio": ratio.where(known & (df.dt_same_id > 0)),
    })
    g = tmp.groupby("w")
    wf = pd.DataFrame({
        "n_msgs": g.size(),
        "n_ids": g.can_id.nunique(),
        "n_unknown": g.unknown.sum(),
        "frac_early": g.early.mean(),
        "n_dlc_bad": g.dlc_bad.sum(),
        "min_ratio": g.ratio.min().fillna(1.0),
    })
    if "is_attack" in df:
        wf["att"] = df.groupby("w").is_attack.max()
    return wf


# ---------- 3. Détection ----------
def analyse(df, B, k=None, lof_thr=None):
    """Forêt aléatoire (attaques connues) + LOF (anomalies), décision par fenêtre."""
    return analyse_fenetres(add_time_features(df), B, k, lof_thr)


def analyse_fenetres(df, B, k=None, lof_thr=None, rf=None):
    """Comme `analyse`, pour un tableau qui a déjà dt_same_id et dt_prev.
    `rf` permet d'essayer une autre forêt (scripts d'évaluation) sans toucher au modèle."""
    k = k or B["k_rf"]
    thr = B["lof_thr"] if lof_thr is None else lof_thr
    names = B["classes"]

    df = df.sort_values("timestamp").reset_index(drop=True)
    df["w"] = ((df.timestamp - df.timestamp.min()) // B["win"]).astype(int)
    df["pred"] = (rf or B["rf"]).predict(df[B["feats_rf"]])

    wf = window_features(df, B)
    wf["t_start"] = df.groupby("w").timestamp.min() - df.timestamp.min()
    wf["susp_rf"] = (df.pred != 0).groupby(df.w).sum()

    s = df[df.pred != 0].groupby(["w", "pred"]).size().reset_index(name="n")
    typ = s.sort_values("n").drop_duplicates("w", keep="last").set_index("w")["pred"]
    wf["type_rf"] = typ.reindex(wf.index).fillna(0).astype(int).map(names)

    wf["score_lof"] = -B["lof"].decision_function(B["scaler"].transform(wf[B["lof_feats"]]))
    wf["alert_rf"] = wf.susp_rf >= k
    wf["alert_lof"] = wf.score_lof > thr
    wf["alert"] = wf.alert_rf | wf.alert_lof
    wf["source"] = np.select([wf.alert_rf & wf.alert_lof, wf.alert_rf, wf.alert_lof],
                             ["Forêt + LOF", "Forêt", "LOF"], "")
    wf["type"] = np.where(wf.alert_rf, wf.type_rf,
                          np.where(wf.alert_lof, "Inconnue (anomalie)", ""))
    return df, wf


def alert_episodes(wf, win, gap=2):
    """Regroupe les fenêtres en alerte consécutives en épisodes."""
    cols = ["début (s)", "fin (s)", "durée (s)", "type", "source", "fenêtres", "score LOF max"]
    a = wf[wf.alert]
    if a.empty:
        return pd.DataFrame(columns=cols)
    grp = (a.index.to_series().diff() > gap + 1).cumsum()
    ep = a.groupby(grp).agg(
        debut=("t_start", "min"), fin=("t_start", "max"),
        type=("type", lambda s: s.value_counts().index[0]),
        source=("source", lambda s: ", ".join(sorted(set(s)))),
        fenetres=("alert", "size"), lof_max=("score_lof", "max"))
    ep["fin"] += win
    ep["duree"] = ep.fin - ep.debut
    ep = ep.rename(columns={"debut": "début (s)", "fin": "fin (s)", "duree": "durée (s)",
                            "fenetres": "fenêtres", "lof_max": "score LOF max"})
    return ep[cols].round(3).reset_index(drop=True)


def verifier_episodes(wf, gap=2):
    """Pour chaque épisode d'alerte (même découpage et même ordre que `alert_episodes`) :
    True si au moins une de ses fenêtres en alerte est étiquetée attaque (vraie attaque),
    False sinon (fausse alerte). Demande les étiquettes R/T (colonne `att`)."""
    a = wf[wf.alert]
    if a.empty:
        return np.array([], dtype=bool)
    grp = (a.index.to_series().diff() > gap + 1).cumsum()
    return (a.groupby(grp)["att"].max() == 1).to_numpy()


def evaluate(wf):
    """Métriques si le fichier contient les étiquettes R/T."""
    att, al = wf.att.to_numpy() == 1, wf.alert.to_numpy()
    minutes = (wf.t_start.max() - wf.t_start.min()) / 60 or 1
    tp, fn, fp = (al & att).sum(), (~al & att).sum(), (al & ~att).sum()
    return {"fenêtres d'attaque": int(att.sum()),
            "rappel (fenêtres)": tp / (tp + fn) if tp + fn else float("nan"),
            "fausses alertes": int(fp),
            "fausses alertes / min": fp / minutes}


# ---------- 4. Courbe précision-rappel ----------
def score_combine(wf, k, thr):
    """Un seul score par fenêtre pour la règle « forêt OU LOF ».
    Fenêtre en alerte au réglage (k, thr) <=> score >= 1. Faire varier le seuil t sur ce score
    revient à remplacer k par t·k et le seuil LOF par t·thr en même temps."""
    lof = np.nan_to_num(wf.score_lof.to_numpy(dtype=float), posinf=1e12)
    return np.maximum(wf.susp_rf.to_numpy() / k, lof / thr)


def precision_rappel(alert, att):
    alert, att = np.asarray(alert, bool), np.asarray(att) == 1
    tp, fp, fn = (alert & att).sum(), (alert & ~att).sum(), (~alert & att).sum()
    return (tp / (tp + fp) if tp + fp else 1.0), (tp / (tp + fn) if tp + fn else float("nan"))


def courbe_pr(wf, k, thr):
    """Courbe précision-rappel du score combiné, AUC-PR (précision moyenne) et point de réglage."""
    from sklearn.metrics import average_precision_score, precision_recall_curve
    att = wf.att.to_numpy() == 1
    s = score_combine(wf, k, thr)
    p, r, t = precision_recall_curve(att, s)
    courbe = pd.DataFrame({"rappel": r[:-1], "précision": p[:-1], "t": t})
    # garder au plus ~300 points pour l'affichage
    if len(courbe) > 300:
        courbe = courbe.iloc[np.unique(np.linspace(0, len(courbe) - 1, 300).astype(int))]
    point = precision_rappel((wf.susp_rf >= k) | (wf.score_lof > thr), att)
    return courbe.reset_index(drop=True), float(average_precision_score(att, s)), point


def episodes_attaque(att, gap=2):
    """Fenêtres d'attaque consécutives (au plus `gap` fenêtres sans attaque entre deux) -> [(début, fin)]
    en positions de lignes. Même définition que le notebook 04."""
    idx = np.flatnonzero(np.asarray(att) == 1)
    if len(idx) == 0:
        return []
    coupe = np.flatnonzero(np.diff(idx) > gap + 1)
    debuts = np.r_[idx[0], idx[coupe + 1]]
    fins = np.r_[idx[coupe], idx[-1]]
    return list(zip(debuts, fins))
