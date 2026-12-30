"""Comparer le classement des passages, indépendamment de la rédaction."""

from aide import rechercher
from evaluer import CAS
from moteur import GUIDE, chercher, decouper
from rag import classer, fusion

if __name__ == "__main__":
    pages = decouper(GUIDE.read_bytes())
    exemples = CAS + [
        ("Puis-je garder le matériel emprunté trois semaines ?", 3),
        ("Que faut-il fournir pour récupérer un répertoire effacé ?", 2),
        ("Mon invité veut se connecter à internet, que faire ?", 1),
        ("Quand puis-je venir faire réparer ma machine ?", 4),
    ]
    listes = classer(pages, [q for q, _ in exemples])
    print("Page attendue | TF-IDF | Règles | Qwen3 | Hybride | Question")
    points = [0, 0, 0, 0]
    for (q, page), vecteurs in zip(exemples, listes):
        methodes = [chercher(pages, q), rechercher(pages, q)["resultats"], vecteurs]
        methodes.append(fusion(vecteurs, methodes[1]))
        pred = [m[0]["page"] if m else None for m in methodes]
        print(page, *pred, q, sep=" | ")
        for i, p in enumerate(pred):
            points[i] += p == page
    print("Bonnes premières pages sur", len(exemples), ":", points)
