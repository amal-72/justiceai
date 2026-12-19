from pathlib import Path

p = Path("app/pages/1_Tableau_de_bord.py")
t = p.read_text(encoding="utf-8-sig")
r = [
    ('("TF-IDF + SVM", 0.810, 0.848)', '("TF-IDF + SVM", 0.793, 0.820)'),
    ('st.caption("Le SVM a été mesuré sur les données non nettoyées (676 questions), les deux autres sur les 664 propres.")',
     'st.caption("Les trois modèles sont entraînés sur les mêmes 664 questions nettoyées. Résultats suivis dans MLflow.")'),
]
for a, b in r:
    print("OK " if t.count(a) == 1 else "ATTENTION ", a[:40])
    t = t.replace(a, b, 1)
p.write_text(t, encoding="utf-8")
