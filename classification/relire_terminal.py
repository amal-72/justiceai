import csv, random
from pathlib import Path

lignes = list(csv.reader(Path("data/processed/classif_relecture.csv").open(encoding="utf-8-sig"), delimiter=";"))[1:]
random.seed(1)
echant = random.sample(lignes, 30)
n = 0
for i, l in enumerate(echant, 1):
    print(f"\n[{i}/30] Étiquette proposée : {l[0].upper()}\n   {l[1]}")
    while True:
        r = input("   Juste ? (o/n) : ").strip().lower()
        if r in ("o", "n"):
            break
    n += r == "n"
print(f"\nTaux de bruit : {n} mal étiquetées sur 30 = {n / 30:.0%}")
