import json
import re
import sys
import time
from pathlib import Path
from typing import TypedDict

import requests
from langgraph.graph import END, StateGraph

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "rag"))
sys.path.insert(0, str(RACINE / "agents"))

from comprehension import Comprehension  # noqa: E402
from repondre import SYSTEME, construire_contexte  # noqa: E402
from retrieval_rr import RerankRetriever  # noqa: E402

RE_CIT = re.compile(r"\bArt(?:icles?)?\.?\s*\[?(\d+)", re.I)
MODELE = "qwen2.5:7b"
K = 5


class Etat(TypedDict, total=False):
    question: str
    theme: str
    confiance: float
    refus: bool
    articles: list
    reponse: str
    citations: list
    etapes: list


comp = Comprehension()
retriever = RerankRetriever()


def n_comprehension(e: Etat) -> Etat:
    r = comp.analyser(e["question"])
    return {"theme": r["theme"], "confiance": r["confiance"], "refus": r["refus_direct"],
            "etapes": e.get("etapes", []) + [f"comprehension : {r['theme']} ({r['confiance']:.0%})"]}


def n_recherche(e: Etat) -> Etat:
    arts = retriever.search(e["question"], k=K)
    return {"articles": arts, "etapes": e["etapes"] + [f"recherche : articles {[a['numero'] for a in arts]}"]}


def n_reponse(e: Etat) -> Etat:
    msg = f"Articles disponibles :\n\n{construire_contexte(e['articles'])}\n\nQuestion : {e['question']}"
    r = requests.post("http://localhost:11434/api/chat", json={
        "model": MODELE, "stream": False,
        "messages": [{"role": "system", "content": SYSTEME}, {"role": "user", "content": msg}],
        "options": {"temperature": 0, "seed": 42, "num_ctx": 8192}}, timeout=900)
    r.raise_for_status()
    texte = r.json()["message"]["content"]
    refus = texte.strip().upper().startswith("INSUFFISANT")
    cites = [] if refus else sorted({int(x) for x in RE_CIT.findall(texte)})
    return {"reponse": texte, "refus": refus, "citations": cites,
            "etapes": e["etapes"] + [f"reponse : {'refus' if refus else 'citations ' + str(cites)}"]}


def apres_comprehension(e: Etat) -> str:
    return "fin" if e["refus"] else "recherche"


g = StateGraph(Etat)
g.add_node("comprehension", n_comprehension)
g.add_node("recherche", n_recherche)
g.add_node("reponse", n_reponse)
g.set_entry_point("comprehension")
g.add_conditional_edges("comprehension", apres_comprehension, {"fin": END, "recherche": "recherche"})
g.add_edge("recherche", "reponse")
g.add_edge("reponse", END)
graphe = g.compile()


def poser(question):
    t0 = time.time()
    s = graphe.invoke({"question": question, "etapes": []})
    s["secondes"] = time.time() - t0
    return s


if __name__ == "__main__":
    for q in sys.argv[1:] or ["Comment créer une SARL au Maroc ?",
                              "La mère qui se remarie perd-elle la garde de ses enfants ?"]:
        s = poser(q)
        print(f"\nQuestion : {q}")
        for et in s["etapes"]:
            print("  ->", et)
        print(f"  ({s['secondes']:.0f} s)")
        if not s.get("reponse"):
            print("  Refus direct : question hors du droit de la famille.")
        else:
            print(s["reponse"])
