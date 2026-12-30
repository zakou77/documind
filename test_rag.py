import unittest

from rag import fusion, verifier


class Controle(unittest.TestCase):
    def setUp(self):
        self.p = {"page": 1, "texte": "Le document est conservé pendant 30 jours."}
        self.s = {"page": 2, "texte": "Autre extrait"}

    def test_preuve(self):
        for reponse, citation, valide in [
            ("30 jours", "pendant 30 jours", True),
            ("60 jours", "pendant 30 jours", False),
            ("six mois", "six mois", False),
            ("panne de réseau", "Le document est conservé", False),
        ]:
            obj = {"reponse": reponse, "citation": citation}
            self.assertEqual(bool(verifier(obj, [self.p])), valide)

    def test_fusion(self):
        resultats = fusion([self.s, self.p], [self.p])
        self.assertEqual([p["page"] for p in resultats], [1, 2])
