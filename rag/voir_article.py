import json, sys
from pathlib import Path
rows = {}
for l in Path("data/processed/code_famille_articles.jsonl").read_text(encoding="utf-8").splitlines():
    r = json.loads(l); rows[r["numero"]] = r
for n in sys.argv[1:]:
    r = rows.get(int(n))
    print(f"\n--- Article {n} | {r.get('titre')}\n{r['texte']}" if r else f"Article {n} introuvable")
