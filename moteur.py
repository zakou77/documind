"""Étape 1 — Retrouver les passages qui partagent des mots avec la question."""

from io import BytesIO
from pathlib import Path

from pypdf import PdfReader
from sklearn.feature_extraction.text import TfidfVectorizer

GUIDE = Path(__file__).with_name("guide.pdf")
MOTS_VIDES = [
    "au",
    "aux",
    "avec",
    "ce",
    "ces",
    "cette",
    "combien",
    "dans",
    "de",
    "des",
    "du",
    "elle",
    "elles",
    "en",
    "est",
    "et",
    "il",
    "ils",
    "je",
    "la",
    "le",
    "les",
    "leur",
    "ma",
    "me",
    "mes",
    "mon",
    "on",
    "ou",
    "par",
    "pendant",
    "peut",
    "pour",
    "quel",
    "quelle",
    "quels",
    "quelles",
    "que",
    "qui",
    "sa",
    "se",
    "ses",
    "sont",
    "sur",
    "temps",
    "un",
    "une",
    "puis",
    "comment",
    "dois",
    "faut",
    "ai",
    "nous",
]


def decouper(pdf):
    """Garder la page de chaque extrait. Les fenêtres se chevauchent de 20 mots."""
    lecteur = PdfReader(BytesIO(pdf))
    if lecteur.is_encrypted:
        raise ValueError("Le PDF est protégé par un mot de passe.")
    if len(lecteur.pages) > 80:
        raise ValueError("Choisis un document de 80 pages maximum.")
    passages = []
    for numero, page in enumerate(lecteur.pages, start=1):
        texte = (page.extract_text() or "").strip()
        mots = texte.split()
        for debut in range(0, len(mots), 100):
            extrait = " ".join(mots[debut : debut + 120])
            passage = {"page": numero, "texte": extrait}
            if numero == 1 and debut == 0:
                passage["entete"] = texte.splitlines()[0].strip()
            passages.append(passage)
            if debut + 120 >= len(mots):
                break
    if not passages:
        raise ValueError("Aucun texte extrait. Les scans nécessitent une étape OCR.")
    return passages


def chercher(passages, question, k=3):
    # 1. Un vecteur par passage. Les mots rares dans le corpus pèsent plus lourd.
    vectoriseur = TfidfVectorizer(strip_accents="unicode", stop_words=MOTS_VIDES)
    matrice = vectoriseur.fit_transform([p["texte"] for p in passages])
    # 2. La question doit utiliser exactement le même vocabulaire.
    requete = vectoriseur.transform([question])
    # 3. Les vecteurs sont normalisés. Le produit scalaire donne le cosinus.
    scores = (matrice @ requete.T).toarray().ravel()
    ordre = (-scores).argsort(kind="stable")
    return [
        dict(passages[i], score=round(float(scores[i]), 4))
        for i in ordre[:k]
        if scores[i] > 0
    ]


if __name__ == "__main__":
    pages = decouper(GUIDE.read_bytes())
    while question := input("Question (Entrée pour quitter) > ").strip():
        resultats = chercher(pages, question)
        if not resultats:
            print("Aucun mot significatif en commun.")
        for r in resultats:
            print(f"Page {r['page']} | {r['score']} | {r['texte']}")
