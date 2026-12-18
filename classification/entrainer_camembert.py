import json
from pathlib import Path

import numpy as np
import torch
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from torch.utils.data import DataLoader
from transformers import AutoModelForSequenceClassification, AutoTokenizer, get_linear_schedule_with_warmup

torch.manual_seed(42)
np.random.seed(42)
torch.set_num_threads(max(1, torch.get_num_threads()))
NOM = "camembert-base"
EPOQUES, LR, BATCH = 10, 4e-5, 16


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
labels = sorted({r["etiquette"] for r in train} | {r["etiquette"] for r in test})
l2i = {l: i for i, l in enumerate(labels)}
Xtr, ytr = [r["texte"] for r in train], [l2i[r["etiquette"]] for r in train]
Xte, yte = [r["texte"] for r in test], [l2i[r["etiquette"]] for r in test]
print(f"entrainement : {len(Xtr)} | test : {len(Xte)} | classes : {labels}", flush=True)

tok = AutoTokenizer.from_pretrained(NOM)
model = AutoModelForSequenceClassification.from_pretrained(NOM, num_labels=len(labels))

# poids de classes pour compenser le grand nombre de hors_sujet
cnt = np.bincount(ytr, minlength=len(labels))
poids = torch.tensor(len(ytr) / (len(labels) * cnt), dtype=torch.float)
perte = torch.nn.CrossEntropyLoss(weight=poids)


def batches(X, y, melange):
    idx = np.random.permutation(len(X)) if melange else np.arange(len(X))
    for i in range(0, len(X), BATCH):
        b = idx[i:i + BATCH]
        enc = tok([X[j] for j in b], padding=True, truncation=True, max_length=96, return_tensors="pt")
        yield enc, torch.tensor([y[j] for j in b])


opt = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=0.01)
total = EPOQUES * ((len(Xtr) + BATCH - 1) // BATCH)
sch = get_linear_schedule_with_warmup(opt, int(0.1 * total), total)

for ep in range(1, EPOQUES + 1):
    model.train()
    somme, n = 0.0, 0
    for enc, y in batches(Xtr, ytr, True):
        sortie = model(**enc)
        loss = perte(sortie.logits, y)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step(); sch.step(); opt.zero_grad()
        somme += loss.item(); n += 1
        if n % 10 == 0:
            print(f"  epoque {ep} batch {n} perte {somme / n:.3f}", flush=True)
    print(f"epoque {ep}/{EPOQUES} terminee, perte moyenne {somme / n:.3f}", flush=True)

model.eval()
pred = []
with torch.no_grad():
    for enc, _ in batches(Xte, yte, False):
        pred += model(**enc).logits.argmax(-1).tolist()

print("\n==================== CamemBERT (ajuste) ====================")
print(f"accuracy {accuracy_score(yte, pred):.3f} | F1 macro {f1_score(yte, pred, average='macro'):.3f}")
print(classification_report(yte, pred, labels=range(len(labels)), target_names=labels, zero_division=0, digits=2))
print("matrice de confusion (lignes = reel, colonnes = predit) :")
print("            " + " ".join(f"{l[:5]:>5}" for l in labels))
for l, ligne in zip(labels, confusion_matrix(yte, pred, labels=range(len(labels)))):
    print(f"{l[:11]:11} " + " ".join(f"{v:5d}" for v in ligne))
err = [(x, labels[a], labels[p]) for x, a, p in zip(Xte, yte, pred) if a != p]
print(f"\n{len(err)} erreurs sur {len(yte)} :")
for x, a, p in err:
    print(f"  reel={a:20} predit={p:20} | {x[:90]}")

