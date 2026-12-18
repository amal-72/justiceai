import json
import re
import statistics
from pathlib import Path

RE = re.compile(r"\bArt(?:icles?)?\.?\s*\[?(\d+)", re.I)
LOTS = {"k5": "data/eval/reponses_brutes.jsonl",
        "k8": "data/eval/reponses_k8.jsonl",
        "rr5": "data/eval/reponses_rr_k5.jsonl"}


def charge(chemin):
    out = {}
    for l in Path(chemin).read_text(encoding="utf-8").splitlines():
        if l.strip():
            r = json.loads(l)
            r["cites2"] = [] if r["refus"] else sorted({int(x) for x in RE.findall(r["reponse"])})
            out[r["id"]] = r
    return out


data = {nom: charge(p) for nom, p in LOTS.items()}
print("(citations recomptees avec la meme regle sur les trois lots)\n")
print(f"{'lot':5} {'ctx':>5} {'cites':>6} {'sans_cit':>9} {'hors_ctx':>9} {'refus_HS':>9} {'mediane':>8}")
for nom, rows in data.items():
    ds = [r for r in rows.values() if r["attendus"]]
    hs = [r for r in rows.values() if not r["attendus"]]
    ctx = sum(len(set(r["attendus"]) & set(r["fournis"])) / len(r["attendus"]) for r in ds) / len(ds)
    cit = sum(len(set(r["attendus"]) & set(r["cites2"])) / len(r["attendus"]) for r in ds) / len(ds)
    sans = [r["id"] for r in ds if not r["refus"] and not r["cites2"]]
    hors = [r["id"] for r in ds if any(c not in r["fournis"] for c in r["cites2"])]
    ref = sum(r["refus"] for r in hs)
    med = statistics.median(r["secondes"] for r in rows.values())
    print(f"{nom:5} {ctx:5.2f} {cit:6.2f} {len(sans):9} {len(hors):9} {ref:>5}/{len(hs)} {med:6.0f} s")
    print(f"      sans citation : {sans} | hors contexte : {hors}")

print(f"\n{'id':5} {'attendus':26} | {'k5 ctx':11} {'k5 cites':11} | {'rr ctx':11} {'rr cites':11}")
for qid, r5 in data["k5"].items():
    if not r5["attendus"] or qid not in data["rr5"]:
        continue
    rr = data["rr5"][qid]
    att = set(r5["attendus"])

    def f(r, cle):
        return str(sorted(att & set(r[cle])))

    print(f"{qid:5} {str(sorted(att)):26} | {f(r5, 'fournis'):11} {f(r5, 'cites2'):11} | {f(rr, 'fournis'):11} {f(rr, 'cites2'):11}")

print("\nTous les articles cites, par lot (pour reperer les ajouts hors annotation) :")
for qid, r5 in data["k5"].items():
    if r5["attendus"] and qid in data["rr5"]:
        print(f"{qid}: k5={r5['cites2']} k8={data['k8'][qid]['cites2']} rr={data['rr5'][qid]['cites2']}")
