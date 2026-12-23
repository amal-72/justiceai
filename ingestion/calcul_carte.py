import json
import os

os.environ.setdefault("HF_HUB_OFFLINE", "1")
from collections import Counter
from pathlib import Path

import pandas as pd
from sentence_transformers import SentenceTransformer
from sklearn.manifold import TSNE

arts = [json.loads(l) for l in Path("data/processed/code_famille_articles.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
print(len(arts), "articles ; champs :", sorted(arts[0].keys()))


def court(s):
    s = (s or "Dispositions générales").split(":")[-1].strip().capitalize()
    return s[:46]


enc = SentenceTransformer("intfloat/multilingual-e5-base")
textes = ["passage: " + (a.get("titre") or "") + ". " + a["texte"][:1500] for a in arts]
E = enc.encode(textes, batch_size=16, normalize_embeddings=True, show_progress_bar=True)
xy = TSNE(n_components=2, metric="cosine", perplexity=30, init="pca", random_state=0).fit_transform(E)

df = pd.DataFrame({
    "numero": [a["numero"] for a in arts],
    "x": xy[:, 0], "y": xy[:, 1],
    "livre": [court(a.get("livre")) for a in arts],
    "titre": [court(a.get("titre")) for a in arts],
    "extrait": [a["texte"][:230].replace("\n", " ") + "..." for a in arts],
})
df.to_csv("data/processed/carte_code.csv", index=False, encoding="utf-8")
print("\nArticles par livre :")
for k, v in Counter(df["livre"]).most_common():
    print(f"  {v:4d}  {k}")
print("\nEcrit : data/processed/carte_code.csv")
