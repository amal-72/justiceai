import os
import json
import re
import sys
import time
from pathlib import Path

from repondre import interroger
from retrieval import Retriever

N = int(sys.argv[1]) if len(sys.argv) > 1 else 999
qs = [json.loads(l) for l in Path("data/eval/questions.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
qs = [q for q in qs if q["articles"] or q["sous_theme"] == "hors_sujet"]

K = int(os.environ.get("K", "5"))
sortie = Path("data/eval/reponses_brutes.jsonl" if K == 5 else f"data/eval/reponses_k{K}.jsonl")
if os.environ.get("RERANK") == "1":
    sortie = Path(f"data/eval/reponses_rr_k{K}.jsonl")
deja = set()
if sortie.exists():
    deja = {json.loads(l)["id"] for l in sortie.read_text(encoding="utf-8").splitlines() if l.strip()}
a_faire = [q for q in qs if q["id"] not in deja][:N]
print(len(deja), "deja faites,", len(a_faire), "a faire maintenant", flush=True)

if os.environ.get("RERANK") == "1":
    from retrieval_rr import RerankRetriever
    retriever = RerankRetriever()
else:
    retriever = Retriever()
with sortie.open("a", encoding="utf-8") as f:
    for q in a_faire:
        arts = retriever.search(q["question"], k=K)
        fournis = [a["numero"] for a in arts]
        t0 = time.time()
        rep = interroger(q["question"], arts)
        refus = rep.upper().startswith("INSUFFISANT")
        cites = [] if refus else sorted({int(x) for x in re.findall(r"Art\.?\s*(\d+)", rep)})
        ligne = {
            "id": q["id"], "question": q["question"], "attendus": q["articles"],
            "fournis": fournis, "refus": refus, "reponse": rep, "cites": cites,
            "citations_valides": all(c in fournis for c in cites),
            "attendus_fournis": sorted(set(q["articles"]) & set(fournis)),
            "secondes": round(time.time() - t0),
            "note_manuelle": "",
        }
        f.write(json.dumps(ligne, ensure_ascii=False) + "\n")
        f.flush()
        print(q["id"], "refus" if refus else "reponse", cites, f"{ligne['secondes']} s", flush=True)
print("Termine ->", sortie)


