import pandas as pd
import plotly.graph_objects as go
from pathlib import Path

OUT = Path("data/processed")
FAM = {"etat_civil": "État civil", "nafaqa": "Pension alimentaire (nafaqa)",
       "divorce_talaq": "Divorce sous contrôle judiciaire (talaq)",
       "tatliq": "Divorce judiciaire (tatliq)", "mariage": "Mariage ordinaire",
       "autres_famille": "Autres affaires de famille"}
fam_cols = list(FAM)
CASA = "\u0627\u0644\u062f\u0627\u0631 \u0627\u0644\u0628\u064a\u0636\u0627\u0621"  # "الدار البيضاء"

t = pd.read_csv(OUT / "famille_2022_par_tribunal.csv")
t["juridiction"] = t["tribunal_ar"].str.strip()
est_casa = t["juridiction"].str.contains(CASA)
print("lignes Casablanca regroupees :", int(est_casa.sum()))
print(t.loc[est_casa, ["type", "total_civil"] + fam_cols].to_string())
t.loc[est_casa, "juridiction"] = "Casablanca (3 tribunaux regroupes)"

g = t.groupby("juridiction")[fam_cols + ["total_civil"]].sum(min_count=1)
g["total_famille"] = g[fam_cols].sum(axis=1, min_count=1)
g["part_famille"] = (g["total_famille"] / g["total_civil"]).round(3)
g.to_csv(OUT / "famille_2022_par_juridiction.csv", encoding="utf-8-sig")

print("\nCasablanca regroupee :")
print(g.loc["Casablanca (3 tribunaux regroupes)", ["total_famille", "total_civil", "part_famille"]].to_string())

gros = g[g["total_civil"] >= 5000].dropna(subset=["part_famille"])
print("\nPart de la famille la plus basse (>= 5000 affaires) :")
print(gros.sort_values("part_famille").head(6)[["total_famille", "total_civil", "part_famille"]].to_string())

top = g.dropna(subset=["total_famille"]).sort_values("total_famille", ascending=False).head(12)
print("\n12 premieres juridictions par volume de famille :")
print(top[["total_famille", "total_civil", "part_famille"]].to_string())

top = top.iloc[::-1]
ylabels = [f"{j} | {p * 100:.0f} %" for j, p in zip(top.index, top["part_famille"])]
fig = go.Figure()
for c in fam_cols:
    fig.add_bar(name=FAM[c], y=ylabels, x=top[c].fillna(0), orientation="h")
fig.update_layout(
    barmode="stack", height=720, margin=dict(l=330, r=40, t=80, b=130),
    title="Affaires de famille jugées en 2022, 12 premières juridictions par volume (part des affaires civiles du tribunal)",
    xaxis_title="Nombre d'affaires jugées", legend=dict(orientation="h", y=-0.15))
fig.add_annotation(
    text="Source : Data.gov.ma, Ministère de la Justice. Parts non comparables entre tribunaux de compétences différentes, "
         "et non rapportées à la population.",
    xref="paper", yref="paper", x=0, y=-0.28, showarrow=False, font=dict(size=11))
fig.write_html(OUT / "graph_juridictions_2022.html")
print("\nGraphique : data/processed/graph_juridictions_2022.html")
