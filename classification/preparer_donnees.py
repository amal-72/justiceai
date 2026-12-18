import csv
import json
import random
import re
import unicodedata
from collections import Counter
from pathlib import Path

random.seed(11)
FUITES = {
    "ecole changee (exemple de la consigne)": r"changer.{0,40}\u00e9cole|\u00e9cole.{0,40}changer|modifier l.\u00e9cole|changer d.\u00e9cole",
    "tante (exemple de la consigne)": r"\btante\b",
    "dernieres volontes (exemple)": r"derni\u00e8res? volont\u00e9s?",
    "loyer +30 % (exemple)": r"augmenter\s+mon\s+loyer\s+de\s+30",
}


def norm(s):
    s = unicodedata.normalize("NFKD", s.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9 ]", "", s).strip()


def lire(chemin):
    return [json.loads(l) for l in Path(chemin).read_text(encoding="utf-8").splitlines() if l.strip()]


test = {norm(r["texte"]) for r in lire("data/eval/classif_test.jsonl")}
brut = lire("data/processed/classif_train_v2.jsonl")

vus, propres, rejets = set(), [], Counter()
for r in brut:
    t = r["texte"].strip().strip('"\u00ab\u00bb ')
    n = norm(t)
    fuite = next((nom for nom, motif in FUITES.items() if re.search(motif, t, re.I)), None)
    if not t.endswith("?"):
        rejets["pas une question"] += 1
    elif not 25 <= len(t) <= 220:
        rejets["longueur"] += 1
    elif re.search(r"\barticle\b|\bart\.", t, re.I):
        rejets["cite un article"] += 1
    elif fuite:
        rejets["recopie : " + fuite] += 1
    elif n in vus:
        rejets["doublon"] += 1
    elif n in test:
        rejets["identique au jeu de test"] += 1
    else:
        vus.add(n)
        propres.append({**r, "texte": t})

with Path("data/processed/classif_train.jsonl").open("w", encoding="utf-8") as f:
    for r in propres:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")

print(f"{len(brut)} questions generees -> {len(propres)} conservees")
for k, v in rejets.most_common():
    print(f"  rejet : {k:50} {v}")
print("\nPar etiquette (entrainement) :")
for k, v in sorted(Counter(r["etiquette"] for r in propres).items()):
    print(f"  {k:12} {v}")

par = {}
for r in propres:
    par.setdefault(r["etiquette"], []).append(r)
echant = [r for l in par.values() for r in random.sample(l, min(6, len(l)))]
random.shuffle(echant)
with open("data/processed/classif_relecture.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, delimiter=";")
    w.writerow(["etiquette_proposee", "texte", "etiquette_juste (O/N)", "commentaire"])
    for r in echant:
        w.writerow([r["etiquette"], r["texte"], "", ""])
print(f"\nA relire : data/processed/classif_relecture.csv ({len(echant)} questions)")
