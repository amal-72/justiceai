import pandas as pd
from pathlib import Path

RAW, OUT = Path("data/raw/datagovma"), Path("data/processed")
OUT.mkdir(parents=True, exist_ok=True)
NOMS = ["refere", "ordonnances_requete", "injonction_payer", "ordonnances_diverses", "litiges_travail",
        "accidents_travail", "immobilier_ordinaire", "immobilier_immatricule", "commercial_20000",
        "baux", "civil_divers", "resp_delictuelle", "civil_proximite", "etat_civil", "nafaqa",
        "divorce_talaq", "tatliq", "mariage", "autres_famille", "autres_civil", "total_civil"]
TOTAL = "\u0627\u0644\u0645\u062c\u0645\u0648\u0639"  # "المجموع"


def clean(s):
    return " ".join(str(s).split())


def libelle(row):
    return next((clean(x) for x in row if isinstance(x, str)), "")


# ---- fichier 1 : tableau national
d1 = pd.read_excel(RAW / "activite_generale_tpi.xlsx", header=None)
print("== activite_generale_tpi : titres (lignes 0-5) ==")
for i in range(6):
    for v in d1.iloc[i]:
        if pd.notna(v):
            print(f"  ligne {i}: {ascii(clean(v))}")
print("== libelles des lignes 8 a 12 ==")
rows = []
for i in range(8, 13):
    lab = libelle(d1.iloc[i])
    print(f"  ligne {i}: {ascii(lab)}")
    vals = pd.to_numeric(d1.iloc[i, 1:22], errors="coerce").tolist()
    rows.append({"ligne": i, "libelle_ar": lab, **dict(zip(NOMS, vals))})
pd.DataFrame(rows).to_csv(OUT / "activite_tpi_nationale.csv", index=False, encoding="utf-8-sig")

# ---- fichier 2 : par tribunal
d2 = pd.read_excel(RAW / "affaires_civiles_jugees_2022.xlsx", header=None)
print("\n== affaires_civiles_jugees_2022 : titre ==")
for v in d2.iloc[0]:
    if pd.notna(v):
        print("  ", ascii(clean(v)))
lignes = []
for i in range(2, len(d2)):
    lab = d2.iat[i, 0]
    if not isinstance(lab, str) or not lab.strip():
        continue
    vals = pd.to_numeric(d2.iloc[i, 1:22], errors="coerce").tolist()
    lignes.append({"tribunal_ar": clean(lab), **dict(zip(NOMS, vals))})
df2 = pd.DataFrame(lignes)
df2.to_csv(OUT / "affaires_civiles_2022_par_tribunal.csv", index=False, encoding="utf-8-sig")
print("\nlignes tribunal :", len(df2))
print("lignes contenant 'total' :", [ascii(t) for t in df2.tribunal_ar if TOTAL in t])
print("6 dernieres lignes :", [ascii(t)[:70] for t in df2.tribunal_ar.tail(6)])
print("valeurs non vides par colonne famille :")
print(df2[["etat_civil", "nafaqa", "divorce_talaq", "tatliq", "mariage", "autres_famille"]].notna().sum().to_string())
print("\nCSV ecrits dans data/processed/")
