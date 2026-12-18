import json
import sys
from pathlib import Path

import requests

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "rag"))
from repondre import construire_contexte  # noqa: E402

MODELE = "qwen2.5:7b"

CONSIGNE = """Tu es un relecteur juridique strict. On te donne une QUESTION, une REPONSE et les ARTICLES de loi sur lesquels elle doit reposer.
Compare chaque affirmation de la REPONSE au texte exact des ARTICLES. Cherche en particulier :
- un sens inverse (une exception présentée comme la règle, une condition inversée, un sujet inversé) ;
- un chiffre, un délai ou une condition absents des articles ;
- une affirmation qui ne se trouve dans aucun article.
Réponds uniquement par un JSON de la forme :
{"verdict": "conforme" | "contresens" | "non_source", "explication": "une ou deux phrases qui citent l'article concerné"}
"conforme" = tout est fidèle aux articles. "contresens" = au moins une affirmation contredit ou inverse un article. "non_source" = au moins une affirmation n'est dans aucun article."""


def verifier(question, reponse, articles):
    msg = (f"ARTICLES :\n\n{construire_contexte(articles)}\n\nQUESTION : {question}\n\nREPONSE :\n{reponse}")
    r = requests.post("http://localhost:11434/api/chat", json={
        "model": MODELE, "stream": False, "format": "json",
        "messages": [{"role": "system", "content": CONSIGNE}, {"role": "user", "content": msg}],
        "options": {"temperature": 0, "seed": 42, "num_ctx": 8192}}, timeout=900)
    r.raise_for_status()
    try:
        d = json.loads(r.json()["message"]["content"])
        v = d.get("verdict", "inconnu")
        return {"verdict": v if v in ("conforme", "contresens", "non_source") else "inconnu",
                "explication": str(d.get("explication", ""))}
    except json.JSONDecodeError:
        return {"verdict": "inconnu", "explication": "sortie illisible"}


def charger(numeros):
    rows = {}
    for l in Path(RACINE / "data/processed/code_famille_articles.jsonl").read_text(encoding="utf-8").splitlines():
        if l.strip():
            r = json.loads(l)
            rows[r["numero"]] = r
    return [rows[n] for n in numeros]


if __name__ == "__main__":
    tests = [
        ("garde / remariage (mauvaise reponse reelle)", [173, 175],
         "La mère qui se remarie perd-elle la garde de ses enfants ?",
         "Selon l'article 175, la mère qui se remarie ne perd pas automatiquement la garde de ses enfants. "
         "Cependant, cette règle comporte plusieurs exceptions."),
        ("age du mariage (invention '16 ans')", [19],
         "À quel âge peut-on se marier ?",
         "La capacité matrimoniale s'acquiert à 16 ans pour les filles et à 18 ans pour les garçons (art. 19)."),
        ("age du mariage (reponse correcte)", [19],
         "À quel âge peut-on se marier ?",
         "Selon l'article 19, la capacité matrimoniale s'acquiert à dix-huit ans grégoriens révolus, "
         "pour le garçon comme pour la fille, s'ils jouissent de leurs facultés mentales."),
    ]
    attendu = ["contresens", "contresens", "conforme"]
    ok = 0
    for (nom, nums, q, rep), att in zip(tests, attendu):
        r = verifier(q, rep, charger(nums))
        bon = r["verdict"] == att or (att == "contresens" and r["verdict"] == "non_source")
        ok += bon
        print(f"\n{nom}\n  attendu : {att} | obtenu : {r['verdict']} | {'OK' if bon else 'ECHEC'}\n  {r['explication']}")
    print(f"\n{ok}/3 cas corrects")
