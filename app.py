import datetime
import itertools
import json
from pathlib import Path

import altair as alt
import joblib
import numpy as np
import pandas as pd
import streamlit as st

from autocan_core import read_can, analyse, alert_episodes, evaluate, courbe_pr, episodes_attaque

st.set_page_config(page_title="AutoCAN IDS", page_icon=":material/directions_car:", layout="wide")

APP_DIR = Path(__file__).parent
MODEL_PATH = APP_DIR / "models" / "autocan_ids.joblib"
DATA_DIR = APP_DIR.parent / "data"  # jeux HCRL locaux (optionnel)
RES_DIR = APP_DIR / "resultats"  # sorties des scripts d'évaluation (scripts/)

# Couleur fixe par type d'alerte (bandes du graphique et tableau des épisodes)
TYPE_COLORS = {
    "DoS": "#DC2626",
    "Fuzzy": "#EA580C",
    "Gear": "#D97706",
    "RPM": "#DB2777",
    "Inconnue (anomalie)": "#7C3AED",
}


def fmt_int(n):
    return f"{int(n):,}".replace(",", " ")


@st.cache_resource
def load_bundle(path=MODEL_PATH):
    return joblib.load(path)


def read_local_slice(path, skip, nrows):
    """Lit seulement les lignes [skip, skip + nrows) d'un gros fichier local."""
    with open(path, "rb") as f:
        return b"".join(itertools.islice(f, skip, skip + nrows))


try:
    B = load_bundle()
except FileNotFoundError:
    st.error("Placez autocan_ids.joblib dans le dossier models/ puis relancez l'application.",
             title="Modèle introuvable")
    st.stop()

PRESETS = {"Sensible": 3, "Équilibré": int(B["k_rf"]), "Prudent": 10}
st.session_state.setdefault("k", int(B["k_rf"]))
st.session_state.setdefault("thr", float(B["lof_thr"]))
st.session_state.setdefault("preset", "Équilibré")


def apply_preset():
    p = st.session_state.preset
    if p:
        st.session_state.k = PRESETS[p]
        st.session_state.thr = float(B["lof_thr"])


local_files = sorted(DATA_DIR.glob("*.csv")) if DATA_DIR.is_dir() else []

# ====================== Barre latérale ======================
with st.sidebar:
    st.markdown("### :material/directions_car: AutoCAN IDS")
    st.caption(f"{B['version']} · entraîné le {B['date']}")

    st.subheader(":material/database: Données")
    source = "Importer"
    if local_files:
        source = st.segmented_control("Source", ["Importer", "Jeu HCRL local"],
                                      default="Importer", required=True, width="stretch")
    up, local_path = None, None
    if source == "Importer":
        up = st.file_uploader("Enregistrement CAN", type=["csv", "txt"],
                              help="Fichier Car-Hacking (.csv) ou normal_run_data (.txt).")
    else:
        local_path = st.selectbox("Fichier", local_files, format_func=lambda p: p.name)

    with st.expander("Plage de lecture", icon=":material/tune:"):
        skip = st.number_input("Commencer à la ligne", 0, 10_000_000, 1_600_000 if local_files else 0,
                               step=100_000,
                               help="La partie test des jeux HCRL commence vers la ligne 1 600 000.")
        nrows = st.number_input("Nombre max de messages", 10_000, 5_000_000, 400_000, step=100_000)

    st.subheader(":material/radar: Détection")
    st.segmented_control("Sensibilité", list(PRESETS), key="preset", on_change=apply_preset,
                         width="stretch",
                         help="Sensible : plus d'alertes. Prudent : moins de fausses alertes.")
    with st.expander("Réglages avancés", icon=":material/settings:"):
        st.slider("k : messages suspects par fenêtre (forêt)", 1, 20, key="k")
        st.number_input("Seuil LOF", step=1.0, key="thr")
    st.caption(f"k = {st.session_state.k} · seuil LOF = {st.session_state.thr:.1f}")

    go = st.button("Analyser", type="primary", icon=":material/play_arrow:", width="stretch")
    st.caption("Prototype académique, analyse hors ligne. Les alertes sont une aide à la "
               "décision : l'ingénieur garde l'interprétation finale.")

