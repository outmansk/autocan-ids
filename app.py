import datetime
import itertools
import json
from pathlib import Path

import altair as alt
import joblib
import numpy as np
import pandas as pd
import streamlit as st

from autocan_core import (read_can, analyse, alert_episodes, evaluate, courbe_pr, episodes_attaque,
                          verifier_episodes)
from composants.voiture_3d import voiture_3d

st.set_page_config(
    page_title="AutoCAN IDS", page_icon=":material/directions_car:", layout="wide",
    initial_sidebar_state=300,  # largeur de départ : les 3 choix de sensibilité tiennent sur une ligne
    menu_items={"Get help": None, "Report a bug": None,
                "About": "**AutoCAN IDS** : détection d'intrusions sur le bus CAN (forêt aléatoire + LOF). "
                         "Prototype académique, analyse hors ligne."})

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


NBSP = chr(0xA0)  # espace insécable : entre les milliers et avant %, sans retour à la ligne


def fmt_int(n):
    """Entier au format français : 400 000."""
    return f"{int(n):,}".replace(",", NBSP)


def fmt_num(x, d=1):
    """Nombre décimal au format français : 0,36."""
    return f"{x:,.{d}f}".replace(",", NBSP).replace(".", ",")


def fmt_pct(x, d=1):
    """Proportion entre 0 et 1 affichée en pourcentage français : 99,6 %."""
    return f"{fmt_num(100 * x, d)}{NBSP}%"


# Nombres des graphiques au format français (virgule décimale, espace entre milliers)
LOCALE_FR = alt.Locale(number=alt.NumberLocale(decimal=",", thousands=NBSP, grouping=[3],
                                               currency=["", f"{NBSP}€"]))


@st.cache_resource(show_spinner="Chargement du modèle…")
def load_bundle(path=MODEL_PATH):
    return joblib.load(path)


@st.cache_data(show_spinner=False)
def charger_bilan(res_dir):
    """Chiffres de la partie test lus dans resultats/ (sorties des scripts de scripts/), pour le
    bilan de l'accueil. Renvoie None si un fichier manque."""
    d = Path(res_dir)
    try:
        boot = pd.read_csv(d / "bootstrap_episodes.csv")
        ref = pd.read_csv(d / "reference_debit.csv")
        inc = pd.read_csv(d / "attaques_inconnues.csv")
    except FileNotFoundError:
        return None
    boot = boot[(boot.partie == "test") & (boot["méthode"] == "Hybride")].set_index("fichier")
    ref = ref[ref.partie == "test"]
    hyb = ref[ref["méthode"].str.startswith("Hybride")].set_index("fichier")
    base = ref[ref["méthode"].str.startswith("Référence")].set_index("fichier")
    lignes = []
    for f in ["DoS", "Fuzzy", "Gear", "RPM", "4 fichiers"]:
        b, total = boot.loc[f], f == "4 fichiers"
        cellule = (lambda v: f"**{v}**") if total else (lambda v: v)
        lignes.append({
            "Fichier de test": cellule("Total (4 fichiers)" if total else f),
            "Épisodes d'attaque détectés": cellule(f"{int(b['détectés'])} / {int(b['épisodes'])}"),
            "Fenêtres d'attaque détectées": cellule(fmt_pct(b["rappel fenêtres"], 1)),
            "Fausses alertes / min": cellule(fmt_num(hyb.loc[f, "FA/min"], 2)),
            "Référence simple (fenêtres)": cellule(fmt_pct(base.loc[f, "rappel"], 0)),
        })
    fz = inc[inc["attaque inconnue"] == "Fuzzy"].set_index("méthode")
    tot = boot.loc["4 fichiers"]
    return {
        "table": pd.DataFrame(lignes),
        "rappel": tot["rappel fenêtres"], "ref_rappel": base.loc["4 fichiers", "rappel"],
        "ref_x": int(base.loc["4 fichiers", "X"]),
        "ep": int(tot["épisodes"]), "ep_det": int(tot["détectés"]),
        "ic_bas": tot["IC95 Clopper-Pearson bas"],
        "fz_foret": int(fz.loc["Forêt sans cette attaque", "épisodes détectés"]),
        "fz_hybride": int(fz.loc["Hybride forêt OU LOF", "épisodes détectés"]),
        "fz_ep": int(fz.loc["Hybride forêt OU LOF", "épisodes"]),
    }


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
    st.caption(f"k = {st.session_state.k} · seuil LOF = {fmt_num(st.session_state.thr, 1)}")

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
        # nouvelle analyse : nouvel identifiant, pour repartir sans épisode sélectionné
        st.session_state.run_id = st.session_state.get("run_id", 0) + 1
        st.session_state.meta = {
            "fichier": name, "ligne_depart": int(skip), "messages": len(df),
            "k": k, "seuil_lof": thr, "modele": B["version"], "fenetre_s": B["win"],
            "date_analyse": datetime.datetime.now().isoformat(timespec="seconds"),
        }

