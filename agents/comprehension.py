import joblib
from sentence_transformers import SentenceTransformer

SEUIL_REFUS = 0.5


class Comprehension:
    def __init__(self):
        d = joblib.load("classification/classifieur_e5.joblib")
        self.modele = d["modele"]
        self.enc = SentenceTransformer(d["encodeur"])

    def analyser(self, question):
        v = self.enc.encode(["query: " + question], normalize_embeddings=True, show_progress_bar=False)
        p = self.modele.predict_proba(v)[0]
        i = int(p.argmax())
        theme, conf = str(self.modele.classes_[i]), float(p[i])
        refus = theme == "hors_sujet" and conf >= SEUIL_REFUS
        return {"theme": theme, "confiance": conf, "refus_direct": refus}


if __name__ == "__main__":
    c = Comprehension()
    for q in ["La mère qui se remarie perd-elle la garde de ses enfants ?",
              "Quelle procédure suivre pour un divorce par consentement mutuel ?",
              "Mon employeur m'a licencié sans préavis, quels sont mes droits ?",
              "Comment créer une SARL au Maroc ?",
              "Qui hérite si mon père meurt sans testament ?"]:
        r = c.analyser(q)
        print(f"{r['theme']:22} {r['confiance']:4.0%} refus={r['refus_direct']!s:5} | {q}")
