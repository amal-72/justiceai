import json
import re
import unicodedata
from pathlib import Path

import pandas as pd
import pandera.pandas as pa
import pytest

RACINE = Path(__file__).resolve().parent.parent
THEMES = {"divorce", "filiation", "garde", "hors_sujet", "mariage", "pension",
          "testament", "succession", "tutelle", "testament_succession"}


def lire(chemin):
    f = RACINE / chemin
    return [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]


def norm(s):
    s = unicodedata.normalize("NFKD", s.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9 ]", "", s).strip()


@pytest.fixture(scope="module")
def articles():
    return lire("data/processed/code_famille_articles.jsonl")


def test_corpus_400_articles(articles):
    assert len(articles) == 400


def test_numeros_sans_trou_ni_doublon(articles):
    nums = sorted(a["numero"] for a in articles)
    assert nums == list(range(1, 401))


def test_schema_articles(articles):
    schema = pa.DataFrameSchema({
        "numero": pa.Column(int, pa.Check.in_range(1, 400), unique=True),
        "texte": pa.Column(str, pa.Check(lambda s: s.str.len() > 10)),
    }, strict=False)
    schema.validate(pd.DataFrame(articles))


def test_article_19_dix_huit_ans(articles):
    a19 = next(a for a in articles if a["numero"] == 19)
    assert "dix-huit ans" in a19["texte"]


@pytest.mark.parametrize("chemin", ["data/eval/questions.jsonl", "data/eval/questions2.jsonl"])
def test_fichiers_questions(chemin):
    rows = lire(chemin)
    ids = [r["id"] for r in rows]
    assert len(ids) == len(set(ids))
    for r in rows:
        assert len(r["question"].strip()) > 10
        assert "articles" in r and "sous_theme" in r


def test_etiquettes_classificateur():
    for chemin in ("data/processed/classif_train_propre.jsonl", "data/eval/classif_test.jsonl"):
        for r in lire(chemin):
            assert r["etiquette"] in THEMES, (chemin, r["etiquette"])


def test_pas_de_fuite_entre_entrainement_et_test():
    test = {norm(r["texte"]) for r in lire("data/eval/classif_test.jsonl")}
    train = {norm(r["texte"]) for r in lire("data/processed/classif_train_propre.jsonl")}
    assert not (test & train)