# ====================== Accueil (aucun résultat) ======================
if "res" not in st.session_state:
    col_txt, col_3d = st.columns([1, 1.35], gap="large", vertical_alignment="center")
    with col_txt:
        st.badge("Prototype académique · analyse hors ligne", icon=":material/shield:", color="primary")
        st.title("Détection d'intrusions sur le bus CAN")
        st.markdown("AutoCAN IDS analyse un enregistrement du bus CAN d'un véhicule et repère les "
                    "attaques **connues** (DoS, Fuzzy, Gear, RPM) avec une forêt aléatoire, et les "
                    "attaques **inconnues** avec un détecteur d'anomalies (LOF) entraîné sur du "
                    "trafic sain.")
        st.caption(":primary[:material/fiber_manual_record:] Message normal sur le bus CAN  \n"
                   ":red[:material/fiber_manual_record:] Faux message injecté par la prise OBD-II  \n"
                   ":primary[:material/radio_button_unchecked:] AutoCAN IDS le repère et donne son type")
    with col_3d:
        voiture_3d(hauteur=400)
        st.caption("Illustration : l'outil analyse des enregistrements, hors ligne.",
                   text_alignment="center")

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
        st.metric("Rappel global (fenêtres)", "99,3 %", border=True,
                  help="Système complet (forêt OU LOF), les 4 fichiers ensemble, partie test : "
                       "de 98,5 % (Fuzzy) à 99,9 % (RPM).")
        st.metric("Fausses alertes / min", "0 à 0,36", border=True,
                  help="Système complet, partie test : 0 pour Gear et RPM, 0,16 pour Fuzzy, "
                       "0,36 pour DoS (2 erreurs du LOF). Objectif : 0,05.")
        st.metric("Précision du type", "100 %", border=True,
                  help="Forêt seule (notebook 03) : bon nom d'attaque pour les attaques connues.")
        st.metric("Attaque inconnue (LOF)", "100 %", border=True,
                  help="Épisodes détectés quand l'attaque est retirée de l'apprentissage de la forêt "
                       "(testé pour les 4 attaques).")

    # ---- Bilan détaillé (chiffres lus dans resultats/) ----
    bilan = charger_bilan(str(RES_DIR))
    if bilan is not None:
        st.subheader("Bilan détaillé de la partie test")
        st.caption("Système complet (forêt OU LOF), k = 6, seuil LOF = 13,42 · lignes 1 600 000 → "
                   "2 000 000 des 4 fichiers HCRL, utilisées une seule fois · chiffres lus dans le "
                   "dossier resultats/ (scripts du dossier scripts/).")
        col_tab, col_kpi = st.columns([1.7, 1], gap="medium")
        with col_tab:
            st.table(bilan["table"], hide_index=True, border="horizontal",
                     alt="Résultats par fichier de test : épisodes et fenêtres d'attaque détectés, "
                         "fausses alertes par minute, comparaison avec la référence simple")
            st.caption("Référence simple : « alerte si plus de "
                       f"{bilan['ref_x']} messages en 100 ms », réglée sur la validation.")
        with col_kpi:
            st.metric("Le modèle bat la référence simple",
                      f"{fmt_pct(bilan['rappel'])} contre {fmt_pct(bilan['ref_rappel'], 0)}", border=True,
                      help="Part des fenêtres d'attaque détectées sur les 4 fichiers de test : système "
                           f"complet contre un simple compteur de messages (seuil {bilan['ref_x']}).")
            st.metric("Incertitude sur les épisodes", f"≥{NBSP}{fmt_pct(bilan['ic_bas'])}", border=True,
                      help=f"{bilan['ep_det']} épisodes d'attaque détectés sur {bilan['ep']}. Avec 95 % "
                           "de confiance, le système détecte au moins cette part des épisodes "
                           "(intervalle de Clopper-Pearson).")
            st.metric("Attaque inconnue : Fuzzy", f"{bilan['fz_hybride']} / {bilan['fz_ep']} épisodes",
                      border=True,
                      help="Fuzzy retirée de l'apprentissage de la forêt : la forêt seule en détecte "
                           f"{bilan['fz_foret']} sur {bilan['fz_ep']}, le LOF les rattrape tous.")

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
run_id = st.session_state.get("run_id", 0)


