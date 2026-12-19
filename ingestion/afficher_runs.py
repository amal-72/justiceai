import mlflow
mlflow.set_tracking_uri("sqlite:///mlflow.db")
for exp in ("classificateur_themes", "rag_configurations"):
    df = mlflow.search_runs(experiment_names=[exp])
    cols = ["tags.mlflow.runName"] + [c for c in df.columns if c.startswith("metrics.") and c != "metrics.citations_moyennes"]
    df = df[cols].rename(columns=lambda c: c.replace("metrics.", "").replace("tags.mlflow.runName", "run"))
    print("\n=== " + exp + " ===")
    print(df.round(3).to_string(index=False))
