import re
import sys
import time

import requests

from retrieval import Retriever

MODELE = "qwen2.5:7b"
SYSTEME = """Tu es un assistant d'aide à la recherche juridique pour des avocats et juristes marocains.
Règles strictes :
1. Réponds uniquement à partir des articles du Code de la famille fournis. N'utilise aucune autre connaissance.
2. Cite chaque affirmation avec son article, au format [Art. 79]. Ne cite que des articles fournis.
3. N'invente aucun délai, montant, formalité ou condition absent des articles.
4. Si les articles fournis ne permettent pas de répondre, ou si la question ne relève pas du droit de la famille, réponds uniquement par le mot INSUFFISANT.
5. Réponds en français, de façon structurée et concise (200 mots maximum), puis termine par une ligne « Limites : » indiquant ce que la réponse ne couvre pas.
6. Énonce d'abord la règle générale, puis les exceptions. Ne présente comme « autre cas » que ce que l'article dit explicitement.
7. N'utilise que les articles qui répondent directement à la question et ignore ceux qui traitent d'un autre sujet. Ne mélange pas des procédures distinctes.
Tu ne donnes pas d'avis juridique engageant."""


def construire_contexte(articles):
    blocs = []
    for a in articles:
        blocs.append(f"[Art. {a['numero']}] ({a.get('titre') or 'Dispositions générales'})\n{a['texte']}")
    return "\n\n".join(blocs)


def interroger(question, articles):
    message = f"Articles disponibles :\n\n{construire_contexte(articles)}\n\nQuestion : {question}"
    r = requests.post(
        "http://localhost:11434/api/chat",
        json={
            "model": MODELE,
            "stream": False,
            "messages": [{"role": "system", "content": SYSTEME}, {"role": "user", "content": message}],
            "options": {"temperature": 0, "seed": 42, "num_ctx": 8192},
        },
        timeout=900,
    )
    r.raise_for_status()
    return r.json()["message"]["content"].strip()


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "Quelles dispositions encadrent la procédure de divorce ?"
    retriever = Retriever()
    articles = retriever.search(question, k=5)
    fournis = {a["numero"] for a in articles}

    print("Question :", question)
    print("Articles récupérés :", sorted(fournis))
    debut = time.time()
    reponse = interroger(question, articles)
    print(f"(réponse générée en {time.time() - debut:.0f} s)\n")

    if reponse.upper().startswith("INSUFFISANT"):
        print("Réponse : les sources disponibles ne permettent pas de répondre de façon fiable.")
    else:
        print(reponse)
        cites = sorted({int(x) for x in re.findall(r"Art\.?\s*(\d+)", reponse)})
        invalides = [c for c in cites if c not in fournis]
        print("\nArticles cités :", cites)
        print("Vérification des citations :", "OK" if cites and not invalides else
              f"PROBLÈME (articles non fournis : {invalides})" if invalides else "AUCUNE CITATION")
    print("\nOutil d'aide à la recherche : vérifiez les textes officiels. Ne constitue pas un avis juridique.")


