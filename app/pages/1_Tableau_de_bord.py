import json
import statistics
from collections import Counter
from pathlib import Path

import pandas as pd
import streamlit as st

RACINE = Path(__file__).resolve().parents[2]
st.set_page_config(page_title="Tableau de bord", page_icon="📊", layout="wide")
st.title("📊 Tableau de bord")
st.caption("Mesures du système. Aucun texte de question n'est affiché ni conservé : uniquement des compteurs.")


def lire(chemin):
    f = RACINE / chemin
    if not f.exists():
        return []
    return [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]


st.header("1. Recherche des articles")
st.caption("19 questions annotées à la main. Les réglages ont été choisis sur ces mêmes questions : scores un peu optimistes.")
rech = pd.DataFrame([
    ("Vectoriel", 0.629, 0.895, 0.674),
    ("BM25 amélioré", 0.424, 0.684, 0.567),
    ("Hybride 2:1", 0.633, 1.000, 0.657),
    ("Hybride + reranker", 0.655, 0.947, 0.829),
], columns=["Méthode", "Recall@5", "Hit@5", "MRR"]).set_index("Méthode")
c1, c2 = st.columns(2)
c1.dataframe(rech, use_container_width=True)
c2.bar_chart(rech[["Recall@5", "MRR"]], stack=False)
st.caption("Recall@5 : part des bons articles dans les 5 premiers. MRR : place du premier bon article (1 = tout en haut).")


st.header("2. Qualité des réponses (notes manuelles)")
notes = lire("data/eval/notes_terminal.jsonl")
if notes:
    cnt = Counter(n["note"] for n in notes)
    df = pd.DataFrame({"réponses": [cnt.get("correcte", 0), cnt.get("incomplete", 0), cnt.get("fausse", 0)]},
                      index=["correcte", "incomplète", "fausse"])
    c1, c2 = st.columns(2)
    c1.dataframe(df, use_container_width=True)
    c2.bar_chart(df.reset_index().rename(columns={"index": "note"}).assign(note=lambda d: pd.Categorical(d["note"], ["correcte", "incomplète", "fausse"], ordered=True)).set_index("note"))
    st.caption(f"{len(notes)} réponses notées par un seul évaluateur : chiffre indicatif.")
else:
    st.info("Aucune note trouvée dans data/eval/notes_terminal.jsonl.")

st.header("3. Classificateur de thèmes")
st.caption("Test : 58 questions écrites à la main, 8 thèmes. Un écart de 1 à 3 questions n'est pas significatif.")
clf = pd.DataFrame([
    ("Référence (classe majoritaire)", 0.155, None),
    ("TF-IDF + SVM", 0.810, 0.848),
    ("CamemBERT (10 époques)", 0.879, 0.891),
    ("e5 + régression logistique (retenu)", 0.897, 0.908),
], columns=["Modèle", "Accuracy", "F1 macro"]).set_index("Modèle")
c1, c2 = st.columns(2)
c1.dataframe(clf, use_container_width=True)
c2.bar_chart(clf.drop(index="Référence (classe majoritaire)")[["Accuracy"]].sort_values("Accuracy"))
st.caption("Le SVM a été mesuré sur les données non nettoyées (676 questions), les deux autres sur les 664 propres.")

st.header("4. Temps de réponse et refus")
LOTS = {"5 articles": "data/eval/reponses_brutes.jsonl", "8 articles": "data/eval/reponses_k8.jsonl",
        "5 articles + reranker": "data/eval/reponses_rr_k5.jsonl"}
lignes = []
for nom, chemin in LOTS.items():
    rows = lire(chemin)
    if rows:
        hs = [r for r in rows if not r["attendus"]]
        lignes.append((nom, len(rows), round(statistics.median(r["secondes"] for r in rows)),
                       f"{sum(bool(r['refus']) for r in hs)}/{len(hs)}"))
if lignes:
    st.dataframe(pd.DataFrame(lignes, columns=["Configuration", "Questions", "Temps médian (s)", "Refus corrects (hors sujet)"]).set_index("Configuration"),
                 use_container_width=True)
st.caption("Temps médian : certaines durées incluent une mise en veille de l'ordinateur, la moyenne serait faussée.")
