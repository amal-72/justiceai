import csv
import json
from pathlib import Path

rows = [json.loads(l) for l in Path("data/eval/reponses_brutes.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
qs = {json.loads(l)["id"]: json.loads(l) for l in Path("data/eval/questions.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()}

hs = [r for r in rows if not r["attendus"]]
ds = [r for r in rows if r["attendus"]]
print(f"{len(rows)} reponses : {len(ds)} dans le perimetre, {len(hs)} hors sujet\n")

print("== Hors sujet ==")
print(f"refus corrects : {sum(r['refus'] for r in hs)} / {len(hs)}\n")

print("== Dans le perimetre ==")
refus_tort = [r["id"] for r in ds if r["refus"]]
sans_cit = [r["id"] for r in ds if not r["refus"] and not r["cites"]]
invalid = [r["id"] for r in ds if not r["citations_valides"]]
rep = [r for r in ds if not r["refus"] and r["cites"]]
print(f"refus a tort : {len(refus_tort)} {refus_tort}")
print(f"reponses sans citation : {len(sans_cit)} {sans_cit}")
print(f"citations hors contexte : {len(invalid)} {invalid}")
print(f"reponses avec citations : {len(rep)}\n")

print(f"{'id':5} {'attendus':24} {'dans le contexte':20} {'cites':16} {'cites attendus':14}")
tot_ctx = tot_cit = 0
for r in ds:
    att = set(r["attendus"])
    ctx = att & set(r["fournis"])
    cit = att & set(r["cites"])
    tot_ctx += len(ctx) / len(att)
    tot_cit += len(cit) / len(att)
    flag = "" if cit else "  <-- aucun attendu cite"
    print(f"{r['id']:5} {str(sorted(att)):24} {str(sorted(ctx)):20} {str(r['cites']):16} {str(sorted(cit)):14}{flag}")
n = len(ds)
print(f"\npart moyenne des articles attendus presents dans le contexte : {tot_ctx / n:.2f}")
print(f"part moyenne des articles attendus cites dans la reponse    : {tot_cit / n:.2f}")
print(f"temps moyen par reponse : {sum(r['secondes'] for r in rows) / len(rows):.0f} s")

with open("data/eval/reponses_a_noter.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, delimiter=";")
    w.writerow(["id", "question", "attendus", "cites", "reponse", "note (correcte/incomplete/fausse/refus_a_tort/refus_correct)", "commentaire"])
    for r in rows:
        w.writerow([r["id"], r["question"], r["attendus"], r["cites"], r["reponse"], "", ""])
print("\nFichier a noter : data/eval/reponses_a_noter.csv")
