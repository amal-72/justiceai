import json
from collections import Counter
from pathlib import Path

SORTIE = Path("data/eval/notes_terminal.jsonl")


def lire(p):
    return [json.loads(l) for l in Path(p).read_text(encoding="utf-8").splitlines() if l.strip()]


quest = {q["id"]: q["question"] for q in lire("data/eval/questions.jsonl")}
arts = {a["numero"]: a for a in lire("data/processed/code_famille_articles.jsonl")}
reps = [r for r in lire("data/eval/reponses_brutes.jsonl") if r["attendus"]]
deja = {r["id"]: r for r in lire(SORTIE)} if SORTIE.exists() else {}

print("fausse = contraire aux articles, inventee, ou change la conclusion juridique")
print("incomplete = exacte mais sans la regle principale ou une condition importante")
print("correcte = exacte, complete sur l'essentiel, sans ajout non source")
print(f"{len(deja)} deja notees sur {len(reps)}. Reponses : c / i / f, s = passer, q = quitter\n")

for n, r in enumerate(reps, 1):
    if r["id"] in deja:
        continue
    print("=" * 78)
    print(f"[{n}/{len(reps)}] {r['id']} | {quest.get(r['id'], r.get('question', '?'))}")
    print("\nREPONSE DU SYSTEME :\n" + r["reponse"])
    print("\nARTICLES ATTENDUS :")
    for num in r["attendus"]:
        a = arts.get(num)
        if a:
            print(f"  Art. {num} : {a['texte'][:650]}")
    while True:
        note = input("\nNote (c/i/f/s/q) : ").strip().lower()
        if note in ("c", "i", "f", "s", "q"):
            break
    if note == "q":
        break
    if note == "s":
        continue
    com = input("Commentaire (Entree pour passer) : ").strip()
    with SORTIE.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"id": r["id"], "note": {"c": "correcte", "i": "incomplete", "f": "fausse"}[note],
                            "commentaire": com}, ensure_ascii=False) + "\n")

fin = lire(SORTIE) if SORTIE.exists() else []
print(f"\nBILAN : {len(fin)} notees ->", dict(Counter(x["note"] for x in fin)))
