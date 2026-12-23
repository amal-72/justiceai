from pathlib import Path

p = Path("app/pages/3_Explorer_le_Code.py")
t = p.read_text(encoding="utf-8-sig")
a = 'df = pd.read_csv(fichier, encoding="utf-8")\n'
b = a + '''NOMS = {
    "De la succession": "Succession",
    "De la dissolution du pacte de mariage et de se": "Dissolution du mariage",
    "De la capacite et de la representation legale": "Capacité et représentation légale",
    "Du mariage": "Mariage",
    "De la naissance et de ses effets": "Filiation (naissance et effets)",
    "Du testament": "Testament",
    "Dispositions transitoires et finales": "Dispositions finales",
}
df["livre"] = df["livre"].map(lambda s: NOMS.get(s, s))
'''
print("OK" if t.count(a) == 1 else "ATTENTION")
p.write_text(t.replace(a, b, 1), encoding="utf-8")
