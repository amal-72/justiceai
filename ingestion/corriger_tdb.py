from pathlib import Path

p = Path("app/pages/1_Tableau_de_bord.py")
t = p.read_text(encoding="utf-8-sig")
r = [
    ('c2.bar_chart(rech[["Recall@5", "MRR"]])',
     'c2.bar_chart(rech[["Recall@5", "MRR"]], stack=False)'),
    ('c2.bar_chart(df)',
     'c2.bar_chart(df.reset_index().rename(columns={"index": "note"}).assign(note=lambda d: pd.Categorical(d["note"], ["correcte", "incomplète", "fausse"], ordered=True)).set_index("note"))'),
    ('c2.bar_chart(clf[["Accuracy"]])',
     'c2.bar_chart(clf.drop(index="Référence (classe majoritaire)")[["Accuracy"]].sort_values("Accuracy"))'),
]
for a, b in r:
    print("OK " if t.count(a) == 1 else "ATTENTION ", a[:40])
    t = t.replace(a, b, 1)
p.write_text(t, encoding="utf-8")
