import json
from pathlib import Path

from qdrant_client import QdrantClient
from sentence_transformers import SentenceTransformer

K = 5
model = SentenceTransformer("intfloat/multilingual-e5-base")
client = QdrantClient("localhost", port=6333, check_compatibility=False)

lignes = Path("data/eval/questions.jsonl").read_text(encoding="utf-8").splitlines()
qs = [json.loads(l) for l in lignes if l.strip()]
qs = [q for q in qs if q["articles"]]

recalls, rr, hits = [], [], []
for q in qs:
    v = model.encode("query: " + q["question"], normalize_embeddings=True)
    res = client.query_points("droit_famille", query=v.tolist(), limit=K, with_payload=True)
    top = [p.payload["numero"] for p in res.points]
    attendus = set(q["articles"])
    recalls.append(len(attendus & set(top)) / len(attendus))
    rang = next((i + 1 for i, n in enumerate(top) if n in attendus), None)
    rr.append(1 / rang if rang else 0)
    hits.append(1 if rang else 0)
    if not rang:
        print("RATÉ :", q["id"], q["question"], "->", top, "| attendus", sorted(attendus))

n = len(qs)
print(f"\n{n} questions | Recall@{K}: {sum(recalls)/n:.3f} | "
      f"Hit@{K}: {sum(hits)/n:.3f} | MRR: {sum(rr)/n:.3f}")