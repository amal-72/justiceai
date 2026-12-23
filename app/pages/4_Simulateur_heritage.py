import json
import sys
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

import theme_ui

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
from outils.heritage import Refus, calculer, formater  # noqa: E402

st.set_page_config(page_title="Simulateur d'héritage", page_icon="🧮", layout="wide")
theme_ui.appliquer()
theme_ui.hero("Simulateur d'héritage",
              "Calculez les parts des héritiers à partir des articles 336 à 359 du Code, avec le texte de chaque article.",
              ("Calcul exact en fractions", "Sans modèle de langage", "Refuse les cas non couverts"))

textes = {}
for l in (RACINE / "data/processed/code_famille_articles.jsonl").read_text(encoding="utf-8").splitlines():
    if l.strip():
        a = json.loads(l)
        textes[a["numero"]] = a["texte"]

PALETTE = ["#0F5C57", "#B8893B", "#5B7FA6", "#B5483A", "#7A9A6B", "#8B6BA6", "#4A6B6B", "#A06A7A"]
gauche, droite = st.columns([2, 3], gap="large")

with gauche:
    with st.container(border=True):
        st.markdown("**Héritiers du défunt**")
        conjoint = st.radio("Conjoint survivant", ["Aucun", "Époux", "Épouse(s)"], horizontal=True)
        nb_epouses = 0
        if conjoint == "Épouse(s)":
            nb_epouses = st.number_input("Nombre d'épouses", 1, 4, 1)
        pere = st.checkbox("Père vivant")
        mere = st.checkbox("Mère vivante")
        c1, c2 = st.columns(2)
        fils = c1.number_input("Fils", 0, 10, 0)
        filles = c2.number_input("Filles", 0, 10, 0)
        freres = c1.number_input("Frères germains", 0, 10, 0)
        soeurs = c2.number_input("Sœurs germaines", 0, 10, 0)
    st.caption("Hypothèses : aucun grand-parent, petit-enfant, ni frère ou sœur consanguin ou utérin ; "
               "succession sans legs ni dettes à déduire.")

with droite:
    try:
        lignes = calculer(epoux=conjoint == "Époux", epouses=int(nb_epouses), pere=pere, mere=mere,
                          fils=int(fils), filles=int(filles), freres=int(freres), soeurs=int(soeurs))
    except Refus as e:
        lignes = None
        st.warning(f"Cas non traité : {e}")
    if lignes:
        df = pd.DataFrame([{"Héritier": l["heritier"], "Nombre": l["nombre"], "Part du groupe": formater(l["part"]),
                            "Par personne": formater(l["par_personne"]),
                            "Pourcentage": f"{float(l['par_personne']) * 100:.1f} %",
                            "Articles": ", ".join(map(str, l["articles"]))} for l in lignes])
        with st.container(border=True):
            st.markdown("**Parts calculées**")
            st.dataframe(df, hide_index=True, use_container_width=True)
        for l in lignes:
            if l["note"]:
                st.info(f"{l['heritier']} : {l['note']}")
        d = pd.DataFrame({"Héritier": [l["heritier"] for l in lignes if l["part"] > 0],
                          "part": [float(l["part"]) for l in lignes if l["part"] > 0]})
        anneau = alt.Chart(d).mark_arc(innerRadius=60, outerRadius=105).encode(
            theta="part:Q", color=alt.Color("Héritier:N", scale=alt.Scale(range=PALETTE),
                                            legend=alt.Legend(orient="right", title=None)),
            tooltip=["Héritier", alt.Tooltip("part:Q", format=".3f")]).properties(height=260, background="#FFFFFF")
        with st.container(border=True):
            st.markdown("**Répartition de la succession (parts par groupe)**")
            st.altair_chart(anneau.configure_view(strokeWidth=0), use_container_width=True, theme=None)
        st.markdown("**Articles appliqués**")
        for n in sorted({a for l in lignes for a in l["articles"]}):
            with st.expander(f"Article {n}"):
                st.write(textes.get(n, "Texte introuvable."))

st.caption("Outil d'aide : il applique les articles 336 à 359 pour les cas courants et refuse les autres. "
           "Il ne remplace pas l'analyse d'un professionnel.")
