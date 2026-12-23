from fractions import Fraction as F


class Refus(Exception):
    """Cas que les articles lus ne permettent pas de traiter."""


ORDRE = [("epoux", "Époux"), ("epouse", "Épouse"), ("mere", "Mère"), ("pere", "Père"),
         ("filles", "Filles"), ("fils", "Fils"), ("freres", "Frères germains"), ("soeurs", "Sœurs germaines")]


def formater(f):
    return f"{f.numerator}/{f.denominator}" if f.denominator != 1 else "1"


def calculer(epoux=False, epouses=0, pere=False, mere=False, fils=0, filles=0, freres=0, soeurs=0):
    if epoux and epouses:
        raise Refus("Choisissez un époux ou des épouses, pas les deux.")
    if not (epoux or epouses or pere or mere or fils or filles or freres or soeurs):
        raise Refus("Aucun héritier saisi.")
    enfants = fils + filles > 0
    fratrie = freres + soeurs
    parts, arts, nb, notes = {}, {}, {}, {}

    def poser(cle, part, art, n=1):
        parts[cle] = parts.get(cle, F(0)) + part
        arts.setdefault(cle, set()).update(art)
        nb[cle] = n

    if epoux:
        poser("epoux", F(1, 4) if enfants else F(1, 2), [343, 359] if enfants else [342])
    if epouses:
        poser("epouse", F(1, 8) if enfants else F(1, 4), [344, 359] if enfants else [343], epouses)
        if epouses > 1:
            notes["epouse"] = ("Partage égal entre les épouses : hypothèse non écrite dans les articles 343 "
                               "et 344, à valider.")
    if mere:
        if enfants:
            poser("mere", F(1, 6), [347])
        elif fratrie >= 2:
            poser("mere", F(1, 6), [346, 359])
        else:
            poser("mere", F(1, 3), [346])
    if pere and enfants:
        poser("pere", F(1, 6), [347])
    if filles and not fils:
        poser("filles", F(1, 2) if filles == 1 else F(2, 3), [342] if filles == 1 else [345], filles)
    if soeurs and not (freres or filles or fils or pere):
        poser("soeurs", F(1, 2) if soeurs == 1 else F(2, 3), [342] if soeurs == 1 else [345], soeurs)

    total = sum(parts.values(), F(0))
    if total > 1:
        raise Refus(f"Les parts de Fardh totalisent {formater(total)}, soit plus que la succession. Il faudrait "
                    "une règle de réduction proportionnelle, absente des articles lus. Cas non traité.")
    reste = 1 - total
    if reste > 0:
        if fils:
            poids = 2 * fils + filles
            poser("fils", reste * 2 * fils / poids, [349, 351], fils)
            if filles:
                poser("filles", reste * filles / poids, [349, 351], filles)
        elif pere:
            poser("pere", reste, [349, 353] if filles else [349])
        elif freres or (soeurs and filles):
            poids = 2 * freres + soeurs
            if freres:
                poser("freres", reste * 2 * freres / poids, [349, 350, 351] if soeurs else [349, 350], freres)
            if soeurs:
                poser("soeurs", reste * soeurs / poids, [351] if freres else [352], soeurs)
        else:
            if "epoux" in parts or "epouse" in parts:
                raise Refus("Un reste est à répartir et un conjoint est présent : l'article 349 ne dit pas si le "
                            "conjoint en bénéficie. Cas non traité.")
            if total == 0:
                raise Refus("Aucun héritier ne peut recevoir la succession dans les cas codés.")
            for cle in list(parts):
                parts[cle] = parts[cle] / total
                arts[cle].add(349)
                notes[cle] = ("Le reste est redistribué aux héritiers à Fardh, proportionnellement à leurs parts "
                              "(art. 349, dernière phrase).")
    for cle, n in (("freres", freres), ("soeurs", soeurs)):
        if n and cle not in parts:
            evinces = bool(pere or fils)
            poser(cle, F(0), [358] if evinces else [349], n)
            notes[cle] = ("Évincés par le père ou par un fils (art. 358)." if evinces
                          else "Aucun reste après les parts de Fardh.")
    assert sum(parts.values(), F(0)) == 1
    out = []
    for cle, nom in ORDRE:
        if cle in parts:
            n = nb.get(cle, 1)
            out.append({"heritier": nom, "nombre": n, "part": parts[cle], "par_personne": parts[cle] / n,
                        "articles": sorted(arts[cle]), "note": notes.get(cle, "")})
    return out
