import json
import sys
from pathlib import Path

import requests

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "rag"))
sys.path.insert(0, str(RACINE / "agents"))
from repondre import construire_contexte  # noqa: E402
from verification import charger  # noqa: E402

MODELE = "qwen2.5:7b"

CONSIGNE = """Tu es un relecteur juridique strict. On te donne une QUESTION, une REPONSE et des ARTICLES de loi.
Procède en deux temps.
Temps 1 : pour chaque affirmation de la REPONSE, recopie la phrase de l'article qui la fonde, ou écris "aucune".
Temps 2 : pour chaque affirmation, dis si elle est fidèle, si elle inverse le sens (règle présentée comme exception ou l'inverse, condition inversée, sujet inversé), ou si elle n'est dans aucun article.
Vérifie aussi que la REPONSE donne la règle générale de l'article et pas seulement ses exceptions.
Réponds par un JSON :
{"affirmations": [{"texte": "...", "article": "phrase de l'article ou aucune", "jugement": "fidele" | "inverse" | "non_source"}],
 "verdict": "conforme" | "contresens" | "non_source", "explication": "une ou deux phrases"}
Règle de cohérence : si une affirmation est "inverse", le verdict est "contresens" ; si l'une est "non_source" et aucune "inverse", le verdict est "non_source" ; sinon "conforme"."""


def verifier2(question, reponse, articles):
    msg = f"ARTICLES :\n\n{construire_contexte(articles)}\n\nQUESTION : {question}\n\nREPONSE :\n{reponse}"
    r = requests.post("http://localhost:11434/api/chat", json={
        "model": MODELE, "stream": False, "format": "json",
        "messages": [{"role": "system", "content": CONSIGNE}, {"role": "user", "content": msg}],
        "options": {"temperature": 0, "seed": 42, "num_ctx": 8192}}, timeout=900)
    r.raise_for_status()
    try:
        d = json.loads(r.json()["message"]["content"])
    except json.JSONDecodeError:
        return {"verdict": "inconnu", "explication": "sortie illisible", "affirmations": []}
    aff = d.get("affirmations", []) if isinstance(d.get("affirmations"), list) else []
    juges = [str(a.get("jugement", "")) for a in aff if isinstance(a, dict)]
    if "inverse" in juges:
        v = "contresens"
    elif "non_source" in juges:
        v = "non_source"
    elif juges:
        v = "conforme"
    else:
        v = str(d.get("verdict", "inconnu"))
    return {"verdict": v, "explication": str(d.get("explication", "")), "affirmations": aff}


if __name__ == "__main__":
    tests = [
        ("garde / remariage", [173, 175], "La mère qui se remarie perd-elle la garde de ses enfants ?",
         "Selon l'article 175, la mère qui se remarie ne perd pas automatiquement la garde de ses enfants. "
         "Cependant, cette règle comporte plusieurs exceptions.", "contresens"),
        ("age (16 ans)", [19], "À quel âge peut-on se marier ?",
         "La capacité matrimoniale s'acquiert à 16 ans pour les filles et à 18 ans pour les garçons (art. 19).", "contresens"),
        ("age (correct)", [19], "À quel âge peut-on se marier ?",
         "Selon l'article 19, la capacité matrimoniale s'acquiert à dix-huit ans grégoriens révolus, "
         "pour le garçon comme pour la fille, s'ils jouissent de leurs facultés mentales.", "conforme"),
    ]
    ok = 0
    for nom, nums, q, rep, att in tests:
        r = verifier2(q, rep, charger(nums))
        bon = r["verdict"] == att or (att == "contresens" and r["verdict"] == "non_source")
        ok += bon
        print(f"\n{nom} | attendu : {att} | obtenu : {r['verdict']} | {'OK' if bon else 'ECHEC'}")
        print(" ", r["explication"])
        for a in r["affirmations"]:
            if isinstance(a, dict):
                print(f"   - [{a.get('jugement')}] {str(a.get('texte'))[:90]}")
    print(f"\n{ok}/3 cas corrects")
