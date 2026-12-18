import json
from collections import Counter
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict

SEUIL = 0.6


def lire(chemin):
    out = []
    for l in Path(chemin).read_text(encoding="utf-8").splitlines():
        if l.strip():
            r = json.loads(l)
            if r["etiquette"] in ("testament", "succession"):
                r["etiquette"] = "testament_succession"
            out.append(r)
    return out


train, test = lire("data/processed/classif_train.jsonl"), lire("data/eval/classif_test.jsonl")
Xtr, ytr = [r["texte"] for r in train], np.array([r["etiquette"] for r in train])
Xte, yte = [r["texte"] for r in test], [r["etiquette"] for r in test]

enc = SentenceTransformer("intfloat/multilingual-e5-base")
emb = lambda L: enc.encode(["query: " + x for x in L], batch_size=32, normalize_embeddings=True, show_progress_bar=False)
Etr, Ete = emb(Xtr), emb(Xte)

clf = LogisticRegression(max_iter=3000, C=10, class_weight="balanced")
proba = cross_val_predict(clf, Etr, ytr, cv=StratifiedKFold(5, shuffle=True, random_state=0), method="predict_proba")
classes = np.array(sorted(set(ytr)))
pred = classes[proba.argmax(1)]
conf = proba.max(1)
suspect = (pred != ytr) & (conf >= SEUIL)

print(f"{suspect.sum()} questions suspectes sur {len(ytr)} ({suspect.mean():.0%})")
print("par etiquette :", dict(Counter(ytr[suspect])))
print("\n25 exemples retires (etiquette donnee -> etiquette probable) :")
for i in np.where(suspect)[0][:25]:
    print(f"  {ytr[i]:20} -> {pred[i]:20} | {Xtr[i][:90]}")

garde = ~suspect
with Path("data/processed/classif_train_propre.jsonl").open("w", encoding="utf-8") as f:
    for r, g in zip(train, garde):
        if g:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

for nom, E, y in (("avant nettoyage", Etr, ytr), ("apres nettoyage", Etr[garde], ytr[garde])):
    m = LogisticRegression(max_iter=3000, C=10, class_weight="balanced").fit(E, y)
    p = m.predict(Ete)
    print(f"\n{nom:16} ({len(y)} questions) : accuracy {accuracy_score(yte, p):.3f} | F1 macro {f1_score(yte, p, average='macro'):.3f}")
