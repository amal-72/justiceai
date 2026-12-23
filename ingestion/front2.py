from pathlib import Path
p = Path("app/pages/1_Tableau_de_bord.py")
t = p.read_text(encoding="utf-8-sig")
a = 'st.title("📊 Tableau de bord")'
b = 'import theme_ui\ntheme_ui.appliquer()\ntheme_ui.hero("Tableau de bord", "Qualité de la recherche, des réponses et du classificateur.")'
print("OK" if t.count(a) == 1 else "ATTENTION")
p.write_text(t.replace(a, b, 1), encoding="utf-8")
