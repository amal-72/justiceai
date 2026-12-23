from pathlib import Path

p = Path("app/Assistant.py")
t = p.read_text(encoding="utf-8-sig")

a1 = '''theme_ui.hero("JusticeAI",
              "Posez une question de droit de la famille. JusticeAI retrouve les articles du Code "
              "et rédige une réponse qui cite ses sources.",
              ("400 articles", "Réponse sourcée", "Refus hors sujet", "100 % local"))'''
b1 = '''_h = st.session_state.get("historique", [])
if _h and st.session_state.get("choix") is not None:
    theme_ui.hero("JusticeAI", "Recherche dans le Code de la famille marocain.")
else:
    theme_ui.landing()'''

a2 = '''    st.info("Aucune recherche pour le moment. Choisissez un exemple ci-dessus ou écrivez votre question.")'''
b2 = '''    theme_ui.etapes()'''

for nom, a, b in (("accueil", a1, b1), ("etapes", a2, b2)):
    print("OK " + nom if t.count(a) == 1 else "ATTENTION " + nom)
    t = t.replace(a, b, 1)
p.write_text(t, encoding="utf-8")
