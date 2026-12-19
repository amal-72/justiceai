import json
from pathlib import Path
p = Path("data/eval/notes_terminal.jsonl")
rows = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
chg = {"q001": "fausse", "q002": "fausse", "q017": "fausse"}
for r in rows:
    if r["id"] in chg:
        r["note"] = chg[r["id"]]
p.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
from collections import Counter
print(Counter(r["note"] for r in rows))
