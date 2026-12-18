import json
from pathlib import Path

rows = [json.loads(l) for l in
        Path("data/processed/code_famille_articles.jsonl").read_text(encoding="utf-8").splitlines()]
lignes = [f"Art. {r['numero']} [{r.get('titre') or ''}] {r['texte']}" for r in rows]
Path("data/processed/code_famille_lisible.txt").write_text("\n".join(lignes), encoding="utf-8")
print(len(lignes), "articles exportés")