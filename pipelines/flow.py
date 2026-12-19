import subprocess
import sys

from prefect import flow, task


@task(retries=1)
def lancer(nom, *cmd):
    r = subprocess.run([sys.executable, *cmd], capture_output=True, text=True)
    print(r.stdout[-600:])
    if r.returncode != 0:
        raise RuntimeError(f"{nom} a echoue :\n{r.stderr[-800:]}")
    return nom


@flow(name="justiceai-pipeline", log_prints=True)
def pipeline():
    t = lancer("tests", "-m", "pytest", "tests", "-q")
    n = lancer("nettoyage donnees classificateur", "classification/nettoyer_donnees.py", wait_for=[t])
    c = lancer("suivi MLflow classificateurs", "classification/suivi_mlflow.py", wait_for=[n])
    lancer("suivi MLflow RAG", "rag/suivi_mlflow_rag.py", wait_for=[c])


if __name__ == "__main__":
    pipeline()
