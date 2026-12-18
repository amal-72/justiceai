import json
import os
from pathlib import Path

from sentence_transformers import CrossEncoder

from retrieval import Retriever

MODELE = os.environ.get("RERANKER", "BAAI/bge-reranker-v2-m3")
N = 20
retriever = Retriever()
reranker = CrossEncoder(MODELE, max_length=512)

qs = [json.loads(l) for l in Path("data/eval/questions.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
qs = [q for q in qs if q["articles"]]

base, rerank = {}, {}
for q in qs:
    cands = retriever.search(q["question"], k=N)
    base[q["id"]] = [a["numero"] for a in cands]
    docs = [f"{a.get('titre') or ''}. {a['texte']}" for a in cands]
    scores = reranker.predict([(q["question"], d) for d in docs])
    ordre = sorted(range(len(cands)), key=lambda i: -scores[i])
    rerank[q["id"]] = [cands[i]["numero"] for i in ordre]
    print(q["id"], "ok", flush=True)


def metriques(listes):
    r5 = h5 = r10 = r20 = rr = 0
    for q in qs:
        liste, att = listes[q["id"]], set(q["articles"])
        r5 += len(att & set(liste[:5])) / len(att)
        h5 += 1 if att & set(liste[:5]) else 0
        r10 += len(att & set(liste[:10])) / len(att)
        r20 += len(att & set(liste[:20])) / len(att)
        rang = next((i + 1 for i, n in enumerate(liste) if n in att), None)
        rr += 1 / rang if rang else 0
    n = len(qs)
    return r5 / n, h5 / n, r10 / n, r20 / n, rr / n


print(f"\n{'methode':22} {'Recall@5':>9} {'Hit@5':>7} {'Recall@10':>10} {'Recall@20':>10} {'MRR':>7}")
for nom, d in (("hybride 2:1 (base)", base), ("hybride + reranker", rerank)):
    print(f"{nom:22} " + " ".join(f"{v:9.3f}" for v in metriques(d)))

print(f"\n{'id':5} {'attendus':26} | {'base top5':16} | {'reranker top5':16}")
for q in qs:
    att = set(q["articles"])
    print(f"{q['id']:5} {str(sorted(att)):26} | {str(sorted(att & set(base[q['id']][:5]))):16} | {str(sorted(att & set(rerank[q['id']][:5]))):16}")
