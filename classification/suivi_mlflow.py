import json
from pathlib import Path

import mlflow
import mlflow.sklearn
from sentence_transformers import SentenceTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.pipeline import make_pipeline, make_union
from sklearn.svm import LinearSVC

mlflow.set_tracking_uri("sqlite:///mlflow.db")
mlflow.set_experiment("classificateur_themes")


def lire(chemin):
    out = []
    for l in Path(chemin).read_text(encoding="utf-8").splitlines():
        if l.strip():
            r = json.loads(l)
            if r["etiquette"] in ("testament", "succession"):
                r["etiquette"] = "testament_succession"
            out.append(r)
    return out


def enregistrer(nom, params, acc, f1, err, modele=None, tags=None):
    with mlflow.start_run(run_name=nom) as run:
        mlflow.log_params(params)
        mlflow.log_metrics({"accuracy": acc, "f1_macro": f1, "erreurs_sur_58": err})
        if tags:
            mlflow.set_tags(tags)
        if modele is not None:
            try:
                mlflow.sklearn.log_model(modele, name="modele")
            except TypeError:
                mlflow.sklearn.log_model(modele, artifact_path="modele")
        print(f"{nom:28} accuracy {acc:.3f} | F1 macro {f1:.3f} | erreurs {err}")
        return run.info.run_id


train, test = lire("data/processed/classif_train_propre.jsonl"), lire("data/eval/classif_test.jsonl")
Xtr, ytr = [r["texte"] for r in train], [r["etiquette"] for r in train]
Xte, yte = [r["texte"] for r in test], [r["etiquette"] for r in test]
base = {"donnees": "classif_train_propre.jsonl", "n_train": len(Xtr), "n_test": len(Xte), "classes": 8}
mesure = lambda p: (accuracy_score(yte, p), f1_score(yte, p, average="macro"), sum(a != b for a, b in zip(yte, p)))

svm = make_pipeline(
    make_union(TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=2),
               TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True, min_df=2)),
    LinearSVC(C=1.0, class_weight="balanced")).fit(Xtr, ytr)
enregistrer("TF-IDF + SVM", {**base, "modele": "LinearSVC C=1"}, *mesure(svm.predict(Xte)),
            tags={"source": "reentraine"})

enc = SentenceTransformer("intfloat/multilingual-e5-base")
emb = lambda L: enc.encode(["query: " + x for x in L], batch_size=32, normalize_embeddings=True, show_progress_bar=False)
lr = LogisticRegression(max_iter=3000, C=10, class_weight="balanced").fit(emb(Xtr), ytr)
id_e5 = enregistrer("e5 + regression logistique", {**base, "modele": "e5-base + LogisticRegression C=10"},
                    *mesure(lr.predict(emb(Xte))), modele=lr,
                    tags={"source": "reentraine", "note": "le registre contient la regression, e5 reste telecharge"})

enregistrer("CamemBERT (10 epoques)", {**base, "modele": "camembert-base", "epoques": 10, "lr": 4e-5},
            0.879, 0.891, 7, tags={"source": "reprise_manuelle", "note": "resultat du lancement du 19/12, non rejoue ici"})

try:
    v = mlflow.register_model(f"runs:/{id_e5}/modele", "classifieur_themes_e5")
    print(f"\nRegistry : classifieur_themes_e5, version {v.version}")
except Exception as e:
    print("\nEnregistrement au Registry impossible :", e)
