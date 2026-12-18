from sentence_transformers import CrossEncoder

from retrieval import Retriever


class RerankRetriever(Retriever):
    def __init__(self):
        super().__init__()
        self.reranker = CrossEncoder("BAAI/bge-reranker-v2-m3", max_length=512)

    def search(self, question, k=5, n=20, **kw):
        cands = super().search(question, k=n)
        docs = [f"{a.get('titre') or ''}. {a['texte']}" for a in cands]
        sc = self.reranker.predict([(question, d) for d in docs])
        ordre = sorted(range(len(cands)), key=lambda i: -sc[i])
        return [cands[i] for i in ordre][:k]
