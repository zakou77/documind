from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse

from moteur import GUIDE, decouper
from rag import interroger

app = FastAPI(title="DocuMind", version="1.0.0", docs_url=None, redoc_url=None)


@app.get("/health")
def health():
    """Disponibilité de l’API, indépendante des modèles facultatifs."""
    return {"status": "ok"}


@app.get("/")
def accueil():
    return FileResponse(GUIDE.with_name("index.html"))


@app.get("/guide.pdf")
def guide():
    return FileResponse(GUIDE)


@app.post("/recherche")
async def recherche(
    request: Request,
    question: str,
    mode: Literal["ia", "vecteurs", "mots", "hybride"] = "ia",
):
    if not 1 <= len(question.strip()) <= 500:
        raise HTTPException(400, "Écris une question de 1 à 500 caractères.")
    contenu = bytearray()
    async for bloc in request.stream():
        contenu.extend(bloc)
        if len(contenu) > 5_000_000:
            raise HTTPException(413, "Choisis un PDF de moins de 5 Mo.")
    if contenu and b"%PDF-" not in contenu[:1024]:
        raise HTTPException(400, "Un fichier PDF est attendu.")
    try:
        passages = await run_in_threadpool(
            decouper, bytes(contenu) or GUIDE.read_bytes()
        )

    except ValueError as erreur:
        raise HTTPException(400, str(erreur)) from erreur
    except Exception as erreur:
        raise HTTPException(
            400, "Lecture impossible. Essaie un PDF texte valide."
        ) from erreur
    rep = await run_in_threadpool(interroger, passages, question, mode)
    return {"passages": len(passages), **rep}
