import unittest

from aide import rechercher
from moteur import GUIDE, decouper


class RechercheTest(unittest.TestCase):
    def setUp(self):
        self.cv = [
            {
                "page": 1,
                "entete": "INÈS DUPONT",
                "texte": "INÈS DUPONT Formation Compétences Expérience Stagiaire Python 01 00 00 00 00",
            }
        ]

    def test_nom(self):
        rep = rechercher(self.cv, "quel est le nom de cette personne")
        self.assertEqual(rep["reponse"], "INÈS DUPONT")
        self.assertEqual(rep["resultats"][0]["page"], 1)

    def test_pas_de_nom_invente(self):
        pages = decouper(GUIDE.read_bytes())
        self.assertNotIn(
            "reponse", rechercher(pages, "Quel est le nom de cette personne ?")
        )
        self.assertNotIn(
            "reponse", rechercher(self.cv, "Quel est le nom de l’entreprise ?")
        )

    def test_variantes(self):
        for question in [
            "mes stages",
            "mes expériences",
            "mes compétances",
            "téléphone",
        ]:
            self.assertTrue(rechercher(self.cv, question)["resultats"], question)

    def test_hors_sujet(self):
        r = rechercher(self.cv, "Quel est le prix du café ?")
        self.assertFalse(r["resultats"])
        self.assertTrue(r["suggestions"])


if __name__ == "__main__":
    unittest.main()
