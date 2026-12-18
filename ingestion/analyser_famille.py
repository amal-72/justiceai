import pandas as pd
import plotly.graph_objects as go
from pathlib import Path

OUT = Path("data/processed")
FAM = {"etat_civil": "État civil", "nafaqa": "Pension alimentaire (nafaqa)",
       "divorce_talaq": "Divorce sous contrôle judiciaire (talaq)",
       "tatliq": "Divorce judiciaire (tatliq)", "mariage": "Mariage ordinaire",
       "autres_famille": "Autres affaires de famille"}
fam_cols = list(FAM)

# ---------- national 2022 ----------
nat = pd.read_csv(OUT / "activite_tpi_nationale.csv").set_index("ligne")
cols = [c for c in nat.columns if c not in ("libelle_ar", "total_civil")]
labels = {8: "enregistrees", 10: "jugees", 12: "restantes"}
print("== Controle : somme des colonnes = total ? ==")
for l, nom in labels.items():
    s, t = nat.loc[l, cols].sum(), nat.loc[l, "total_civil"]
    print(f"  {nom:13} somme={int(s):>9}  total={int(t):>9}  {'OK' if abs(s - t) < 1 else 'ECART'}")

tab = pd.DataFrame({nom: nat.loc[l, fam_cols] for l, nom in labels.items()})
tab["part_%_des_enregistrees"] = (tab["enregistrees"] / nat.loc[8, "total_civil"] * 100).round(1)
tab.index = [FAM[c] for c in tab.index]
print("\n== Affaires de famille, national 2022 ==")
print(tab.to_string())
tot = nat.loc[8, fam_cols].sum()
print(f"\nTotal famille : {int(tot)} = {tot / nat.loc[8, 'total_civil'] * 100:.1f} % des affaires civiles enregistrees")
print(f"Sans etat civil : {tot - nat.loc[8, 'etat_civil']:.0f} = "
      f"{(tot - nat.loc[8, 'etat_civil']) / nat.loc[8, 'total_civil'] * 100:.1f} %")

# ---------- par tribunal ----------
c = pd.read_csv(OUT / "affaires_civiles_2022_par_tribunal.csv")
nom = c["tribunal_ar"].str.strip()
est_total = nom.str.startswith("\u0645\u062c\u0645\u0648\u0639")
print("\nlignes de total detectees :", int(est_total.sum()))
ligne_total = c[est_total].iloc[-1]
corps = c[~est_total].copy()
print("total civil, ligne de total :", ligne_total["total_civil"],
      "| somme des tribunaux :", corps["total_civil"].sum(),
      "| national 'jugees' (fichier 1) :", nat.loc[10, "total_civil"])


def type_juridiction(n):
    n = n.strip()
    if n.startswith("\u0645\u0631\u0643\u0632"):
        return "centre_juge_resident"
    if "\u062c\u062a\u0645\u0627\u0639\u064a\u0629" in n:
        return "sociale"
    if "\u0632\u062c\u0631\u064a\u0629" in n:
        return "repressive"
    return "civile_ou_generale"


corps["type"] = corps["tribunal_ar"].map(type_juridiction)
corps["total_famille"] = corps[fam_cols].sum(axis=1, min_count=1)
corps["part_famille"] = (corps["total_famille"] / corps["total_civil"]).round(3)
corps.to_csv(OUT / "famille_2022_par_tribunal.csv", index=False, encoding="utf-8-sig")
print("\nlignes par type :")
print(corps["type"].value_counts().to_string())

gros = corps[(corps["total_civil"] >= 5000) & corps["total_famille"].notna()].sort_values("part_famille", ascending=False)
print("\nTribunaux (>= 5000 affaires) : part de la famille la plus ELEVEE")
print(gros[["tribunal_ar", "type", "total_civil", "total_famille", "part_famille"]].head(8).to_string(index=False))
print("\npart la plus BASSE")
print(gros[["tribunal_ar", "type", "total_civil", "total_famille", "part_famille"]].tail(5).to_string(index=False))

# ---------- graphique ----------
reg = nat.loc[8, fam_cols].astype(float)
fig = go.Figure(go.Bar(
    x=reg.values, y=[FAM[k] for k in fam_cols], orientation="h",
    text=[f"{v:,.0f} ({v / nat.loc[8, 'total_civil'] * 100:.1f} %)".replace(",", " ") for v in reg.values],
    textposition="outside"))
fig.update_layout(
    title="Affaires de famille enregistrées, tribunaux de première instance, 2022",
    xaxis_title="Nombre d'affaires enregistrées (part des affaires civiles)",
    yaxis=dict(autorange="reversed"), margin=dict(l=60, r=60, t=70, b=110), height=520)
fig.update_xaxes(range=[0, reg.max() * 1.3])
fig.add_annotation(
    text="Source : Data.gov.ma, Ministère de la Justice. Dossiers enregistrés : ni des personnes, ni des jugements prononcés.",
    xref="paper", yref="paper", x=0, y=-0.2, showarrow=False, font=dict(size=11))
fig.write_html(OUT / "graph_famille_2022.html")
print("\nGraphique : data/processed/graph_famille_2022.html")
