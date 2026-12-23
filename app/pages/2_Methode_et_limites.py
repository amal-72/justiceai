import streamlit as st
import theme_ui

st.set_page_config(page_title="Méthode et limites", page_icon="🧭", layout="wide")
theme_ui.appliquer()
theme_ui.hero("Méthode et limites", "Comment JusticeAI fonctionne, et ce qu'il ne sait pas faire.")

c1, c2 = st.columns(2)
with c1:
    st.markdown('<div class="carte"><b>Chaîne de traitement</b></div>', unsafe_allow_html=True)
    st.markdown("""
1. **Compréhension** : un classificateur (e5 + régression logistique) devine le thème et refuse les hors-sujet.
2. **Recherche** : vectorielle + BM25, puis reclassement (bge-reranker-v2-m3).
3. **Réponse** : Qwen 2.5 7B, en local, à partir des seuls articles fournis.
4. **Contrôle** : les articles cités doivent faire partie des sources.
""")
with c2:
    st.markdown('<div class="carte"><b>Limites connues</b></div>', unsafe_allow_html=True)
    st.markdown("""
- Un seul texte : le Code de la famille (version 2016).
- Le modèle de 7 milliards de paramètres lit parfois mal : une exception peut être présentée comme la règle.
- Le contrôle des citations ne vérifie pas le sens.
- Évaluation sur 19 questions annotées : résultats indicatifs.
""")
st.info("Les réponses sont une aide à la recherche, pas un avis juridique.")
