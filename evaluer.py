"""Écrire les questions et la page attendue AVANT de lancer les mesures."""

from moteur import GUIDE, chercher, decouper

CAS = [
    ("Combien de temps les sauvegardes sont-elles conservées ?", 2),
    ("Quel est le délai de rétention des archives ?", 2),
    ("Comment activer le Wi-Fi des visiteurs ?", 1),
    ("Comment réserver un ordinateur portable ?", 3),
    ("À quel étage est le guichet informatique ?", 4),
    ("Où obtenir du dépannage ?", 4),
]


def evaluer():
    passages = decouper(GUIDE.read_bytes())
    succes = 0
    for question, attendu in CAS:
        reponse = chercher(passages, question, k=1)
        page = reponse[0]["page"] if reponse else None
        succes += page == attendu
        print(f"{question}  →  page {page or '—'} (attendu {attendu})")
    print(f"Bonne page en première position : {succes}/{len(CAS)}")
    assert not chercher(passages, "Quel est le prix du café ?")


if __name__ == "__main__":
    evaluer()
