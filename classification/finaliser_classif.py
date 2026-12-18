import json
from pathlib import Path

import joblib
import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.pipeline import make_pipeline, make_union
from sklearn.svm import LinearSVC


def lire(chemin):
    out = []
    for l in Path(chemin).read_text(encoding="utf-8").splitlines():
        if l.strip():
            r = json.loads(l)
            if r["etiquette"] in ("testament", "succession"):
                r["etiquette"] = "testament_succession"
            out.append(r)
    return out


train, test = lire("data/processed/classif_train_propre.jsonl"), lire("data/eval/classif_test.jsonl")
Xtr, ytr = [r["texte"] for r in train], [r["etiquette"] for r in train]
Xte, yte = [r["texte"] for r in test], [r["etiquette"] for r in test]
print(f"entrainement : {len(Xtr)} | test : {len(Xte)}")

# 1. SVM sur les donnees propres
svm = make_pipeline(
    make_union(TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=2),
               TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True, min_df=2)),
    LinearSVC(C=1.0, class_weight="balanced")).fit(Xtr, ytr)
p = svm.predict(Xte)
print(f"TF-IDF + SVM (donnees propres) : accuracy {accuracy_score(yte, p):.3f} | F1 macro {f1_score(yte, p, average='macro'):.3f} | erreurs {sum(a != b for a, b in zip(yte, p))}")

# 2. e5 + regression logistique, sauvegarde
enc = SentenceTransformer("intfloat/multilingual-e5-base")
emb = lambda L: enc.encode(["query: " + x for x in L], batch_size=32, normalize_embeddings=True, show_progress_bar=False)
lr = LogisticRegression(max_iter=3000, C=10, class_weight="balanced").fit(emb(Xtr), ytr)
p = lr.predict(emb(Xte))
print(f"e5 + regression logistique      : accuracy {accuracy_score(yte, p):.3f} | F1 macro {f1_score(yte, p, average='macro'):.3f} | erreurs {sum(a != b for a, b in zip(yte, p))}")

joblib.dump({"modele": lr, "encodeur": "intfloat/multilingual-e5-base"}, "classification/classifieur_e5.joblib")
print("Sauvegarde : classification/classifieur_e5.joblib")

for q in ["La mère qui se remarie perd-elle la garde ?", "Mon employeur m'a licencié sans préavis", "Comment partager l'héritage de mon père ?"]:
    pr = lr.predict_proba(emb([q]))[0]
    i = int(np.argmax(pr))
    print(f"  {lr.classes_[i]:22} ({pr[i]:.0%}) | {q}")