# ====================== Lancement de l'analyse ======================
if go:
    if up is None and local_path is None:
        st.toast("Choisissez d'abord un enregistrement CAN.", icon=":material/warning:")
    else:
        name = up.name if up is not None else local_path.name
        with st.status(f"Analyse de {name}…", expanded=False) as status:
            st.write("Lecture et contrôle du fichier")
            try:
                if up is not None:
                    df, has_labels = read_can(up.getvalue(), nrows=int(nrows), skip=int(skip))
                else:
                    raw = read_local_slice(local_path, int(skip), int(nrows))
                    df, has_labels = read_can(raw, nrows=int(nrows))
            except Exception as e:  # noqa: BLE001
                status.update(label="Fichier illisible", state="error")
                st.error(f"Vérifiez le format du fichier. Détail : {e}", title="Fichier illisible")
                st.stop()
            if df.empty:
                status.update(label="Aucun message exploitable", state="error")
                st.stop()
            st.write("Détection (forêt aléatoire + LOF)")
            k, thr = int(st.session_state.k), float(st.session_state.thr)
            df, wf = analyse(df, B, k, thr)
            status.update(label=f"Analyse terminée : {name}", state="complete")
        st.session_state.res = (df, wf, has_labels)
        st.session_state.meta = {
            "fichier": name, "ligne_depart": int(skip), "messages": len(df),
            "k": k, "seuil_lof": thr, "modele": B["version"], "fenetre_s": B["win"],
            "date_analyse": datetime.datetime.now().isoformat(timespec="seconds"),
        }

# ====================== Accueil (aucun résultat) ======================
if "res" not in st.session_state:
    st.title("Détection d'intrusions sur le bus CAN")
    st.markdown("AutoCAN IDS analyse un enregistrement du bus CAN d'un véhicule et repère les "
                "attaques **connues** (DoS, Fuzzy, Gear, RPM) avec une forêt aléatoire, et les "
                "attaques **inconnues** avec un détecteur d'anomalies (LOF) entraîné sur du "
                "trafic sain.")

    with st.grid(3, gap="medium"):
        for icon, title, text in [
            (":material/upload_file:", "1. Chargez un enregistrement",
             "Un fichier .csv Car-Hacking ou .txt, depuis la barre latérale."),
            (":material/tune:", "2. Choisissez la sensibilité",
             "« Équilibré » est le réglage choisi sur la validation (k = 6)."),
            (":material/play_arrow:", "3. Lancez l'analyse",
             "Verdict, chronologie des attaques, épisodes et exports."),
        ]:
            with st.container(border=True, height="stretch"):
                st.markdown(f"**{icon} {title}**")
                st.caption(text)

    st.subheader("Résultats sur le jeu de test HCRL")
    with st.container(horizontal=True):
        st.metric("Rappel moyen (fenêtres)", "99,3 %", border=True,
                  help="Système complet (forêt OU LOF), 4 fichiers, partie test : "
                       "de 98,5 % (Fuzzy) à 99,9 % (RPM).")
        st.metric("Fausses alertes / min", "0 à 0,36", border=True,
                  help="Système complet, partie test : 0 pour Gear et RPM, 0,16 pour Fuzzy, "
                       "0,36 pour DoS (2 erreurs du LOF). Objectif : 0,05.")
        st.metric("Précision du type", "100 %", border=True,
                  help="Forêt seule (notebook 03) : bon nom d'attaque pour les attaques connues.")
        st.metric("Attaque inconnue (LOF)", "100 %", border=True,
                  help="Épisodes détectés quand l'attaque est retirée de l'apprentissage de la forêt "
                       "(testé pour les 4 attaques).")

    with st.expander("Architecture à double moteur", icon=":material/account_tree:"):
        st.mermaid_chart("""
flowchart LR
    A[Trames CAN] --> B[Intervalles temporels]
    B --> C[Forêt aléatoire<br/>attaques connues]
    B --> D[Fenêtres de 100 ms]
    D --> E[LOF<br/>anomalies]
    C --> F{Alerte forêt<br/>OU LOF}
    E --> F
    F --> G[Épisodes d'alerte]
""")
    st.stop()

