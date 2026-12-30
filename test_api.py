"""Tests hors ligne avec le PDF fictif et des réponses Ollama simulées."""

import unittest
from unittest.mock import patch

import httpx

from app import app
from moteur import GUIDE, decouper
from rag import encoder, interroger


class TestApi(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.client = httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        )
        self.addAsyncCleanup(self.client.aclose)

    async def question(self, texte, mode="mots", pdf=b""):
        return await self.client.post(
            "/recherche", params={"question": texte, "mode": mode}, content=pdf
        )

    async def test_pages(self):
        self.assertEqual((await self.client.get("/health")).json()["status"], "ok")
        self.assertIn("DocuMind", (await self.client.get("/")).text)
        self.assertEqual(
            (await self.client.get("/guide.pdf")).content, GUIDE.read_bytes()
        )

    async def test_guide_et_envoi(self):
        for pdf in (b"", GUIDE.read_bytes()):
            rep = await self.question("sauvegardes", pdf=pdf)
            self.assertEqual(rep.status_code, 200)
            self.assertEqual(rep.json()["resultats"][0]["page"], 2)

    async def test_limites(self):
        self.assertEqual((await self.question(" ")).status_code, 400)
        self.assertEqual((await self.question("a" * 501)).status_code, 400)
        self.assertEqual((await self.question("abc", pdf=b"abc")).status_code, 400)
        self.assertEqual(
            (await self.question("abc", pdf=b"a" * 5000001)).status_code, 413
        )
        self.assertEqual((await self.question("abc", mode="autre")).status_code, 422)

    @patch("rag.ollama", side_effect=OSError("hors ligne"))
    async def test_repli_lexical(self, _):
        rep = (await self.question("sauvegardes", mode="ia")).json()
        self.assertIn("indisponible", rep["note"])
        self.assertEqual(rep["resultats"][0]["page"], 2)
        self.assertNotIn("reponse", rep)

    @patch("rag.ollama")
    async def test_chaine_rag(self, simulation):
        simulation.side_effect = [
            {"embeddings": [[0, 1], [1, 0], [0, 1], [0, 1]]},
            {"embeddings": [[1, 0]]},
            {
                "message": {
                    "content": '{"reponse":"30 jours","citation":"pendant 30 jours"}'
                }
            },
        ]
        rep = (await self.question("sauvegardes", mode="ia")).json()
        self.assertEqual((rep["reponse"], rep["page"]), ("30 jours", 2))
        self.assertIn(rep["citation"], rep["resultats"][0]["texte"])

    @patch("rag.ollama", return_value={"embeddings": []})
    async def test_reponse_incomplete(self, _):
        with self.assertRaises(ValueError):
            encoder(["exemple"])

    @patch(
        "rag.classer",
        return_value=[[{"page": 2, "texte": "Les sauvegardes durent 30 jours."}]],
    )
    @patch(
        "rag.generer",
        return_value={"citation": "pendant 50 jours", "reponse": "50 jours"},
    )
    async def test_refus_si_citation_absente(self, *_):
        reponse = interroger(decouper(GUIDE.read_bytes()), "sauvegardes", "ia")
        self.assertNotIn("reponse", reponse)
        self.assertIn("confirmer", reponse["note"])
