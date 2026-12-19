# JusticeAI

![tests](https://github.com/amal-72/justiceai/actions/workflows/tests.yml/badge.svg)

Assistant de recherche dans le **Code de la famille marocain** (loi 70-03, version consolidée du 4 février 2016) pour avocats et juristes. Il retrouve les articles pertinents, rédige une réponse à partir de ces seuls articles, cite ses sources et refuse les questions hors du Code. Outil d'aide à la recherche : il ne remplace pas la vérification dans les textes officiels.

## Architecture

- **Corpus** : 400 articles extraits du PDF Adala, indexés dans Qdrant.
- **Recherche** : hybride (vectorielle e5 + BM25) puis reranker bge-reranker-v2-m3.
- **Génération** : Qwen 2.5 7B en local via Ollama.
- **Agents (LangGraph)** : compréhension (classificateur de thème, refus direct des hors-sujet), recherche, réponse.
- **API** : FastAPI (`/classer`, `/repondre`, `/metrics`).
- **Suivi** : MLflow (expériences, Model Registry), Prometheus et Grafana (métriques du service, sans texte de question).
- **Tests** : pytest et Pandera, lancés par GitHub Actions.
- **Interface** : Streamlit (assistant et tableau de bord).

## Résultats

Classificateur de thèmes (58 questions de test, 664 questions d'entraînement) :

| Modèle | Accuracy | F1 macro |
|---|---|---|
| e5 + régression logistique (retenu) | 0,897 | 0,908 |
| CamemBERT (10 époques) | 0,879 | 0,891 |
| TF-IDF + SVM | 0,793 | 0,817 |

Recherche (19 questions annotées) : l'hybride avec reranker donne un MRR de 0,829 (0,657 sans reranker). Réponses du lot à 5 articles, notées à la main par un seul évaluateur : 5 correctes, 10 incomplètes, 4 fausses.

Limites : jeux de test petits, réglages choisis sur les mêmes 19 questions, erreurs de lecture du modèle 7B (par exemple exception présentée comme règle).

## Lancer le projet

```powershell
cd justiceai
.\.venv\Scripts\Activate.ps1
. .\demarrer.ps1
streamlit run app\streamlit_app.py
uvicorn api.main:app --port 8000
docker compose -f docker-compose.yml -f docker-compose.monitoring.yml up -d
python -m pytest tests -q
```

## Données et modèle
Le classificateur et les données d'entraînement volumineuses sont versionnés avec DVC (stockage local, dossier justiceai_dvc_stockage à côté du projet). dvc pull les restaure sur la machine d'origine. Le classificateur peut être régénéré avec python classification\finaliser_classif.py.