# ====================== Résultats ======================
df, wf, has_labels = st.session_state.res
meta = st.session_state.meta
eps = alert_episodes(wf, B["win"])

duree = df.timestamp.max() - df.timestamp.min()
ids = df.can_id.unique()
n_unknown_ids = int((~np.isin(ids, B["period"].index.to_numpy())).sum())
frac_alert = float(wf.alert.mean()) if len(wf) else 0.0
m = evaluate(wf) if has_labels else None

with st.container(horizontal=True, vertical_alignment="center"):
    st.title(meta["fichier"], width="content")
    st.badge(f"{fmt_int(meta['messages'])} messages", color="gray")
    st.badge(f"k = {meta['k']} · LOF = {meta['seuil_lof']:.1f}", color="gray")
    if has_labels:
        st.badge("Étiquettes R/T", icon=":material/label:", color="blue")

# ---- Verdict ----
if eps.empty:
    st.success(f"{fmt_int(len(wf))} fenêtres de 100 ms analysées, aucune n'a déclenché d'alerte.",
               title="Aucune intrusion détectée", icon=":material/verified_user:")
else:
    dominant = eps.groupby("type")["fenêtres"].sum().idxmax()
    st.error(f"Type dominant : {dominant} · première alerte à {eps['début (s)'].iloc[0]:.1f} s · "
             f"{frac_alert:.1%} des fenêtres en alerte",
             title=f"Trafic suspect : {len(eps)} épisode{'s' if len(eps) > 1 else ''} d'alerte",
             icon=":material/gpp_bad:")

# ---- Indicateurs ----
with st.grid(4, gap="small"):
    st.metric("Messages", fmt_int(len(df)), border=True, height="stretch")
    st.metric("Durée", f"{duree:.0f} s", border=True, height="stretch")
    st.metric("IDs CAN inconnus", f"{n_unknown_ids} / {len(ids)}", border=True, height="stretch",
              help="IDs absents du trafic sain vu à l'entraînement.")
    if m is not None:
        st.metric("Rappel (fenêtres)", f"{m['rappel (fenêtres)']:.1%}", border=True, height="stretch",
                  help="Part des fenêtres d'attaque étiquetées qui ont déclenché une alerte.")
    else:
        st.metric("Fenêtres en alerte", f"{frac_alert:.1%}", border=True, height="stretch")

tab_overview, tab_windows, tab_eval, tab_exports = st.tabs(
    [":material/timeline: Vue d'ensemble", ":material/table_rows: Fenêtres",
     ":material/fact_check: Évaluation", ":material/download: Exports"])

