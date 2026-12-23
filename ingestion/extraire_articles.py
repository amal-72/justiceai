import json
import sys
from pathlib import Path

debut = int(sys.argv[1]) if len(sys.argv) > 1 else 336
fin = int(sys.argv[2]) if len(sys.argv) > 2 else 351
sortie = Path(sys.argv[3] if len(sys.argv) > 3 else "data/processed/succession_extrait.txt")

rows = {}
for l in Path("data/processed/code_famille_articles.jsonl").read_text(encoding="utf-8").splitlines():
    if l.strip():
        r = json.loads(l)
        rows[r["numero"]] = r

txt = "\n\n".join(f"Article {n} | {rows[n].get('titre')}\n{rows[n]['texte']}"
                  for n in range(debut, fin + 1) if n in rows)
sortie.write_text(txt, encoding="utf-8")
print(f"{len(txt)} caractères écrits dans {sortie} (articles {debut} à {fin})")