def source_simple(s):
    """Qui a sonné pendant l'épisode : « Forêt, Forêt + LOF, LOF » devient « Forêt et LOF »."""
    foret, lof = "Forêt" in s, "LOF" in s
    return "Forêt et LOF" if foret and lof else ("Forêt" if foret else "LOF")


eps = alert_episodes(wf, B["win"])
eps["source"] = eps["source"].map(source_simple)
n_fausses = 0
if has_labels and len(eps):
    # vraie attaque si au moins une fenêtre en alerte de l'épisode est étiquetée attaque
    eps.insert(4, "vérification", np.where(verifier_episodes(wf), "Vraie attaque", "Fausse alerte"))
    n_fausses = int((eps["vérification"] == "Fausse alerte").sum())

duree = df.timestamp.max() - df.timestamp.min()
ids = df.can_id.unique()
n_unknown_ids = int((~np.isin(ids, B["period"].index.to_numpy())).sum())
frac_alert = float(wf.alert.mean()) if len(wf) else 0.0
m = evaluate(wf) if has_labels else None

with st.container(horizontal=True, vertical_alignment="center"):
    st.title(meta["fichier"], width="content")
    st.badge(f"{fmt_int(meta['messages'])} messages", color="gray")
    st.badge(f"k = {meta['k']} · LOF = {fmt_num(meta['seuil_lof'], 1)}", color="gray")
    if has_labels:
        st.badge("Étiquettes R/T", icon=":material/label:", color="blue")

# ---- Verdict ----
if eps.empty:
    st.success(f"{fmt_int(len(wf))} fenêtres de 100 ms analysées, aucune n'a déclenché d'alerte.",
               title="Aucune intrusion détectée", icon=":material/verified_user:")
else:
    dominant = eps.groupby("type")["fenêtres"].sum().idxmax()
    corps = (f"Type dominant : {dominant} · première alerte à {fmt_num(eps['début (s)'].iloc[0], 1)} s · "
             f"{fmt_pct(frac_alert)} des fenêtres en alerte")
    if has_labels:
        n_vraies = len(eps) - n_fausses
        pl = lambda n: "s" if n > 1 else ""  # noqa: E731
        corps += (f"  \nD'après les étiquettes R/T : {n_vraies} vraie{pl(n_vraies)} attaque{pl(n_vraies)}, "
                  f"{n_fausses} fausse{pl(n_fausses)} alerte{pl(n_fausses)}.")
    st.error(corps, title=f"Trafic suspect : {len(eps)} épisode{'s' if len(eps) > 1 else ''} d'alerte",
             icon=":material/gpp_bad:")

# ---- Indicateurs ----
with st.grid(4, gap="small"):
    st.metric("Messages", fmt_int(len(df)), border=True, height="stretch")
    st.metric("Durée", f"{fmt_int(round(duree))} s", border=True, height="stretch")
    st.metric("IDs CAN inconnus", fmt_int(n_unknown_ids), border=True, height="stretch",
              help=f"{fmt_int(n_unknown_ids)} des {fmt_int(len(ids))} identifiants du fichier sont absents "
                   "du trafic sain vu à l'entraînement.")
    if m is not None:
        st.metric("Rappel (fenêtres)", fmt_pct(m["rappel (fenêtres)"]), border=True, height="stretch",
                  help="Part des fenêtres d'attaque étiquetées qui ont déclenché une alerte.")
    else:
        st.metric("Fenêtres en alerte", fmt_pct(frac_alert), border=True, height="stretch")

