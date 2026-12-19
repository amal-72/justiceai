import json
import statistics
from collections import Counter
from pathlib import Path

import mlflow

mlflow.set_tracking_uri("sqlite:///mlflow.db")
mlflow.set_experiment("rag_configurations")


def lire(chemin):
    f = Path(chemin)
    if not f.exists():
        return []
    return [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]


LOTS = [
    ("5 articles", "data/eval/reponses_brutes.jsonl", {"k": 5, "reranker": False},
     {"recall_at_5": 0.633, "mrr": 0.657}),
    ("8 articles", "data/eval/reponses_k8.jsonl", {"k": 8, "reranker": False},
     {"recall_at_8_hybride": None}),
    ("5 articles + reranker", "data/eval/reponses_rr_k5.jsonl", {"k": 5, "reranker": True},
     {"recall_at_5": 0.655, "mrr": 0.829}),
]
notes = lire("data/eval/notes_terminal.jsonl")

for nom, chemin, params, rech in LOTS:
    rows = lire(chemin)
    if not rows:
        print("fichier absent :", chemin)
        continue
    hs = [r for r in rows if not r["attendus"]]
    ds = [r for r in rows if r["attendus"]]
    met = {"temps_median_s": statistics.median(r["secondes"] for r in rows),
           "refus_corrects_hors_sujet": sum(bool(r["refus"]) for r in hs),
           "n_hors_sujet": len(hs), "n_questions": len(rows),
           "citations_moyennes": sum(len(r.get("cites", [])) for r in ds) / max(1, len(ds))}
    met.update({k: v for k, v in rech.items() if v is not None})
    with mlflow.start_run(run_name=nom):
        mlflow.log_params({**params, "modele": "qwen2.5:7b", "corpus": "Code de la famille (400 articles)"})
        mlflow.log_metrics(met)
        if nom == "5 articles" and notes:
            c = Counter(n["note"] for n in notes)
            mlflow.log_metrics({"notes_correctes": c.get("correcte", 0),
                                "notes_incompletes": c.get("incomplete", 0),
                                "notes_fausses": c.get("fausse", 0)})
            mlflow.set_tag("notes", "19 reponses, un seul evaluateur")
        mlflow.set_tag("source", "fichiers de lots deja produits, non rejoues")
    print(f"{nom:24} mediane {met['temps_median_s']:.0f} s | refus {met['refus_corrects_hors_sujet']}/{met['n_hors_sujet']}")
