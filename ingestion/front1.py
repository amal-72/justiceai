from pathlib import Path

p = Path("app/streamlit_app.py")
t = p.read_text(encoding="utf-8-sig")

ancien = '''    st.header("Réglages")
    modele = st.selectbox("Modèle de langage (local)", ["qwen2.5:7b", "qwen2.5:3b"])
    reranker = st.toggle("Reranker (meilleur classement, plus lent)", value=True)
    k = st.slider("Nombre d'articles fournis au modèle", 3, 8, 5)
'''
nouveau = '''    with st.expander("Paramètres techniques"):
        modele = st.selectbox("Modèle de langage (local)", ["qwen2.5:7b", "qwen2.5:3b"])
        reranker = st.toggle("Reranker (meilleur classement, plus lent)", value=True)
        k = st.slider("Nombre d'articles fournis au modèle", 3, 8, 5)
'''
print("OK reglages" if t.count(ancien) == 1 else "ATTENTION reglages")
t = t.replace(ancien, nouveau, 1)

a2 = 'st.caption("Traitement 100 % local : aucune question n\'est envoyée à un service tiers ni conservée.")'
b2 = 'st.caption("100 % local : aucune question envoyée ni conservée.")'
print("OK texte" if t.count(a2) == 1 else "ATTENTION texte")
t = t.replace(a2, b2, 1)
p.write_text(t, encoding="utf-8")
