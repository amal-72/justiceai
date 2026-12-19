from pathlib import Path
p = Path("app/pages/1_Tableau_de_bord.py")
t = p.read_text(encoding="utf-8-sig")
a, b = '("TF-IDF + SVM", 0.793, 0.820)', '("TF-IDF + SVM", 0.793, 0.817)'
print("OK" if t.count(a) == 1 else "ATTENTION")
p.write_text(t.replace(a, b, 1), encoding="utf-8")
