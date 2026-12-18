import json
import os
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.pipeline import make_pipeline, make_union
from sklearn.svm import LinearSVC

FUSION = os.environ.get("FUSION") == "1"


def lire(chemin):
    out = []
    for l in Path(chemin).read_text(encoding="utf-8").splitlines():
        if l.strip():
            r = json.loads(l)
            if FUSION and r["etiquette"] in ("testament", "succession"):
                r["etiquette"] = "testament_succession"
            out.append(r)
    return out


train, test = lire("data/processed/classif_train.jsonl"), lire("data/eval/classif_test.jsonl")
Xtr, ytr = [r["texte"] for r in train], [r["etiquette"] for r in train]
Xte, yte = [r["texte"] for r in test], [r["etiquette"] for r in test]
labels = sorted(set(ytr) | set(yte))
print(f"entrainement : {len(train)} questions | test : {len(test)} questions | fusion testament+succession : {FUSION}")
print("test par etiquette :", dict(sorted(Counter(yte).items())))


def rapport(nom, pred):
    print(f"\n==================== {nom} ====================")
    print(f"accuracy {accuracy_score(yte, pred):.3f} | F1 macro {f1_score(yte, pred, average='macro'):.3f} "
          f"| F1 pondere {f1_score(yte, pred, average='weighted'):.3f}")
    print(classification_report(yte, pred, labels=labels, zero_division=0, digits=2))
    print("matrice de confusion (lignes = reel, colonnes = predit) :")
    print("            " + " ".join(f"{l[:5]:>5}" for l in labels))
    for l, ligne in zip(labels, confusion_matrix(yte, pred, labels=labels)):
        print(f"{l[:11]:11} " + " ".join(f"{v:5d}" for v in ligne))
    erreurs = [(x, a, p) for x, a, p in zip(Xte, yte, pred) if a != p]
    print(f"\n{len(erreurs)} erreurs sur {len(yte)} :")
    for x, a, p in erreurs:
        print(f"  reel={a:11} predit={p:11} | {x[:95]}")


base = DummyClassifier(strategy="most_frequent").fit(Xtr, ytr)
print(f"\nreference (toujours la classe la plus frequente) : accuracy {accuracy_score(yte, base.predict(Xte)):.3f}")

svm = make_pipeline(
    make_union(TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=2),
               TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True, min_df=2)),
    LinearSVC(C=1.0, class_weight="balanced"))
svm.fit(Xtr, ytr)
rapport("TF-IDF + SVM", svm.predict(Xte))

from sentence_transformers import SentenceTransformer

enc = SentenceTransformer("intfloat/multilingual-e5-base")
emb = lambda L: enc.encode(["query: " + x for x in L], batch_size=32, normalize_embeddings=True, show_progress_bar=False)
lr = LogisticRegression(max_iter=3000, C=10, class_weight="balanced").fit(emb(Xtr), ytr)
rapport("Embeddings e5 + regression logistique", lr.predict(emb(Xte)))