tab_overview, tab_windows, tab_eval, tab_exports = st.tabs(
    [":material/timeline: Vue d'ensemble", ":material/table_rows: Fenêtres",
     ":material/fact_check: Évaluation", ":material/download: Exports"])

# ---- Vue d'ensemble : chronologie + épisodes ----
with tab_overview:
    cle_eps = f"eps_table_{run_id}"  # une clé par analyse : la sélection repart de zéro
    sel = st.session_state.get(cle_eps)
    sel_rows = sel.selection.rows if sel is not None else []
    domain = None
    if sel_rows and sel_rows[0] < len(eps):
        e = eps.iloc[sel_rows[0]]
        pad = max(2.0, 0.5 * e["durée (s)"])
        domain = [max(0.0, e["début (s)"] - pad), e["fin (s)"] + pad]

    plot = wf.reset_index()[["t_start", "n_msgs", "alert", "type", "source", "susp_rf", "score_lof"]]
    plot["source"] = plot["source"].replace("Forêt + LOF", "Forêt et LOF")
    bands = eps.rename(columns={"début (s)": "debut", "fin (s)": "fin", "vérification": "verif"})
    color = alt.Color("type:N", title="Type d'alerte",
                      scale=alt.Scale(domain=list(TYPE_COLORS), range=list(TYPE_COLORS.values())),
                      legend=alt.Legend(orient="top"))
    if domain is None:
        domain = [0.0, float(plot.t_start.max() + B["win"])]
    x_scale = alt.Scale(domain=domain, nice=False)
    x = alt.X("t_start:Q", title="temps (s)", scale=x_scale)
    zoom = alt.selection_interval(bind="scales", encodings=["x"])

    # Un seul graphique (largeur ajustée à la page, zoom commun) : le trafic occupe le haut et le
    # score LOF (échelle logarithmique) le bas, tous deux ramenés sur une même échelle de 0 à 1.
    T0, L1 = 0.40, 0.30  # bas de la zone « trafic », haut de la zone « score LOF »
    pas = 100
    n_max = max(pas, int(np.ceil(plot.n_msgs.max() / pas)) * pas)
    while n_max / pas > 5:
        pas *= 2
    n_max = int(np.ceil(n_max / pas)) * pas
    lof_max = float(np.log1p(max(plot.score_lof.max(), 2 * meta["seuil_lof"], 1.0)))
    plot["y_trafic"] = T0 + (1 - T0) * plot.n_msgs / n_max
    plot["y_lof"] = L1 * np.log1p(plot.score_lof.clip(lower=0)) / lof_max
    y_seuil = L1 * float(np.log1p(meta["seuil_lof"])) / lof_max
    y_scale = alt.Scale(domain=[0, 1], nice=False)
    y_axe = alt.Axis(values=[T0 + (1 - T0) * v / n_max for v in range(0, n_max + 1, pas)],
                     labelExpr=f"format((datum.value - {T0}) / {1 - T0} * {n_max}, ',d')",
                     title="messages / fenêtre")
    band_tip = [alt.Tooltip("type:N", title="type"),
                alt.Tooltip("debut:Q", title="début (s)", format=".1f"),
                alt.Tooltip("fin:Q", title="fin (s)", format=".1f"),
                alt.Tooltip("source:N", title="détecté par")]
    if "verif" in bands:
        band_tip.append(alt.Tooltip("verif:N", title="vérification"))
    band_layer = alt.Chart(bands).mark_rect(opacity=0.18, clip=True).encode(
        x=alt.X("debut:Q", scale=x_scale), x2="fin:Q", color=color, tooltip=band_tip)
    traffic = alt.Chart(plot).mark_line(color="#94A3B8", strokeWidth=1.2, clip=True).encode(
        x=x, y=alt.Y("y_trafic:Q", scale=y_scale, axis=y_axe)).add_params(zoom)
    pts = alt.Chart(plot).transform_filter("datum.alert").mark_circle(size=12, opacity=0.7, clip=True).encode(
        x=x, y=alt.Y("y_trafic:Q", scale=y_scale, axis=y_axe), color=color,
        tooltip=[alt.Tooltip("t_start:Q", title="temps (s)", format=".1f"),
                 alt.Tooltip("n_msgs:Q", title="messages"), alt.Tooltip("type:N", title="type"),
                 alt.Tooltip("source:N", title="détecté par"),
                 alt.Tooltip("susp_rf:Q", title="suspects forêt"),
                 alt.Tooltip("score_lof:Q", title="score LOF", format=".2f")])
    couches = [band_layer, traffic, pts]
    fausses = bands[bands.verif == "Fausse alerte"] if "verif" in bands else bands.iloc[0:0]
    if len(fausses):
        # triangle en haut du graphique : visible même quand l'épisode ne dure qu'une fenêtre
        couches.append(alt.Chart(fausses.assign(milieu=(fausses.debut + fausses.fin) / 2)).mark_point(
            shape="triangle-down", size=110, filled=True, color="#64748B", opacity=1, clip=True).encode(
            x=alt.X("milieu:Q", scale=x_scale), y=alt.value(8),
            tooltip=[alt.Tooltip("debut:Q", title="fausse alerte à (s)", format=".1f"),
                     alt.Tooltip("source:N", title="détecté par")]))
    couches += [
        alt.Chart(plot).mark_area(line={"color": "#7C3AED"}, color="#7C3AED", opacity=0.15, clip=True).encode(
            x=x, y=alt.Y("y_lof:Q", scale=y_scale, axis=y_axe, stack=None),
            tooltip=[alt.Tooltip("t_start:Q", title="temps (s)", format=".1f"),
                     alt.Tooltip("score_lof:Q", title="score LOF", format=".2f")]),
        alt.Chart(pd.DataFrame({"y": [y_seuil]})).mark_rule(color="#7C3AED", strokeDash=[4, 4]).encode(
            y=alt.Y("y:Q", scale=y_scale, axis=y_axe)),
        alt.Chart(pd.DataFrame({"y": [L1 + 0.02],
                                "t": [f"score LOF (échelle log) · seuil {fmt_num(meta['seuil_lof'], 1)} en pointillé"]}))
        .mark_text(align="left", baseline="bottom", fontSize=11, color="#64748B").encode(
            x=alt.value(6), y=alt.Y("y:Q", scale=y_scale, axis=y_axe), text="t:N"),
    ]
    chrono = (alt.layer(*couches).properties(height=380, width="container")
              .configure(locale=LOCALE_FR))

    with st.container(border=True):
        with st.container(horizontal=True, vertical_alignment="center"):
            st.markdown("**Chronologie du trafic et des alertes**")
            st.space("stretch")
            aide = "Glissez pour déplacer, molette pour zoomer · sélectionnez un épisode pour le cadrer"
            if len(fausses):
                aide += " · ▼ fausse alerte"
            st.caption(aide)
        st.altair_chart(chrono, width="stretch",
                        alt="Messages par fenêtre de 100 ms (en haut) et score LOF (en bas), "
                            "avec les épisodes d'alerte colorés par type")

    with st.container(border=True):
        st.markdown("**Épisodes d'alerte**")
        if eps.empty:
            st.caption("Aucun épisode sur cet enregistrement.")
        else:
            def type_style(v):
                c = TYPE_COLORS.get(v)
                return f"background-color: {c}22; color: {c}; font-weight: 600" if c else ""

            aff = eps.copy()
            num = ["début (s)", "fin (s)", "durée (s)", "score LOF max"]
            aff[num] = aff[num].round(1)
            style = aff.style.map(type_style, subset=["type"])
            if "vérification" in aff:
                style = style.map(lambda v: "color: #DC2626; font-weight: 600" if v == "Fausse alerte" else "",
                                  subset=["vérification"])
            st.dataframe(
                style, hide_index=True, key=cle_eps, on_select="rerun", selection_mode="single-row",
                column_config={
                    "début (s)": st.column_config.NumberColumn("Début (s)", format="localized"),
                    "fin (s)": st.column_config.NumberColumn("Fin (s)", format="localized"),
                    "durée (s)": st.column_config.NumberColumn("Durée (s)", format="localized"),
                    "type": st.column_config.TextColumn("Type"),
                    "vérification": st.column_config.TextColumn(
                        "Vérification", help="D'après les étiquettes R/T : vraie attaque si au moins une "
                                             "fenêtre de l'épisode est étiquetée attaque, sinon fausse alerte."),
                    "source": st.column_config.TextColumn("Détecté par"),
                    "fenêtres": st.column_config.NumberColumn("Fenêtres"),
                    "score LOF max": st.column_config.ProgressColumn(
                        "Score LOF max", format="localized", min_value=0.0,
                        max_value=float(max(aff["score LOF max"].max(), meta["seuil_lof"]))),
                },
                alt="Épisodes d'alerte détectés")

