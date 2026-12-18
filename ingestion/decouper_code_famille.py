import json
import re
from collections import Counter
from pathlib import Path

import pymupdf

PDF = Path("data/raw/adala/code_famille.pdf")
OUT = Path("data/processed/code_famille_articles.jsonl")
OUT.parent.mkdir(parents=True, exist_ok=True)

# ---------- 1. Lecture avec les tailles de police ----------
doc = pymupdf.open(PDF)
pages_spans, tailles = [], Counter()
for page in doc:
    lignes = []
    for b in page.get_text("dict")["blocks"]:
        if b["type"] != 0:
            continue
        for l in b["lines"]:
            spans = [(s["text"], s["size"], s["flags"]) for s in l["spans"] if s["text"].strip()]
            if spans:
                lignes.append(spans)
                for t, sz, _ in spans:
                    tailles[round(sz, 1)] += len(t)
    pages_spans.append(lignes)

corps = tailles.most_common(1)[0][0]
print("tailles de police (taille: nb caractères):", tailles.most_common(6))
print("taille du corps de texte retenue:", corps)

# Notes de bas de page = Times New Roman taille 12 ; texte des articles = taille 14
SEUIL = 12.5

pages = []
for lignes in pages_spans:
    propres = []
    for spans in lignes:
        txt = "".join(t for t, sz, fl in spans if sz >= SEUIL and not (fl & 1))
        propres.append(txt.strip())
    pages.append(propres)

# ---------- 2. En-têtes et pieds de page ----------
compte = Counter(l for lignes in pages for l in set(lignes) if l)
repetees = {l for l, n in compte.items() if n > len(pages) * 0.3}
num_page = re.compile(r"^-?\s*\d{1,3}\s*-?$")

# ---------- 3. Découpage ----------
ORD = (r"(premier|première|préliminaire|deuxième|second|seconde|troisième|quatrième|cinquième|"
       r"sixième|septième|huitième|neuvième|dixième|onzième|douzième|[IVXLC]+|\d+)")
RE_ART = re.compile(r"^Article\s+(premier|\d+)\s*$", re.I)
RE_STRUCT = re.compile(rf"^(Livre|Titre|Chapitre|Section)\s+{ORD}\b(.*)$", re.I)
NIVEAUX = ["livre", "titre", "chapitre", "section"]

courant = {n: None for n in NIVEAUX}
articles, art, attend = [], None, None
precedent = 0

for p, lignes in enumerate(pages, start=1):
    for l in lignes:
        if not l or l in repetees or num_page.match(l):
            continue

        m = RE_ART.match(l)
        if m:
            if art:
                articles.append(art)
            chiffres = m.group(1)
            if chiffres.lower() == "premier":
                n = 1
            else:
                n = int(chiffres)
                attendu = precedent + 1
                # appel de note collé au numéro (ex. "15" + "3" -> "153")
                if n != attendu and chiffres.startswith(str(attendu)):
                    n = attendu
            precedent = n
            art = {"numero": n, **courant, "page": p, "lignes": []}
            attend = None
            continue

        s = RE_STRUCT.match(l)
        if s:
            if art:
                articles.append(art)
                art = None
            niv = s.group(1).lower()
            courant[niv] = l
            for bas in NIVEAUX[NIVEAUX.index(niv) + 1:]:
                courant[bas] = None
            attend = [niv, 3]  # le titre peut continuer sur les lignes suivantes
            continue

        # suite du titre d'un livre/titre/chapitre (lignes en majuscules)
        if attend and art is None and attend[1] > 0 and l.isupper():
            courant[attend[0]] += " " + l
            attend[1] -= 1
            continue
        attend = None

        if art is not None:
            art["lignes"].append(l)

if art:
    articles.append(art)

# ---------- 4. Enregistrements ----------
records = []
for a in articles:
    texte = re.sub(r"\s+", " ", " ".join(a.pop("lignes"))).strip()
    records.append({
        "id": f"CF-{a['numero']}",
        "code": "Code de la famille (loi 70-03)",
        "version_consolidee": "2016-02-04",
        "statut": "en vigueur (a verifier)",
        "source_pdf": PDF.name,
        "texte": texte,
        **a,
    })

with OUT.open("w", encoding="utf-8") as f:
    for r in records:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")

# ---------- 5. Contrôles ----------
numeros = [r["numero"] for r in records]
manquants = sorted(set(range(1, max(numeros) + 1)) - set(numeros))
doublons = [n for n, c in Counter(numeros).items() if c > 1]
vides = [r["numero"] for r in records if len(r["texte"]) < 20]
RE_NOTE = re.compile(r"B\.?O\.?\s*n°|Bulletin officiel", re.I)
notes = [r for r in records if RE_NOTE.search(r["texte"])]

print(f"\n{len(records)} articles écrits dans {OUT}")
print("manquants :", manquants)
print("doublons  :", doublons)
print("textes très courts :", vides)
print("articles avec notes B.O. restantes :", [r["numero"] for r in notes])
for r in notes[:3]:
    mm = RE_NOTE.search(r["texte"])
    print(f"  CF-{r['numero']}: ...{r['texte'][max(0, mm.start()-120):mm.end()+80]}...")

for n in (1, 15, 78):
    for r in records:
        if r["numero"] == n:
            print(f"\n--- Article {n} | {r['livre']} | {r['titre']} | {r['chapitre']}")
            print(r["texte"][:300])