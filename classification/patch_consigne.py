from pathlib import Path

p = Path("classification/generer_donnees.py")
t = p.read_text(encoding="utf-8-sig")
if "STYLE_HS" in t:
    print("Déjà appliqué")
else:
    defs = '''
STYLE = ("Style attendu : des questions concrètes, souvent à la première personne ou sur une situation précise, "
         "par exemple « Mon ex-mari veut changer l'enfant d'école sans m'en parler, a-t-il le droit ? » ou "
         "« Ma tante a écrit ses dernières volontés sur une feuille, est-ce valable ? ». "
         "Évite les formulations abstraites du type « À qui incombe la décision de... ». Ne reprends pas ces exemples.")
STYLE_HS = ("Style attendu : des situations concrètes vécues au Maroc, par exemple « Mon propriétaire veut augmenter "
            "mon loyer de 30 %, est-ce légal ? », et non des définitions du type « Qu'est-ce que... ». "
            "Reste au Maroc : ne cite aucun autre pays. Ne reprends pas cet exemple.")
'''
    remplacements = [
        ("random.seed(7)\n", "random.seed(7)\n" + defs),
        ('"Une question par ligne, sans numérotation, sans commentaire.")',
         '"Une question par ligne, sans numérotation, sans commentaire. " + STYLE)'),
        ('"Français courant, une question par ligne, sans numérotation, sans commentaire.")',
         '"Français courant, une question par ligne, sans numérotation, sans commentaire. " + STYLE_HS)'),
        ("classif_train_brut.jsonl", "classif_train_v2.jsonl"),
    ]
    for ancien, nouveau in remplacements:
        n = t.count(ancien)
        print(f"{'OK ' if n == 1 else 'ATTENTION (' + str(n) + ' occurrences)'} : {ancien[:55]!r}")
        t = t.replace(ancien, nouveau, 1)
    p.write_text(t, encoding="utf-8")
