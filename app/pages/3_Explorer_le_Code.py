import json
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

import theme_ui

RACINE = Path(__file__).resolve().parents[2]
st.set_page_config(page_title="Explorer le Code", page_icon="🗺️", layout="wide")
theme_ui.appliquer()
theme_ui.hero("Explorer le Code", "Parcourez les 400 articles du Code de la famille, sur la carte ou par recherche.",
              ("400 articles", "Carte du sens", "Recherche par mot ou numéro"))

fichier = RACINE / "data/processed/carte_code.csv"
if not fichier.exists():
    st.error("Carte introuvable : lancez d'abord  python ingestion\\calcul_carte.py")
    st.stop()

df = pd.read_csv(fichier, encoding="utf-8")
NOMS = {
    "De la succession": "Succession",
    "De la dissolution du pacte de mariage et de se": "Dissolution du mariage",
    "De la capacite et de la representation legale": "Capacité et représentation légale",
    "Du mariage": "Mariage",
    "De la naissance et de ses effets": "Filiation (naissance et effets)",
    "Du testament": "Testament",
    "Dispositions transitoires et finales": "Dispositions finales",
}
df["livre"] = df["livre"].map(lambda s: NOMS.get(s, s))
textes = {}
for l in (RACINE / "data/processed/code_famille_articles.jsonl").read_text(encoding="utf-8").splitlines():
    if l.strip():
        a = json.loads(l)
        textes[a["numero"]] = a["texte"]
df["texte"] = df["numero"].map(textes)

h = st.session_state.get("historique", [])
ch = st.session_state.get("choix")
res = h[ch] if h and ch is not None and ch < len(h) else (h[0] if h else None)
fournis = set(res["fournis"]) if res else set()
cites = set(res["cites"]) if res else set()

PALETTE = ["#0F5C57", "#5B7FA6", "#B5483A", "#7A9A6B", "#8B6BA6", "#4A6B6B", "#A06A7A", "#3E7CB1", "#6B7A8F"]
ENCRE = "#16241F"

t1, t2 = st.tabs(["Carte du Code", "Parcourir les articles"])

with t1:
    st.caption("Chaque point est un article. Deux points proches ont un sens proche. Survolez un point pour "
               "lire l'article, molette pour zoomer.")
    ordre = list(df["livre"].value_counts().index)
    couleur = alt.Color("livre:N", scale=alt.Scale(domain=ordre, range=(PALETTE * 3)[:len(ordre)]),
                        legend=alt.Legend(orient="bottom", title=None, labelColor=ENCRE, labelLimit=260))
    infobulle = ["numero", "livre", "titre", "extrait"]
    base = alt.Chart(df).mark_circle(size=70, opacity=0.62).encode(
        x=alt.X("x:Q", axis=None), y=alt.Y("y:Q", axis=None), color=couleur, tooltip=infobulle)
    couches = base
    if fournis:
        mis = df[df["numero"].isin(fournis)].copy()
        mis["statut"] = mis["numero"].map(lambda n: "cité" if n in cites else "fourni")
        halo = alt.Chart(mis).mark_circle(size=380, color="#B8893B", opacity=0.95, stroke=ENCRE,
                                          strokeWidth=1.5).encode(
            x="x:Q", y="y:Q", tooltip=["numero", "statut", "titre", "extrait"])
        num = alt.Chart(mis).mark_text(fontSize=10, fontWeight="bold", color=ENCRE).encode(
            x="x:Q", y="y:Q", text="numero:N")
        couches = base + halo + num
    ch_ = couches.properties(height=600, background="#FFFFFF").configure_view(strokeWidth=0).interactive()
    with st.container(border=True):
        st.altair_chart(ch_, use_container_width=True, theme=None)
    if res:
        st.success(f"Articles de votre dernière recherche, en doré : {', '.join(map(str, sorted(fournis)))}. "
                   f"Cités dans la réponse : {', '.join(map(str, sorted(cites))) or 'aucun'}.")
    else:
        st.info("Posez une question dans l'Assistant : les articles retrouvés s'allumeront en doré sur cette carte.")
    st.caption("Limite : c'est une projection en 2 dimensions de vecteurs qui en ont 768. Des articles proches sur "
               "la carte sont probablement proches par le sens, mais des articles éloignés peuvent l'être moins "
               "qu'il n'y paraît. C'est une aide visuelle, pas une mesure.")

with t2:
    c1, c2 = st.columns([2, 1])
    mot = c1.text_input("Numéro ou mot", placeholder="Ex. : 175, garde, dot, idda")
    livres = c2.multiselect("Livre", sorted(df["livre"].unique()))
    vue = df.copy()
    if livres:
        vue = vue[vue["livre"].isin(livres)]
    if mot.strip():
        m = mot.strip().lower()
        if m.isdigit():
            vue = vue[vue["numero"] == int(m)]
        else:
            vue = vue[vue["texte"].str.lower().str.contains(m, regex=False) | vue["titre"].str.lower().str.contains(m, regex=False)]
    st.caption(f"{len(vue)} article(s) trouvé(s)" + (" : les 30 premiers sont affichés." if len(vue) > 30 else "."))
    for _, r in vue.sort_values("numero").head(30).iterrows():
        with st.expander(f"Art. {r['numero']}  ·  {r['titre']}"):
            st.write(r["texte"])
            st.caption(f"Livre : {r['livre']}")
    st.caption("Code de la famille (loi 70-03), version consolidée du 4 février 2016.")