# ---- Vue d'ensemble : chronologie + épisodes ----
with tab_overview:
    sel = st.session_state.get("eps_table")
    sel_rows = sel.selection.rows if sel is not None else []
    domain = None
    if sel_rows and sel_rows[0] < len(eps):
        e = eps.iloc[sel_rows[0]]
        pad = max(2.0, 0.5 * e["durée (s)"])
        domain = [max(0.0, e["début (s)"] - pad), e["fin (s)"] + pad]

    plot = wf.reset_index()[["t_start", "n_msgs", "alert", "type", "source", "susp_rf", "score_lof"]]
    bands = eps.rename(columns={"début (s)": "debut", "fin (s)": "fin"})
    color = alt.Color("type:N", title="Type d'alerte",
                      scale=alt.Scale(domain=list(TYPE_COLORS), range=list(TYPE_COLORS.values())),
                      legend=alt.Legend(orient="top"))
    if domain is None:
        domain = [0.0, float(plot.t_start.max() + B["win"])]
    x_scale = alt.Scale(domain=domain, nice=False)
    x = alt.X("t_start:Q", title="temps (s)", scale=x_scale)
    zoom = alt.selection_interval(bind="scales", encodings=["x"])

    band_layer = alt.Chart(bands).mark_rect(opacity=0.18, clip=True).encode(
        x=alt.X("debut:Q", scale=x_scale), x2="fin:Q", color=color,
        tooltip=[alt.Tooltip("type:N", title="type"), alt.Tooltip("debut:Q", title="début (s)"),
                 alt.Tooltip("fin:Q", title="fin (s)"), "source:N"])
    traffic = alt.Chart(plot).mark_line(color="#94A3B8", strokeWidth=1.2, clip=True).encode(
        x=x, y=alt.Y("n_msgs:Q", title="messages / fenêtre")).add_params(zoom)
    pts = alt.Chart(plot).transform_filter("datum.alert").mark_circle(size=12, opacity=0.7, clip=True).encode(
        x=x, y="n_msgs:Q", color=color,
        tooltip=[alt.Tooltip("t_start:Q", title="temps (s)", format=".1f"), "n_msgs", "type",
                 "source", alt.Tooltip("susp_rf:Q", title="suspects forêt"),
                 alt.Tooltip("score_lof:Q", title="score LOF", format=".2f")])
    top = alt.layer(band_layer, traffic, pts).properties(height=260, width="container")

    lof_y = alt.Scale(type="symlog")  # le score varie de 0 à plusieurs milliers
    lof_line = alt.Chart(plot).mark_area(line={"color": "#7C3AED"}, color="#7C3AED", opacity=0.15, clip=True).encode(
        x=x, y=alt.Y("score_lof:Q", title="score LOF", scale=lof_y))
    thr_rule = alt.Chart(pd.DataFrame({"thr": [meta["seuil_lof"]]})).mark_rule(
        color="#7C3AED", strokeDash=[4, 4]).encode(y=alt.Y("thr:Q", scale=lof_y))
    bottom = alt.layer(lof_line, thr_rule).properties(height=110, width="container")

    with st.container(border=True):
        with st.container(horizontal=True, vertical_alignment="center"):
            st.markdown("**Chronologie du trafic et des alertes**")
            st.space("stretch")
            st.caption("Glissez pour déplacer, molette pour zoomer · sélectionnez un épisode pour le cadrer")
        st.altair_chart(alt.vconcat(top, bottom).resolve_scale(x="shared"), width="stretch",
                        alt="Messages par fenêtre de 100 ms et score LOF, avec les épisodes d'alerte colorés par type")

    with st.container(border=True):
        st.markdown("**Épisodes d'alerte**")
        if eps.empty:
            st.caption("Aucun épisode sur cet enregistrement.")
        else:
            def type_style(v):
                c = TYPE_COLORS.get(v)
                return f"background-color: {c}22; color: {c}; font-weight: 600" if c else ""

            st.dataframe(
                eps.style.map(type_style, subset=["type"]),
                hide_index=True, key="eps_table", on_select="rerun", selection_mode="single-row",
                column_config={
                    "début (s)": st.column_config.NumberColumn("Début", format="%.1f s"),
                    "fin (s)": st.column_config.NumberColumn("Fin", format="%.1f s"),
                    "durée (s)": st.column_config.NumberColumn("Durée", format="%.1f s"),
                    "type": st.column_config.TextColumn("Type"),
                    "source": st.column_config.TextColumn("Détecté par"),
                    "fenêtres": st.column_config.NumberColumn("Fenêtres"),
                    "score LOF max": st.column_config.ProgressColumn(
                        "Score LOF max", format="%.1f", min_value=0.0,
                        max_value=float(max(eps["score LOF max"].max(), meta["seuil_lof"]))),
                },
                alt="Épisodes d'alerte détectés")

# ---- Fenêtres ----
with tab_windows:
    show = st.segmented_control("Afficher", ["Fenêtres en alerte", "Toutes"],
                                default="Fenêtres en alerte", required=True)
    view = wf.reset_index()
    if show == "Fenêtres en alerte":
        view = view[view.alert]
    st.caption(f"{fmt_int(len(view))} fenêtres de {B['win'] * 1000:.0f} ms")
    st.dataframe(
        view[["t_start", "n_msgs", "n_ids", "n_unknown", "frac_early", "n_dlc_bad",
              "susp_rf", "score_lof", "type", "source"]],
        hide_index=True,
        column_config={
            "t_start": st.column_config.NumberColumn("Début", format="%.1f s"),
            "n_msgs": "Messages", "n_ids": "IDs", "n_unknown": "IDs inconnus",
            "frac_early": st.column_config.NumberColumn("Messages en avance", format="percent"),
            "n_dlc_bad": "DLC anormaux", "susp_rf": "Suspects forêt",
            "score_lof": st.column_config.NumberColumn("Score LOF", format="%.2f"),
            "type": "Type", "source": "Détecté par",
        },
        alt="Caractéristiques de chaque fenêtre analysée")

