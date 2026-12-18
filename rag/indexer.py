import json
from pathlib import Path

from qdrant_client import QdrantClient, models
from sentence_transformers import SentenceTransformer

COLLECTION = "droit_famille"
MODELE = "intfloat/multilingual-e5-base"

lignes = Path("data/processed/code_famille_articles.jsonl").read_text(encoding="utf-8").splitlines()
records = [json.loads(l) for l in lignes]


def contexte(r):
    morceaux = [r["code"], r.get("livre"), r.get("titre"), r.get("chapitre"),
                r.get("section"), f"Article {r['numero']}"]
    return " | ".join(m for m in morceaux if m)


# E5 demande le préfixe "passage: " pour les documents et "query: " pour les questions
textes = [f"passage: {contexte(r)}\n{r['texte']}" for r in records]

model = SentenceTransformer(MODELE)
model.max_seq_length = 512
vecteurs = model.encode(textes, batch_size=16, normalize_embeddings=True, show_progress_bar=True)

client = QdrantClient("localhost", port=6333)
if client.collection_exists(COLLECTION):
    client.delete_collection(COLLECTION)
client.create_collection(
    COLLECTION,
    vectors_config=models.VectorParams(size=int(vecteurs.shape[1]), distance=models.Distance.COSINE),
)
client.upsert(
    COLLECTION,
    points=[models.PointStruct(id=i, vector=v.tolist(), payload=r)
            for i, (r, v) in enumerate(zip(records, vecteurs))],
)
print("Articles indexés :", client.count(COLLECTION).count)