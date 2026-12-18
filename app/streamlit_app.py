import json
import os
import re
import sys
import time
from pathlib import Path

import requests
import streamlit as st

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "rag"))

from repondre import SYSTEME, construire_contexte  # noqa: E402

RE_CIT = re.compile(r"\bArt(?:icles?)?\.?\s*\[?(\d+)", re.I)

st.set_page_config(page_title="JusticeAI", page_icon="⚖️", layout="wide")


@st.cache_resource(show_spinner="Chargement des modèles de recherche (1 à 3 minutes la première fois)...")
def charger(reranker: bool):
    if reranker:
        from retrieval_rr import RerankRetriever
        return RerankRetriever()
    from retrieval import Retriever
    return Retriever()


def generer(question, articles, modele):
    message = f"Articles disponibles :\n\n{construire_contexte(articles)}\n\nQuestion : {question}"
    r = requests.post(
        "http://localhost:11434/api/chat",
        json={"model": modele, "stream": True,
              "messages": [{"role": "system", "content": SYSTEME}, {"role": "user", "content": message}],
              "options": {"temperature": 0, "seed": 42, "num_ctx": 8192}},
        stream=True, timeout=900)
    r.raise_for_status()
    for ligne in r.iter_lines():
        if ligne:
            morceau = json.loads(ligne)
            yield morceau.get("message", {}).get("content", "")


with st.sidebar:
    st.header("Réglages")
    modele = st.selectbox("Modèle de langage (local)", ["qwen2.5:7b", "qwen2.5:3b"])
    reranker = st.toggle("Reranker (meilleur classement, plus lent)", value=True)
    k = st.slider("Nombre d'articles fournis au modèle", 3, 8, 5)
    st.divider()
    st.caption("Corpus : Code de la famille (loi 70-03), version consolidée du 4 février 2016, "
               "extrait du portail Adala. Une réforme du Code est annoncée : vérifiez le texte en vigueur.")
    st.caption("Traitement 100 % local : aucune question n'est envoyée à un service tiers ni conservée.")

st.title("⚖️ JusticeAI")
st.caption("Assistant d'aide à la recherche dans le Code de la famille marocain, pour avocats et juristes")
st.warning("Outil d'aide à la recherche. Il ne remplace ni l'analyse du professionnel, ni la vérification "
           "dans les textes officiels. Les réponses peuvent contenir des erreurs : contrôlez chaque article cité.")

question = st.text_area(
    "Décrivez la question ou la situation",
    height=110,
    placeholder="Ex. : La mère qui se remarie perd-elle la garde de ses enfants ?")

def afficher(res):
    st.subheader("Réponse")
    st.caption(f"Question : {res['question']}")
    if res["refus"]:
        st.info("Les sources disponibles ne permettent pas de répondre de façon fiable. "
                "La question sort peut-être du droit de la famille, ou le Code ne la traite pas.")
    else:
        st.markdown(res["texte"])
    st.caption(f"Recherche : {res['t_rech']:.0f} s | Génération : {res['t_gen']:.0f} s | Modèle : {res['modele']}")

    if not res["refus"]:
        invalides = [c for c in res["cites"] if c not in res["fournis"]]
        if not res["cites"]:
            st.error("Aucune citation : cette réponse n'est pas vérifiable. Ne vous y fiez pas.")
        elif invalides:
            st.error(f"Articles cités qui ne figurent pas dans les sources fournies : {invalides}. "
                     "Ne vous fiez pas à ces affirmations.")
        else:
            st.success(f"Les articles cités ({', '.join(map(str, res['cites']))}) font bien partie des sources fournies.")
        st.caption("Cette vérification ne contrôle pas le sens : un article peut être cité mais mal interprété. "
                   "Relisez les articles ci-dessous.")

    st.subheader("Articles consultés")
    for a in res["articles"]:
        etat = "cité dans la réponse" if a["numero"] in res["cites"] else "fourni, non cité"
        with st.expander(f"Article {a['numero']}  |  {a.get('titre') or 'Dispositions générales'}  |  {etat}"):
            st.write(a["texte"])
            st.caption("Code de la famille (loi 70-03), version consolidée du 4 février 2016")


if "historique" not in st.session_state:
    st.session_state.historique = []

if st.button("Rechercher", type="primary", disabled=not question.strip()):
    q = question.strip()
    try:
        retriever = charger(reranker)
        t0 = time.time()
        articles = retriever.search(q, k=k)
        t_rech = time.time() - t0
    except Exception as e:
        st.error("La recherche a échoué. Vérifiez que Docker et Qdrant tournent "
                 "(commande : . .\\demarrer.ps1).")
        st.exception(e)
        st.stop()
    fournis = [a["numero"] for a in articles]
    st.caption(f"Articles retrouvés : {', '.join(map(str, fournis))}. Génération de la réponse en cours...")

    zone = st.empty()
    texte = ""
    t1 = time.time()
    try:
        for morceau in generer(q, articles, modele):
            texte += morceau
            if not texte.strip().upper().startswith("INSUFF"):
                zone.markdown(texte)
    except Exception as e:
        st.error("Le modèle de langage ne répond pas. Vérifiez qu'Ollama est lancé (commande : ollama list).")
        st.exception(e)
        st.stop()

    refus = texte.strip().upper().startswith("INSUFFISANT")
    cites = [] if refus else sorted({int(x) for x in RE_CIT.findall(texte)})
    st.session_state.historique.insert(0, {
        "question": q, "texte": texte, "refus": refus, "cites": cites, "fournis": fournis,
        "articles": articles, "t_rech": t_rech, "t_gen": time.time() - t1, "modele": modele})
    st.session_state["choix"] = 0
    st.rerun()

h = st.session_state.historique
if h:
    choix = st.selectbox(
        "Réponse affichée (les plus récentes en premier)", range(len(h)), key="choix",
        format_func=lambda i: f"{i + 1}. {h[i]['question'][:90]}")
    afficher(h[choix])
