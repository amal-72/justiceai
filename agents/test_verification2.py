import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verification import charger
from verification2 import verifier2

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
