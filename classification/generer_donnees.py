import json
import os
import random
import re
import sys
import time
from pathlib import Path

import requests

MODELE = os.environ.get("MODELE_GEN", "qwen2.5:3b")
N_ART = int(os.environ.get("N_ART", "25"))
PAR_ART = 3
SORTIE = Path("data/processed/classif_train_v2.jsonl")
random.seed(7)

STYLE = ("Style attendu : des questions concrètes, souvent à la première personne ou sur une situation précise, "
         "par exemple « Mon ex-mari veut changer l'enfant d'école sans m'en parler, a-t-il le droit ? » ou "
         "« Ma tante a écrit ses dernières volontés sur une feuille, est-ce valable ? ». "
         "Évite les formulations abstraites du type « À qui incombe la décision de... ». Ne reprends pas ces exemples.")
STYLE_HS = ("Style attendu : des situations concrètes vécues au Maroc, par exemple « Mon propriétaire veut augmenter "
            "mon loyer de 30 %, est-ce légal ? », et non des définitions du type « Qu'est-ce que... ». "
            "Reste au Maroc : ne cite aucun autre pays. Ne reprends pas cet exemple.")

DOMAINES = ["le droit du travail (licenciement, salaire, congés)", "le bail d'habitation ou commercial",
            "le droit pénal (vol, infractions, peines)", "la création et la gestion d'une société",
            "la fiscalité et les impôts", "la circulation routière et le permis de conduire",
            "la propriété foncière et l'immatriculation", "le droit administratif et les marchés publics",
            "la nationalité marocaine et l'état civil", "la kafala (prise en charge d'un enfant abandonné)",
            "les assurances et les accidents", "la propriété intellectuelle", "le droit bancaire et le crédit"]


def etiquette(r):
    livre = (r.get("livre") or "").upper()
    titre = (r.get("titre") or "").upper()
    if "DISSOLUTION" in livre:
        return "divorce"
    if "TESTAMENT" in livre:
        return "testament"
    if "SUCCESSION" in livre:
        return "succession"
    if "REPRESENTATION" in livre or "CAPACIT" in livre:
        return "tutelle"
    if "MARIAGE" in livre:
        return "mariage"
    if "FILIATION" in titre:
        return "filiation"
    if "GARDE" in titre:
        return "garde"
    if "PENSION" in titre:
        return "pension"
    return None


def demander(prompt):
    r = requests.post("http://localhost:11434/api/chat", json={
        "model": MODELE, "stream": False, "messages": [{"role": "user", "content": prompt}],
        "options": {"temperature": 0.8, "num_predict": 260, "num_ctx": 4096}}, timeout=600)
    r.raise_for_status()
    out = []
    for l in r.json()["message"]["content"].splitlines():
        l = re.sub(r"^[\s\-\*\u2022\d\.\)]+", "", l).strip()
        if len(l) >= 20 and not re.search(r"\barticle\b|\bart\.", l, re.I):
            out.append(l)
    return out


arts = [json.loads(l) for l in Path("data/processed/code_famille_articles.jsonl").read_text(encoding="utf-8").splitlines()]
par_label = {}
for a in arts:
    e = etiquette(a)
    if e and len(a["texte"]) > 80:
        par_label.setdefault(e, []).append(a)

print("Articles par etiquette (disponibles) :")
for e, l in sorted(par_label.items()):
    print(f"  {e:12} {len(l):3} articles")
if "--apercu" in sys.argv:
    sys.exit()

taches = []
for e, l in par_label.items():
    for a in random.sample(l, min(N_ART, len(l))):
        p = (f"Voici un extrait de la loi marocaine sur la famille.\n\n{a['texte'][:1800]}\n\n"
             f"Écris {PAR_ART} questions différentes qu'un juriste ou un justiciable pourrait poser et dont la réponse "
             "se trouve dans cet extrait. Règles : français courant ; situations concrètes ou questions directes ; "
             "ne cite jamais de numéro d'article ni le mot « article » ; ne recopie pas les phrases du texte. "
             "Une question par ligne, sans numérotation, sans commentaire. " + STYLE)
        taches.append((f"art:{a['numero']}", e, p))
for d in DOMAINES:
    for i in (1, 2):
        p = (f"Écris 12 questions différentes qu'un juriste ou un justiciable marocain pourrait poser sur {d}. "
             "Elles ne doivent concerner ni le mariage, ni le divorce, ni la garde des enfants, ni la pension "
             "alimentaire, ni la filiation, ni la tutelle, ni le testament, ni la succession. "
             "Français courant, une question par ligne, sans numérotation, sans commentaire. " + STYLE_HS)
        taches.append((f"hors:{d}:{i}", "hors_sujet", p))

deja = set()
if SORTIE.exists():
    deja = {json.loads(l)["source"] for l in SORTIE.read_text(encoding="utf-8").splitlines() if l.strip()}
a_faire = [t for t in taches if t[0] not in deja]
print(f"\n{len(deja)} sources deja faites, {len(a_faire)} a faire (modele {MODELE})", flush=True)

with SORTIE.open("a", encoding="utf-8") as f:
    for i, (src, e, p) in enumerate(a_faire, 1):
        t0 = time.time()
        qs = demander(p)
        for q in qs:
            f.write(json.dumps({"texte": q, "etiquette": e, "source": src}, ensure_ascii=False) + "\n")
        f.flush()
        print(f"[{i}/{len(a_faire)}] {e:11} {src[:40]:40} {len(qs)} questions, {time.time() - t0:.0f} s", flush=True)

lignes = [json.loads(l) for l in SORTIE.read_text(encoding="utf-8").splitlines() if l.strip()]
print("\nExemples :")
for r in random.sample(lignes, min(12, len(lignes))):
    print(f"  [{r['etiquette']}] {r['texte']}")
