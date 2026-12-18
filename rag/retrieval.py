import json
import re
import unicodedata
from pathlib import Path

from nltk.stem.snowball import FrenchStemmer
from qdrant_client import QdrantClient
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer

STOP = set("""le la les un une des du de d l et ou à a au aux en dans sur sous par pour avec sans ce cet cette ces
se sa son ses leur leurs il elle ils elles je tu nous vous mon ma mes ton ta tes que qui quoi dont où est sont être
été fait faire peut peuvent doit doivent ne pas plus ni si comment quel quelle quels quelles y ai mais donc or car""".split())
_stem = FrenchStemmer()


def _sans_accents(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def tok(t):
    mots = re.findall(r"\w+", t.lower())
    return [_sans_accents(_stem.stem(m)) for m in mots if m not in STOP and len(m) > 1]


class Retriever:
    def __init__(self):
        lignes = Path("data/processed/code_famille_articles.jsonl").read_text(encoding="utf-8").splitlines()
        self.records = [json.loads(l) for l in lignes]
        self.par_numero = {r["numero"]: r for r in self.records}
        self.model = SentenceTransformer("intfloat/multilingual-e5-base")
        self.client = QdrantClient("localhost", port=6333, check_compatibility=False)
        self.bm25 = BM25Okapi([tok(f"{r.get('titre') or ''} {r['texte']}") for r in self.records])

    def _vec(self, q, n):
        v = self.model.encode("query: " + q, normalize_embeddings=True)
        res = self.client.query_points("droit_famille", query=v.tolist(), limit=n, with_payload=True)
        return [p.payload["numero"] for p in res.points]

    def _lex(self, q, n):
        sc = self.bm25.get_scores(tok(q))
        ordre = sorted(range(len(sc)), key=lambda i: -sc[i])[:n]
        return [self.records[i]["numero"] for i in ordre]

    def search(self, question, k=5, n=50, w_vec=2, w_lex=1, rrf=60):
        sc = {}
        for liste, w in ((self._vec(question, n), w_vec), (self._lex(question, n), w_lex)):
            for rang, num in enumerate(liste):
                sc[num] = sc.get(num, 0) + w / (rrf + rang + 1)
        top = [num for num, _ in sorted(sc.items(), key=lambda x: -x[1])][:k]
        return [self.par_numero[num] for num in top]
