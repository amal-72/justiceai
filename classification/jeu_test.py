import json
from collections import Counter
from pathlib import Path

MAP = {"mariage": "mariage", "polygamie": "mariage", "biens_epoux": "mariage", "divorce": "divorce",
       "garde": "garde", "pension": "pension", "filiation": "filiation", "tutelle": "tutelle",
       "testament": "testament", "succession": "succession",
       "hors_sujet": "hors_sujet", "hors_corpus": "hors_sujet", "kafala": "hors_sujet"}

rows = []
for f in ("data/eval/questions.jsonl", "data/eval/questions2.jsonl"):
    for l in Path(f).read_text(encoding="utf-8").splitlines():
        if l.strip():
            q = json.loads(l)
            rows.append({"id": q["id"], "texte": q["question"], "etiquette": MAP[q["sous_theme"]]})

with Path("data/eval/classif_test.jsonl").open("w", encoding="utf-8") as f:
    for r in rows:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
print(len(rows), "questions de test")
for k, v in sorted(Counter(r["etiquette"] for r in rows).items()):
    print(f"  {k:12} {v}")
