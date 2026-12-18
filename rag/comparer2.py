import json
import re
import sys
import unicodedata
from pathlib import Path

from nltk.stem.snowball import FrenchStemmer
from qdrant_client import QdrantClient
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer

DETAILS = "--details" in sys.argv
records = [json.loads(l) for l in
           Path("data/processed/code_famille_articles.jsonl").read_text(encoding="utf-8").splitlines()]
nums = [r["numero"] for r in records]

model = SentenceTransformer("intfloat/multilingual-e5-base")
client = QdrantClient("localhost", port=6333, check_compatibility=False)

STOP = set("""le la les un une des du de d l et ou à a au aux en dans sur sous par pour avec sans ce cet cette ces
se sa son ses leur leurs il elle ils elles je tu nous vous mon ma mes ton ta tes que qui quoi dont où est sont être
été fait faire peut peuvent doit doivent ne pas plus ni si comment quel quelle quels quelles y ai mais donc or car""".split())
stem = FrenchStemmer()


def sans_accents(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def tok(t):
    mots = re.findall(r"\w+", t.lower())
    return [sans_accents(stem.stem(m)) for m in mots if m not in STOP and len(m) > 1]


bm25 = BM25Okapi([tok(f"{r.get('titre') or ''} {r['texte']}") for r in records])


def vectoriel(q, n=50):
    v = model.encode("query: " + q, normalize_embeddings=True)
    res = client.query_points("droit_famille", query=v.tolist(), limit=n, with_payload=True)
    return [p.payload["numero"] for p in res.points]


def lexical(q, n=50):
    sc = bm25.get_scores(tok(q))
    ordre = sorted(range(len(sc)), key=lambda i: -sc[i])[:n]
    return [nums[i] for i in ordre]


def fusion(q, poids_vec, poids_lex, n=50, k=60):
    sc = {}
    for liste, w in ((vectoriel(q, n), poids_vec), (lexical(q, n), poids_lex)):
        for rang, num in enumerate(liste):
            sc[num] = sc.get(num, 0) + w / (k + rang + 1)
    return [num for num, _ in sorted(sc.items(), key=lambda x: -x[1])]


METHODES = {
    "vectoriel": vectoriel,
    "BM25 ameliore": lexical,
    "hybride 1:1": lambda q: fusion(q, 1, 1),
    "hybride 2:1": lambda q: fusion(q, 2, 1),
}

qs = [json.loads(l) for l in Path("data/eval/questions.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
qs = [q for q in qs if q["articles"]]

print(f"{len(qs)} questions\n")
print(f"{'methode':14} {'Recall@5':>9} {'Prec@5':>8} {'Hit@5':>7} {'Recall@10':>10} {'MRR':>7}")
for nom, f in METHODES.items():
    r5 = p5 = h5 = r10 = rr = 0
    partiels = []
    for q in qs:
        liste = f(q["question"])
        att = set(q["articles"])
        bons5 = att & set(liste[:5])
        r5 += len(bons5) / len(att)
        p5 += len(bons5) / 5
        h5 += 1 if bons5 else 0
        r10 += len(att & set(liste[:10])) / len(att)
        rang = next((i + 1 for i, n in enumerate(liste) if n in att), None)
        rr += 1 / rang if rang else 0
        if len(bons5) < len(att):
            partiels.append((q["id"], liste[:5], sorted(att)))
    n = len(qs)
    print(f"{nom:14} {r5/n:9.3f} {p5/n:8.3f} {h5/n:7.3f} {r10/n:10.3f} {rr/n:7.3f}")
    if DETAILS:
        for qid, top5, att in partiels:
            print(f"    {qid}: top5={top5} attendus={att}")