# ---- Fenêtres ----
with tab_windows:
    choix = ["Fenêtres en alerte", "Erreurs seulement", "Toutes"] if has_labels else ["Fenêtres en alerte", "Toutes"]
    show = st.segmented_control(
        "Afficher", choix, default="Fenêtres en alerte", required=True,
        help="Erreurs : fausses alertes et fenêtres d'attaque manquées, d'après les étiquettes R/T." if has_labels else None)
    view = wf.reset_index()
    view["source"] = view["source"].replace("Forêt + LOF", "Forêt et LOF")
    view[["t_start", "score_lof"]] = view[["t_start", "score_lof"]].round({"t_start": 1, "score_lof": 2})
    cols = ["t_start", "n_msgs", "n_ids", "n_unknown", "frac_early", "n_dlc_bad", "susp_rf", "score_lof",
            "type", "source"]
    if has_labels:
        att_v = view.att.to_numpy() == 1
        view["vérité"] = np.where(att_v, "Attaque", "Normal")
        view["erreur"] = np.select([view.alert & ~att_v, ~view.alert & att_v],
                                   ["Fausse alerte", "Attaque manquée"], "")
        cols += ["vérité", "erreur"]
    if show == "Fenêtres en alerte":
        view = view[view.alert]
    elif show == "Erreurs seulement":
        view = view[view.erreur != ""]
    legende = f"{fmt_int(len(view))} fenêtres de {B['win'] * 1000:.0f} ms"
    if show == "Erreurs seulement":
        n_fa, n_miss = int((view.erreur == "Fausse alerte").sum()), int((view.erreur == "Attaque manquée").sum())
        s_fa, s_miss = ("s" if n_fa > 1 else ""), ("s" if n_miss > 1 else "")
        legende += (f" : {fmt_int(n_fa)} fausse{s_fa} alerte{s_fa}, "
                    f"{fmt_int(n_miss)} fenêtre{s_miss} d'attaque manquée{s_miss}")
    st.caption(legende)
    st.dataframe(
        # couleur seulement sur la petite vue des erreurs : sur des milliers de lignes, elle ralentit la page
        view[cols].style.map(lambda v: "color: #DC2626; font-weight: 600" if v else "", subset=["erreur"])
        if show == "Erreurs seulement" else view[cols],
        hide_index=True,
        column_config={
            "t_start": st.column_config.NumberColumn("Début (s)", format="localized"),
            "n_msgs": "Messages", "n_ids": "IDs", "n_unknown": "IDs inconnus",
            "frac_early": st.column_config.NumberColumn("Messages en avance", format="percent"),
            "n_dlc_bad": "DLC anormaux", "susp_rf": "Suspects forêt",
            "score_lof": st.column_config.NumberColumn("Score LOF", format="localized"),
            "type": "Type", "source": "Détecté par",
            "vérité": st.column_config.TextColumn("Étiquette", help="Vérité du fichier (R/T) : la fenêtre "
                                                                     "contient-elle au moins un message d'attaque ?"),
            "erreur": st.column_config.TextColumn("Erreur", help="Fausse alerte : alerte sur une fenêtre normale. "
                                                                  "Attaque manquée : fenêtre d'attaque sans alerte."),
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
            st.metric("Rappel (fenêtres)", fmt_pct(m["rappel (fenêtres)"]), border=True)
            st.metric("Fausses alertes", fmt_int(m["fausses alertes"]), border=True)
            st.metric("Fausses alertes / min", fmt_num(m["fausses alertes / min"], 2), border=True)
        ep_att = episodes_attaque(wf.att.to_numpy())
        ep_vus = sum(bool(al[s:e + 1].any()) for s, e in ep_att)
        with st.container(horizontal=True):
            with st.container(border=True):
                st.markdown("**Matrice de confusion (fenêtres)**")
                st.table(pd.DataFrame(
                    {"Alerte": [fmt_int((al & att).sum()), fmt_int((al & ~att).sum())],
                     "Pas d'alerte": [fmt_int((~al & att).sum()), fmt_int((~al & ~att).sum())]},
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
                f"Le losange est le réglage utilisé : k = {meta['k']}, seuil LOF = {fmt_num(meta['seuil_lof'], 2)}. "
                f"Sur ce fichier, une courbe au hasard serait à {fmt_pct(att.mean(), 0)} de précision.")
            with st.grid(3, gap="small"):
                st.metric("AUC-PR", fmt_num(auc_pr, 4), border=True,
                          help="Aire sous la courbe précision-rappel (précision moyenne).")
                st.metric("Précision au réglage", fmt_pct(p0, 2), border=True)
                st.metric("Rappel au réglage", fmt_pct(r0, 2), border=True)
            point = pd.DataFrame({"rappel": [r0], "précision": [p0],
                                  "réglage": [f"k = {meta['k']}, LOF = {fmt_num(meta['seuil_lof'], 2)}"]})
            base = alt.Chart(courbe).mark_line(interpolate="step-after").encode(
                x=alt.X("rappel:Q", title="Rappel", scale=alt.Scale(zero=False)),
                y=alt.Y("précision:Q", title="Précision", scale=alt.Scale(zero=False)),
                tooltip=[alt.Tooltip("rappel:Q", format=".4f"), alt.Tooltip("précision:Q", format=".4f"),
                         alt.Tooltip("t:Q", title="facteur t", format=".2f")])
            marque = alt.Chart(point).mark_point(shape="diamond", size=200, filled=True, color="#DC2626").encode(
                x="rappel:Q", y="précision:Q", tooltip=["réglage", alt.Tooltip("précision:Q", format=".4f"),
                                                        alt.Tooltip("rappel:Q", format=".4f")])
            st.altair_chart((base + marque).configure(locale=LOCALE_FR),
                            alt=f"Courbe précision-rappel du fichier, AUC-PR {fmt_num(auc_pr, 3)}")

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
                    f"AUC-PR du modèle hybride : {fmt_num(auc_v['AUC-PR'].iloc[0], 4)}. Réglage retenu "
                    f"(k = 6, seuil 13,42) : précision {fmt_pct(ret['précision'], 2)}, "
                    f"rappel {fmt_pct(ret['rappel'], 2)}, {fmt_num(ret['FA/min'], 3)} fausse alerte par minute. "
                    "La référence « nombre de messages par fenêtre » montre qu'un simple compteur ne suffit pas.")
                pts = []
                for d in [cv, cr]:
                    if len(d):
                        idx = np.unique(np.linspace(0, len(d) - 1, 300).astype(int))
                        pts.append(d.iloc[idx][["méthode", "rappel", "précision"]])
                courbes = pd.concat(pts)
                noms = list(dict.fromkeys(courbes["méthode"]))  # modèle d'abord, puis la référence
                lignes = alt.Chart(courbes).mark_line(interpolate="step-after", strokeWidth=2).encode(
                    x=alt.X("rappel:Q", title="Rappel"), y=alt.Y("précision:Q", title="Précision"),
                    color=alt.Color("méthode:N", title=None,
                                    scale=alt.Scale(domain=noms, range=["#0D9488", "#EA580C"][:len(noms)]),
                                    legend=alt.Legend(orient="bottom", labelLimit=0)))
                marque = alt.Chart(pd.DataFrame([ret])).mark_point(
                    shape="diamond", size=200, filled=True, color="#DC2626").encode(
                    x="rappel:Q", y="précision:Q",
                    tooltip=["k", "seuil_lof", alt.Tooltip("précision:Q", format=".4f"),
                             alt.Tooltip("rappel:Q", format=".4f"), alt.Tooltip("FA/min:Q", format=".3f")])
                st.altair_chart((lignes + marque).configure(locale=LOCALE_FR),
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
