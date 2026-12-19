import sys
from pathlib import Path

from fastapi import FastAPI
from prometheus_client import Counter, Histogram, make_asgi_app
from pydantic import BaseModel

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "agents"))
sys.path.insert(0, str(RACINE / "rag"))

from graphe import comp, poser  # noqa: E402

REQUETES = Counter("justiceai_requetes_total", "Requetes recues", ["route", "theme", "refus"])
DUREE = Histogram("justiceai_duree_secondes", "Duree de traitement", ["route"],
                  buckets=(0.5, 1, 5, 30, 60, 120, 180, 300, 600))

app = FastAPI(title="JusticeAI", description="Assistant de recherche dans le Code de la famille marocain")
app.mount("/metrics", make_asgi_app())


class Question(BaseModel):
    question: str


@app.get("/sante")
def sante():
    return {"etat": "ok"}


@app.post("/classer")
def classer(q: Question):
    with DUREE.labels("classer").time():
        r = comp.analyser(q.question)
    REQUETES.labels("classer", r["theme"], str(r["refus_direct"])).inc()
    return r


@app.post("/repondre")
def repondre(q: Question):
    with DUREE.labels("repondre").time():
        s = poser(q.question)
    refus = bool(s.get("refus"))
    REQUETES.labels("repondre", s.get("theme", "inconnu"), str(refus)).inc()
    return {"theme": s.get("theme"), "refus": refus, "reponse": s.get("reponse", ""),
            "citations": s.get("citations", []),
            "articles": [a["numero"] for a in s.get("articles", [])],
            "secondes": round(s["secondes"], 1)}
