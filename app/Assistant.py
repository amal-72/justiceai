import html
import json
import re
import sys
import time
from pathlib import Path

import requests
import streamlit as st

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "rag"))

from repondre import SYSTEME, construire_contexte  # noqa: E402
import theme_ui  # noqa: E402

RE_CIT = re.compile(r"\bArt(?:icles?)?\.?\s*\[?(\d+)", re.I)
EXEMPLES = [
    ("Garde", "La mère qui se remarie perd-elle la garde de ses enfants ?"),
    ("Divorce", "Quelle procédure suivre pour un divorce par consentement mutuel ?"),
    ("Succession", "Qui hérite si le père meurt sans testament ?"),
    ("Mariage", "À quel âge peut-on se marier et comment obtenir une dérogation ?"),
]

st.set_page_config(page_title="JusticeAI", page_icon="⚖️", layout="wide")
theme_ui.appliquer()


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
            yield json.loads(ligne).get("message", {}).get("content", "")


def avec_puces(texte):
    t = html.escape(texte, quote=False)
    return re.sub(r"\[Art\.?\s*(\d+)\]", r'<span class="chip">Art. \1</span>', t)


def choisir(texte):
    st.session_state["q"] = texte


def afficher(res):
    nb_cites = len(res["cites"])
    k1, k2, k3, k4 = st.columns(4)
    k1.markdown(theme_ui.kpi(len(res["articles"]), "articles consultés"), unsafe_allow_html=True)
    k2.markdown(theme_ui.kpi("refus" if res["refus"] else nb_cites, "articles cités"), unsafe_allow_html=True)
    k3.markdown(theme_ui.kpi(f"{res['t_rech']:.0f} s", "recherche"), unsafe_allow_html=True)
    k4.markdown(theme_ui.kpi(f"{res['t_gen']:.0f} s", "rédaction"), unsafe_allow_html=True)
    st.write("")

    gauche, droite = st.columns([3, 2], gap="large")
    with gauche:
        st.markdown(f'<div class="question"><small>Question</small><br>{html.escape(res["question"])}</div>',
                    unsafe_allow_html=True)
        st.markdown("#### Réponse")
        if res["refus"]:
            st.info("Les sources disponibles ne permettent pas de répondre de façon fiable. "
                    "La question sort peut-être du droit de la famille, ou le Code ne la traite pas.")
        else:
            with st.container(border=True):
                st.markdown(avec_puces(res["texte"]), unsafe_allow_html=True)
            invalides = [c for c in res["cites"] if c not in res["fournis"]]
            if not res["cites"]:
                st.error("Aucune citation : réponse non vérifiable. Ne vous y fiez pas.")
            elif invalides:
                st.error(f"Articles cités absents des sources fournies : {invalides}.")
            else:
                st.success("Les articles cités font bien partie des sources fournies.")
            st.caption("Ce contrôle ne vérifie pas le sens : relisez chaque article dans la colonne de droite.")
        st.caption(f"Modèle : {res['modele']}")
    with droite:
        st.markdown("#### Sources")
        for a in res["articles"]:
            cite = a["numero"] in res["cites"]
            tag = '<span class="tag cite">cité</span>' if cite else '<span class="tag fourni">fourni</span>'
            titre = (a.get("titre") or "Dispositions générales").split(":")[-1].strip().capitalize()
            with st.expander(f"Art. {a['numero']}  ·  {titre[:42]}", expanded=cite and len(res["cites"]) <= 2):
                st.markdown(tag, unsafe_allow_html=True)
                st.write(a["texte"])
        st.caption("Code de la famille (loi 70-03), version consolidée du 4 février 2016.")


if "historique" not in st.session_state:
    st.session_state.historique = []

with st.sidebar:
    st.markdown('<div class="marque">⚖️ JusticeAI</div>'
                '<div class="marque-sous">Recherche dans le Code de la famille</div>', unsafe_allow_html=True)
    if st.button("Nouvelle recherche", use_container_width=True):
        st.session_state["q"] = ""
        st.session_state["choix"] = None
        st.rerun()
    h = st.session_state.historique
    if h:
        st.markdown("**Cette session**")
        st.radio("historique", range(len(h)), key="choix", label_visibility="collapsed",
                 format_func=lambda i: f"{h[i]['question'][:46]}")
    with st.expander("Paramètres techniques"):
        modele = st.selectbox("Modèle de langage (local)", ["qwen2.5:7b", "qwen2.5:3b"])
        reranker = st.toggle("Reranker (meilleur classement, plus lent)", value=True)
        k = st.slider("Articles fournis au modèle", 3, 8, 5)
    st.divider()
    st.caption("100 % local : aucune question n'est envoyée à un service tiers ni conservée. "
               "L'historique disparaît à la fermeture de la page.")

_h = st.session_state.get("historique", [])
if _h and st.session_state.get("choix") is not None:
    theme_ui.hero("JusticeAI", "Recherche dans le Code de la famille marocain.")
else:
    theme_ui.landing()

st.markdown("**Par où commencer ?**")
for col, (nom, ex) in zip(st.columns(len(EXEMPLES)), EXEMPLES):
    col.button(f"{nom} : {ex[:34]}…", on_click=choisir, args=(ex,), use_container_width=True, key=f"ex_{nom}")

question = st.text_area("Votre question ou situation", key="q", height=96, label_visibility="collapsed",
                        placeholder="Décrivez la situation : La mère qui se remarie perd-elle la garde de ses enfants ?")
c1, c2 = st.columns([1, 5])
lancer = c1.button("Rechercher", type="primary", use_container_width=True, disabled=not question.strip())
c2.caption("Outil d'aide à la recherche : il ne remplace ni l'analyse du professionnel ni la vérification "
           "dans les textes officiels.")

if lancer:
    q = question.strip()
    with st.status("Analyse de la question…", expanded=True) as etat:
        try:
            st.write("Recherche des articles du Code")
            retriever = charger(reranker)
            t0 = time.time()
            articles = retriever.search(q, k=k)
            t_rech = time.time() - t0
        except Exception as e:
            etat.update(label="La recherche a échoué", state="error")
            st.error("Vérifiez que Docker et Qdrant tournent (commande : . .\\demarrer.ps1).")
            st.exception(e)
            st.stop()
        fournis = [a["numero"] for a in articles]
        st.write(f"Articles retenus : {', '.join(map(str, fournis))}")
        st.write("Rédaction de la réponse (1 à 3 minutes)")
        zone, texte, t1 = st.empty(), "", time.time()
        try:
            for morceau in generer(q, articles, modele):
                texte += morceau
                if not texte.strip().upper().startswith("INSUFF"):
                    zone.markdown(texte)
        except Exception as e:
            etat.update(label="Le modèle ne répond pas", state="error")
            st.error("Vérifiez qu'Ollama est lancé (commande : ollama list).")
            st.exception(e)
            st.stop()
        etat.update(label="Réponse prête", state="complete", expanded=False)
    refus = texte.strip().upper().startswith("INSUFFISANT")
    cites = [] if refus else sorted({int(x) for x in RE_CIT.findall(texte)})
    st.session_state.historique.insert(0, {
        "question": q, "texte": texte, "refus": refus, "cites": cites, "fournis": fournis,
        "articles": articles, "t_rech": t_rech, "t_gen": time.time() - t1, "modele": modele})
    st.session_state["choix"] = 0
    st.rerun()

hist = st.session_state.historique
choix = st.session_state.get("choix")
if hist and choix is not None and choix < len(hist):
    afficher(hist[choix])
else:
    theme_ui.etapes()
