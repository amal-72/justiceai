import json
import statistics
from collections import Counter
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

import theme_ui

RACINE = Path(__file__).resolve().parents[2]
st.set_page_config(page_title="Tableau de bord", page_icon="📊", layout="wide")
theme_ui.appliquer()
theme_ui.hero("Tableau de bord", "Mesures de la recherche, des réponses et du classificateur de thèmes.",
              ("19 questions annotées", "58 questions de test", "1 évaluateur"))

TEAL, OR, ROUGE, GRIS, ENCRE, MUET = "#0F5C57", "#B8893B", "#B5483A", "#A9C0BA", "#16241F", "#5B6B66"


def lire(chemin):
    f = RACINE / chemin
    if not f.exists():
        return []
    return [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]


def graphique(noms, valeurs, titre, maxi=1.1, fmt=".3f"):
    d = pd.DataFrame({"nom": noms, "valeur": valeurs})
    top = d["valeur"].max()
    d["rang"] = ["meilleur" if v == top else "autre" for v in d["valeur"]]
    base = alt.Chart(d).encode(
        y=alt.Y("nom:N", sort="-x", title=None, axis=alt.Axis(labelLimit=280, labelColor=ENCRE, labelFontSize=13)),
        x=alt.X("valeur:Q", scale=alt.Scale(domain=[0, maxi]), title=None,
                axis=alt.Axis(gridColor="#E6ECE9", labelColor=MUET)))
    barres = base.mark_bar(cornerRadiusEnd=6, size=26).encode(
        color=alt.Color("rang:N", scale=alt.Scale(domain=["meilleur", "autre"], range=[TEAL, GRIS]), legend=None))
    texte = base.mark_text(align="left", dx=7, color=ENCRE, fontWeight="bold", fontSize=13).encode(
        text=alt.Text("valeur:Q", format=fmt))
    ch = (barres + texte).properties(height=46 * len(d) + 24, background="#FFFFFF")
    ch = ch.configure_view(strokeWidth=0).configure_axis(domain=False, ticks=False)
    with st.container(border=True):
        st.markdown(f"**{titre}**")
        st.altair_chart(ch, use_container_width=True, theme=None)


notes = lire("data/eval/notes_terminal.jsonl")
cnt = Counter(n["note"] for n in notes)
LOTS = {"5 articles": "data/eval/reponses_brutes.jsonl", "8 articles": "data/eval/reponses_k8.jsonl",
        "5 articles + reranker": "data/eval/reponses_rr_k5.jsonl"}
lots = {}
for nom, chemin in LOTS.items():
    rows = lire(chemin)
    if rows:
        hs = [r for r in rows if not r["attendus"]]
        lots[nom] = (statistics.median(r["secondes"] for r in rows), sum(bool(r["refus"]) for r in hs), len(hs))

t_rr = f"{lots['5 articles + reranker'][0]:.0f} s" if "5 articles + reranker" in lots else "n/d"
k1, k2, k3, k4 = st.columns(4)
k1.markdown(theme_ui.kpi("0,829", "MRR de la recherche (avec reranker)"), unsafe_allow_html=True)
k2.markdown(theme_ui.kpi("0,897", "Accuracy du classificateur (e5)"), unsafe_allow_html=True)
k3.markdown(theme_ui.kpi(f"{cnt.get('correcte', 0)} / {len(notes)}", "réponses jugées correctes"), unsafe_allow_html=True)
k4.markdown(theme_ui.kpi(t_rr, "temps médian par réponse"), unsafe_allow_html=True)
st.write("")

t1, t2, t3, t4 = st.tabs(["Recherche", "Réponses", "Classificateur", "Performance"])

