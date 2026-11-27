import datetime
import json
from pathlib import Path

import altair as alt
import joblib
import numpy as np
import streamlit as st

from autocan_core import read_can, analyse, alert_episodes, evaluate

st.set_page_config(page_title="AutoCAN IDS", page_icon="🚗", layout="wide")


MODEL_PATH = Path(__file__).parent / "models" / "autocan_ids.joblib"


@st.cache_resource
def load_bundle(path=MODEL_PATH):
    return joblib.load(path)


try:
    B = load_bundle()
except FileNotFoundError:
    st.error("Modèle introuvable : placez autocan_ids.joblib dans le dossier models/.")
    st.stop()

st.title("🚗 AutoCAN IDS — Détection d'intrusions sur le bus CAN")
st.caption(f"{B['version']} · entraîné le {B['date']} · prototype académique, analyse hors ligne. "
           "Les alertes sont une aide à la décision : l'ingénieur garde l'interprétation finale.")

with st.sidebar:
    st.header("1. Fichier")
    up = st.file_uploader("Enregistrement CAN (.csv Car-Hacking ou .txt)", type=["csv", "txt"])
    skip = st.number_input("Commencer à la ligne", 0, 10_000_000, 0, step=100_000,
                           help="Pour la démo, utilisez la partie de test (ex. 1 600 000).")
    nrows = st.number_input("Nombre max de messages", 10_000, 5_000_000, 400_000, step=100_000)
    st.header("2. Réglages")
    k = st.slider("k : messages suspects par fenêtre (forêt)", 1, 20, int(B["k_rf"]))
    thr = st.number_input("Seuil LOF", value=float(B["lof_thr"]), step=1.0)
    go = st.button("Analyser", type="primary", disabled=up is None)

if up is None:
    st.info("Chargez un enregistrement CAN dans la barre latérale pour commencer.")
    st.stop()

if go:
    with st.spinner("Lecture et contrôle du fichier..."):
        try:
            df, has_labels = read_can(up.getvalue(), nrows=int(nrows), skip=int(skip))
        except Exception as e:  # noqa: BLE001
            st.error(f"Fichier illisible : {e}")
            st.stop()
    if df.empty:
        st.error("Aucun message exploitable dans ce fichier.")
        st.stop()
    with st.spinner("Détection en cours..."):
        df, wf = analyse(df, B, k, thr)
    st.session_state.res = (df, wf, has_labels)
    st.session_state.meta = {
        "fichier": up.name, "ligne_depart": int(skip), "messages": len(df),
        "k": k, "seuil_lof": thr, "modele": B["version"], "fenetre_s": B["win"],
        "date_analyse": datetime.datetime.now().isoformat(timespec="seconds"),
    }

if "res" not in st.session_state:
    st.stop()

df, wf, has_labels = st.session_state.res
eps = alert_episodes(wf, B["win"])

# ---- Résumé du fichier ----
duree = df.timestamp.max() - df.timestamp.min()
ids = df.can_id.unique()
n_unknown_ids = int((~np.isin(ids, B["period"].index.to_numpy())).sum())
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Messages", f"{len(df):,}")
c2.metric("Durée", f"{duree:.0f} s")
c3.metric("IDs CAN", len(ids))
c4.metric("IDs inconnus", n_unknown_ids)
c5.metric("Épisodes d'alerte", len(eps))

# ---- Chronologie ----
st.subheader("Chronologie du trafic et des alertes")
plot = wf.reset_index()[["t_start", "n_msgs", "alert", "type", "source", "susp_rf", "score_lof"]]
base = alt.Chart(plot).encode(x=alt.X("t_start:Q", title="temps (s)"))
line = base.mark_line(color="#888").encode(y=alt.Y("n_msgs:Q", title="messages / fenêtre"))
pts = base.transform_filter("datum.alert").mark_circle(size=40).encode(
    y="n_msgs:Q", color=alt.Color("type:N", title="type d'alerte"),
    tooltip=["t_start", "n_msgs", "type", "source", "susp_rf", "score_lof"])
st.altair_chart((line + pts).interactive(), use_container_width=True)

# ---- Alertes ----
st.subheader("Liste des alertes (épisodes)")
if eps.empty:
    st.success("Aucune alerte sur cet enregistrement.")
else:
    st.dataframe(eps, use_container_width=True, hide_index=True)

# ---- Évaluation si étiquettes ----
if has_labels:
    st.subheader("Évaluation (le fichier contient les étiquettes R/T)")
    m = evaluate(wf)
    e1, e2, e3, e4 = st.columns(4)
    e1.metric("Fenêtres d'attaque", m["fenêtres d'attaque"])
    e2.metric("Rappel (fenêtres)", f"{m['rappel (fenêtres)']:.1%}")
    e3.metric("Fausses alertes", m["fausses alertes"])
    e4.metric("Fausses alertes / min", f"{m['fausses alertes / min']:.2f}")
    st.session_state.meta["evaluation"] = {key: (float(v) if v == v else None) for key, v in m.items()}

# ---- Exports ----
st.subheader("Exports")
d1, d2, d3 = st.columns(3)
d1.download_button("Alertes (CSV)", eps.to_csv(index=False), "alertes.csv", "text/csv")
d2.download_button("Fenêtres analysées (CSV)", wf.reset_index().to_csv(index=False),
                   "fenetres.csv", "text/csv")
d3.download_button("Rapport d'exécution (JSON)",
                   json.dumps(st.session_state.meta, indent=2, ensure_ascii=False),
                   "rapport_execution.json", "application/json")