# ---- Évaluation ----
with tab_eval:
    if m is None:
        st.info("Ce fichier ne contient pas les étiquettes R/T : l'évaluation n'est pas disponible. "
                "Utilisez un fichier Car-Hacking (.csv) pour comparer les alertes à la vérité terrain.",
                title="Pas d'étiquettes", icon=":material/info:")
    else:
        meta["evaluation"] = {key: (float(v) if v == v else None) for key, v in m.items()}
        att, al = wf.att.to_numpy() == 1, wf.alert.to_numpy()
        with st.grid(4, gap="small"):
            st.metric("Fenêtres d'attaque", fmt_int(m["fenêtres d'attaque"]), border=True)
            st.metric("Rappel (fenêtres)", f"{m['rappel (fenêtres)']:.1%}", border=True)
            st.metric("Fausses alertes", fmt_int(m["fausses alertes"]), border=True)
            st.metric("Fausses alertes / min", f"{m['fausses alertes / min']:.2f}", border=True)
        ep_att = episodes_attaque(wf.att.to_numpy())
        ep_vus = sum(bool(al[s:e + 1].any()) for s, e in ep_att)
        with st.container(horizontal=True):
            with st.container(border=True):
                st.markdown("**Matrice de confusion (fenêtres)**")
                st.table(pd.DataFrame(
                    {"Alerte": [int((al & att).sum()), int((al & ~att).sum())],
                     "Pas d'alerte": [int((~al & att).sum()), int((~al & ~att).sum())]},
                    index=["Attaque réelle", "Trafic normal"]))
            with st.container(border=True):
                st.markdown("**Épisodes d'attaque**")
                st.metric("Épisodes détectés", f"{ep_vus} / {len(ep_att)}",
                          help="Fenêtres d'attaque consécutives regroupées (au plus 2 fenêtres d'écart). "
                               "Un épisode est détecté si au moins une de ses fenêtres est en alerte.")
                meta["evaluation"]["episodes_detectes"] = f"{ep_vus}/{len(ep_att)}"

        # ---- Courbe précision-rappel du fichier analysé ----
        st.subheader("Courbe précision-rappel")
        if att.all() or not att.any():
            st.info("La courbe a besoin de fenêtres normales et de fenêtres d'attaque dans le fichier.",
                    icon=":material/info:")
        else:
            courbe, auc_pr, (p0, r0) = courbe_pr(wf, meta["k"], meta["seuil_lof"])
            st.caption(
                f"Chaque point fait varier k et le seuil LOF ensemble (k × t et seuil × t). "
                f"Le losange est le réglage utilisé : k = {meta['k']}, seuil LOF = {meta['seuil_lof']:.2f}. "
                f"Sur ce fichier, une courbe au hasard serait à {att.mean():.0%} de précision.")
            with st.grid(3, gap="small"):
                st.metric("AUC-PR", f"{auc_pr:.4f}", border=True,
                          help="Aire sous la courbe précision-rappel (précision moyenne).")
                st.metric("Précision au réglage", f"{p0:.2%}", border=True)
                st.metric("Rappel au réglage", f"{r0:.2%}", border=True)
            point = pd.DataFrame({"rappel": [r0], "précision": [p0],
                                  "réglage": [f"k = {meta['k']}, LOF = {meta['seuil_lof']:.2f}"]})
            base = alt.Chart(courbe).mark_line(interpolate="step-after").encode(
                x=alt.X("rappel:Q", title="Rappel", scale=alt.Scale(zero=False)),
                y=alt.Y("précision:Q", title="Précision", scale=alt.Scale(zero=False)),
                tooltip=[alt.Tooltip("rappel:Q", format=".4f"), alt.Tooltip("précision:Q", format=".4f"),
                         alt.Tooltip("t:Q", title="facteur t", format=".2f")])
            marque = alt.Chart(point).mark_point(shape="diamond", size=200, filled=True, color="#DC2626").encode(
                x="rappel:Q", y="précision:Q", tooltip=["réglage", alt.Tooltip("précision:Q", format=".4f"),
                                                        alt.Tooltip("rappel:Q", format=".4f")])
            st.altair_chart(base + marque, alt=f"Courbe précision-rappel du fichier, AUC-PR {auc_pr:.3f}")

        # ---- Référence : courbe sur la validation HCRL (scripts/) ----
        with st.expander("Courbe de référence sur la validation HCRL", icon=":material/insights:"):
            if not (RES_DIR / "courbe_pr_validation.csv").exists():
                st.caption("Lancez `scripts/courbe_pr_validation.py` et `scripts/reference_debit.py` "
                           "pour afficher cette courbe.")
            else:
                cv = pd.read_csv(RES_DIR / "courbe_pr_validation.csv")
                cr_path = RES_DIR / "courbe_pr_reference_validation.csv"
                cr = pd.read_csv(cr_path) if cr_path.exists() else pd.DataFrame()
                grille = pd.read_csv(RES_DIR / "grille_k_lof_validation.csv")
                auc_v = pd.read_csv(RES_DIR / "auc_pr_validation.csv")
                ret = grille[(grille.k == int(B["k_rf"])) & np.isclose(grille.seuil_lof, B["lof_thr"])].iloc[0]
                st.caption(
                    "Lignes 1 200 000 → 1 600 000 des 4 fichiers HCRL (fenêtres de 100 ms). "
                    f"AUC-PR du modèle hybride : {auc_v['AUC-PR'].iloc[0]:.4f}. Réglage retenu "
                    f"(k = 6, seuil 13,42) : précision {ret['précision']:.2%}, rappel {ret['rappel']:.2%}, "
                    f"{ret['FA/min']:.3f} fausse alerte par minute. La référence « nombre de messages "
                    "par fenêtre » montre qu'un simple compteur ne suffit pas.")
                pts = []
                for d in [cv, cr]:
                    if len(d):
                        idx = np.unique(np.linspace(0, len(d) - 1, 300).astype(int))
                        pts.append(d.iloc[idx][["méthode", "rappel", "précision"]])
                courbes = pd.concat(pts)
                lignes = alt.Chart(courbes).mark_line(interpolate="step-after").encode(
                    x=alt.X("rappel:Q", title="Rappel"), y=alt.Y("précision:Q", title="Précision"),
                    color=alt.Color("méthode:N", title=None, legend=alt.Legend(orient="bottom")))
                marque = alt.Chart(pd.DataFrame([ret])).mark_point(
                    shape="diamond", size=200, filled=True, color="#DC2626").encode(
                    x="rappel:Q", y="précision:Q",
                    tooltip=["k", "seuil_lof", alt.Tooltip("précision:Q", format=".4f"),
                             alt.Tooltip("rappel:Q", format=".4f"), alt.Tooltip("FA/min:Q", format=".3f")])
                st.altair_chart(lignes + marque,
                                alt="Validation HCRL : le modèle hybride domine la référence par nombre de messages")

# ---- Exports ----
with tab_exports:
    with st.grid(3, gap="small"):
        for title, text, data, fname, mime in [
            ("Alertes", "Un épisode par ligne.", eps.to_csv(index=False), "alertes.csv", "text/csv"),
            ("Fenêtres analysées", "Toutes les caractéristiques par fenêtre de 100 ms.",
             wf.reset_index().to_csv(index=False), "fenetres.csv", "text/csv"),
            ("Rapport d'exécution", "Fichier, réglages, modèle et évaluation.",
             json.dumps(meta, indent=2, ensure_ascii=False), "rapport_execution.json",
             "application/json"),
        ]:
            with st.container(border=True, height="stretch"):
                st.markdown(f"**{title}**")
                st.caption(text)
                st.download_button(fname, data, fname, mime, icon=":material/download:",
                                   width="stretch")