with t1:
    st.caption("19 questions annotées à la main. Les réglages ont été choisis sur ces mêmes questions : "
               "les scores sont un peu optimistes.")
    noms = ["Hybride + reranker", "Hybride 2:1", "Vectoriel", "BM25 amélioré"]
    c1, c2 = st.columns(2)
    with c1:
        graphique(noms, [0.829, 0.657, 0.674, 0.567], "MRR : place du premier bon article (1 = tout en haut)")
    with c2:
        graphique(noms, [0.655, 0.633, 0.629, 0.424], "Recall@5 : part des bons articles dans les 5 premiers")
    st.caption("Le reranker améliore surtout le classement (MRR), pas le nombre d'articles retrouvés.")

with t2:
    if notes:
        a, b = st.columns([1, 1])
        d = pd.DataFrame({"note": ["correcte", "incomplète", "fausse"],
                          "n": [cnt.get("correcte", 0), cnt.get("incomplete", 0), cnt.get("fausse", 0)]})
        anneau = alt.Chart(d).mark_arc(innerRadius=62, outerRadius=108).encode(
            theta="n:Q", order=alt.Order("note:N"),
            color=alt.Color("note:N", scale=alt.Scale(domain=["correcte", "incomplète", "fausse"],
                                                      range=[TEAL, OR, ROUGE]),
                            legend=alt.Legend(orient="bottom", title=None, labelColor=ENCRE)),
            tooltip=["note", "n"]).properties(height=280, background="#FFFFFF").configure_view(strokeWidth=0)
        with a:
            with st.container(border=True):
                st.markdown(f"**Qualité des {len(notes)} réponses (lot à 5 articles)**")
                st.altair_chart(anneau, use_container_width=True, theme=None)
        with b:
            for lib, cle, col in (("Correctes", "correcte", TEAL), ("Incomplètes", "incomplete", OR),
                                  ("Fausses", "fausse", ROUGE)):
                st.markdown(f'<div class="kpi" style="border-left:5px solid {col}; margin-bottom:.6rem">'
                            f'<div class="v">{cnt.get(cle, 0)}</div><div class="l">{lib}</div></div>',
                            unsafe_allow_html=True)
            st.caption("Fausse : contraire aux articles, inventée ou qui change la conclusion juridique. "
                       "Incomplète : exacte mais sans la règle principale. Correcte : exacte et complète "
                       "sur l'essentiel. Un seul évaluateur : chiffre indicatif.")
    else:
        st.info("Aucune note trouvée dans data/eval/notes_terminal.jsonl.")

with t3:
    st.caption("Test : 58 questions écrites à la main, 8 thèmes. Les trois modèles sont entraînés sur les mêmes "
               "664 questions nettoyées. Un écart de 1 à 3 questions n'est pas significatif. Suivi dans MLflow.")
    noms = ["e5 + régression logistique", "CamemBERT (10 époques)", "TF-IDF + SVM", "Référence (classe majoritaire)"]
    c1, c2 = st.columns(2)
    with c1:
        graphique(noms, [0.897, 0.879, 0.793, 0.155], "Accuracy")
    with c2:
        graphique(noms[:3], [0.908, 0.891, 0.817], "F1 macro")
    st.caption("Retenu : e5 + régression logistique, aussi bon que CamemBERT mais bien plus léger.")

with t4:
    if lots:
        c1, c2 = st.columns([3, 2])
        with c1:
            noms = list(lots)
            vals = [lots[n][0] for n in noms]
            graphique(noms, vals, "Temps médian par question (secondes)", maxi=max(vals) * 1.25, fmt=".0f")
        with c2:
            with st.container(border=True):
                st.markdown("**Refus des questions hors sujet**")
                for n in lots:
                    ok, tot = lots[n][1], lots[n][2]
                    st.markdown(f"{n} : **{ok}/{tot}**")
        st.caption("Médiane et non moyenne : certaines durées incluent une mise en veille de l'ordinateur. "
                   "Aucun texte de question n'est stocké ici, uniquement des compteurs.")
    else:
        st.info("Fichiers de lots introuvables dans data/eval.")
