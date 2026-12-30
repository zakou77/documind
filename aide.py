"""Recherche assistée, sans appel externe. Les extraits restent inchangés."""

import re
from collections import Counter
from difflib import get_close_matches

from sklearn.feature_extraction.text import TfidfVectorizer

from moteur import MOTS_VIDES, chercher

# Pistes de recherche, pas des équivalences garanties.
GROUPES = [
    "sauvegarde sauvegardes archive archives sauvegarder backup retention",
    "assistance depannage panne support",
    "ordinateur ordinateurs portable pc laptop",
    "wifi reseau connexion",
    "formation etudes diplome diplomes cursus universite licence master",
    "stage stages stagiaire experience experiences emploi emplois",
    "parcours formation experience",
    "langage langages programmation",
    "competences techniques savoir outils technologies capacites",
    "loisirs passions interet hobbies",
    "contact coordonnees telephone tel mail email courriel adresse",
]
IGNORER = MOTS_VIDES + [
    "son",
    "sa",
    "ses",
    "moi",
    "tu",
    "vous",
    "ton",
    "tes",
    "toi",
    "me",
    "cet",
    "cette",
    "pdf",
    "document",
    "donne",
    "dit",
    "fais",
    "peux",
    "personne",
    "candidat",
    "il",
    "y",
    "a",
    "t",
    "ceux",
    "celui",
]
analyser = TfidfVectorizer(strip_accents="unicode", stop_words=IGNORER).build_analyzer()


def suggerer(passages):
    mots = Counter()
    for p in passages:
        mots.update(
            m.lower()
            for m in p["texte"].split()
            if m.isalpha() and len(m) >= 5 and analyser(m)
        )
    return [m for m, _ in mots.most_common(6)]


def nom_probable(passages):
    """Limiter cette heuristique aux CV avec une première ligne ressemblant à un nom."""
    titre = passages[0].get("entete", "")
    vocabulaire = set(analyser(" ".join(p["texte"] for p in passages[:12])))
    rubriques = {
        "formation",
        "competences",
        "experience",
        "experiences",
        "langues",
        "parcours",
    }
    if len(rubriques & vocabulaire) < 2:
        return None
    titre = re.sub(
        r"^(?:nom(?: complet)?|cv)\s*[:–-]\s*", "", titre, flags=re.IGNORECASE
    )
    termes = titre.split()
    if not 2 <= len(termes) <= 5 or len(titre) > 65:
        return None
    if set(analyser(titre)) & (
        rubriques
        | {
            "curriculum",
            "vitae",
            "recherche",
            "alternance",
            "ingenieur",
            "developpeur",
            "cv",
            "profil",
        }
    ):
        return None
    if all(
        t[0].isupper() and all(c.isalpha() or c in "-’'" for c in t) for t in termes
    ):
        return titre
    return None


def rechercher(passages, question):
    mots = set(analyser(question))
    if mots & {"nom", "prenom", "identite"} or "qui est" in question.lower():
        nom = nom_probable(passages)
        if nom and not mots & {
            "entreprise",
            "ecole",
            "universite",
            "employeur",
            "projet",
            "stage",
            "fichier",
            "societe",
            "ville",
        }:
            return {
                "resultats": [passages[0]],
                "note": "Nom probable dans l’en-tête du CV",
                "reponse": nom,
                "suggestions": [],
            }
    lexique = set(analyser(" ".join(p["texte"] for p in passages)))
    direct = mots & lexique
    ajouts = set()
    for mot in sorted(mots - direct)[:25]:
        for chaine in GROUPES:
            groupe = set(chaine.split())
            if mot in groupe:
                ajouts.update(groupe & lexique)
        if len(mot) >= 4:
            candidats = [
                s for s in lexique if abs(len(s) - len(mot)) <= 2 and s[:1] == mot[:1]
            ]
            ajouts.update(get_close_matches(mot, candidats, n=1, cutoff=0.83))

    termes = direct | ajouts
    note = ""
    if mots & {"resume", "resumer", "synthese", "resumes", "sommaire"} or (
        not direct and mots & {"nom", "prenom", "identite", "presente", "suis"}
    ):
        note = "Aperçu du début du document. Vérifie le contenu dans la source."
        resultats = passages[:3]
    else:
        resultats = chercher(passages, " ".join(sorted(termes))) if termes else []
        if mots & {"telephone", "portable", "tel", "email", "mail", "courriel"}:
            motif = (
                r"[\w.+-]+@[\w.-]+"
                if mots & {"mail", "email", "courriel"}
                else r"(?:\+33\s?[1-9]|0[1-9])(?:[ .-]?\d{2}){4}\b"
            )
            contacts = [p for p in passages if re.search(motif, p["texte"])]
            if contacts and (
                "portable" not in mots or "numero" in mots or "telephone" in mots
            ):
                resultats = contacts[:3]
                note = "Extraits contenant des coordonnées."
        if not resultats:
            note = "Aucun passage trouvé. Essaie un terme du PDF ou vérifie le document sélectionné."
        elif not note:
            note = "Mots recherchés dans le texte · " + ", ".join(sorted(termes))
    return {
        "resultats": resultats,
        "note": note,
        "suggestions": [] if resultats else suggerer(passages),
    }
