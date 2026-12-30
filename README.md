# DocuMind · Interroger un PDF en français

[![Tests et Docker](https://github.com/zakou77/documind/actions/workflows/ci.yml/badge.svg)](https://github.com/zakou77/documind/actions/workflows/ci.yml) [![Version](https://img.shields.io/github/v/release/zakou77/documind)](https://github.com/zakou77/documind/releases/latest)

DocuMind retrouve les passages utiles d’un PDF et peut rédiger une réponse courte avec une citation et un numéro de page. L’interface permet de comparer la recherche par mots, la recherche sémantique et leur combinaison sur le même document.

**Python 3.12 · FastAPI · scikit-learn · FAISS · Ollama · Docker**

> **Combien de temps les sauvegardes sont-elles conservées ?**  
> **30 jours.** « Les sauvegardes des dossiers partagés sont conservées pendant 30 jours »  
> [Guide informatique fictif de l’Atelier Boréal](guide.pdf), page 2. Exemple obtenu avec les modèles locaux.

## Essayer la démo

Avec Docker Compose, deux commandes après le clonage suffisent pour lancer la recherche par mots.

```bash
git clone https://github.com/zakou77/documind.git
cd documind
docker compose up -d --build
```

Ouvrir [DocuMind](http://127.0.0.1:8765), garder le guide de quatre pages et sélectionner **Recherche par mots**. Cliquer sur la question des sauvegardes puis vérifier le passage page 2. Essayer aussi « Quel est le délai de rétention des archives ? » pour observer l’effet des synonymes. Arrêter avec `docker compose down`.

### Activer l’IA dans Docker

```bash
docker compose --profile ia up -d --build
docker compose exec ollama ollama pull qwen3-embedding:0.6b
docker compose exec ollama ollama pull qwen2.5:1.5b
```

Choisir **Réponse avec source**. Les modèles sont téléchargés une fois dans un volume Docker. Pour arrêter les deux services, lancer `docker compose --profile ia down`.

### Lancer en Python sur macOS ou Linux

Depuis le dossier du projet, avec Python 3.12 installé et le port 8765 libre, exécuter les commandes suivantes.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app:app --host 127.0.0.1 --port 8765 --no-access-log
```

Sur Mac, `Lancer.command` permet ensuite de redémarrer le service. Pour les modes sémantiques, démarrer [Ollama](https://ollama.com/) localement et lancer dans un autre terminal les deux commandes suivantes.

```bash
ollama pull qwen3-embedding:0.6b
ollama pull qwen2.5:1.5b
```

Par défaut, Python joint Ollama sur `http://127.0.0.1:11434`. La variable `DOCUMIND_OLLAMA` permet de choisir une autre adresse locale. Le service transmet les passages et la question à cette adresse en mode IA.

## Comment fonctionne la recherche ?

1. **Extraction.** [moteur.py](moteur.py) lit le texte avec pypdf. Chaque passage conserve son numéro de page et contient jusqu’à 120 mots, avec un recouvrement de 20 mots.
2. **Recherche lexicale.** [aide.py](aide.py) enrichit la requête avec des synonymes et des variantes orthographiques. TF-IDF classe les passages par similarité cosinus. Des règles spécifiques repèrent aussi les coordonnées et le nom probable en tête d’un CV.
3. **Recherche sémantique.** [rag.py](rag.py) encode la question et les passages avec Qwen3 Embedding. Un index FAISS en mémoire retrouve les trois vecteurs normalisés les plus proches.
4. **Fusion.** Chaque classement apporte un poids de `1 / (10 + rang)` à ses résultats. Un passage remonté par les deux méthodes cumule leurs contributions.
5. **Génération augmentée par recherche (RAG).** Qwen 2.5 reçoit les deux premiers extraits. Le programme vérifie notamment la présence de la citation et des nombres annoncés. Si le contrôle échoue, l’interface affiche les extraits seuls. Une citation exacte peut toujours être mal interprétée.

## Mesurer la qualité du classement

Avec le modèle d’embeddings disponible, lancer `python comparer.py` dans l’environnement Python ou `docker compose exec documind python comparer.py` avec le profil IA. Le script compare la page du premier résultat à la page attendue pour chaque question.

| Méthode | Bonne page en première position |
| --- | ---: |
| TF-IDF | 6/10 |
| TF-IDF avec règles | 8/10 |
| Qwen3 Embedding et FAISS | 8/10 |
| Recherche hybride | **9/10** |

Sur le guide fourni, la question « Que faut-il fournir pour récupérer un répertoire effacé ? » illustre le gain de la recherche sémantique. Elle retrouve la page 2 malgré la différence de vocabulaire. La question « Quand puis-je venir faire réparer ma machine ? » reste un échec en mode hybride, avec la page 3 devant la page 4.

Ces dix questions portent sur un seul PDF et certaines ont servi à ajuster les règles. Cette démonstration mesure le classement des pages. La justesse des réponses générées et la généralisation à d’autres documents restent à évaluer.

## API et tests

[app.py](app.py) expose `GET /health` et `POST /recherche`. Le corps de la requête contient les octets du PDF. Un corps vide utilise le guide fourni. Les modes disponibles sont `mots`, `vecteurs`, `hybride` et `ia`.

```bash
curl -fsS -X POST 'http://127.0.0.1:8765/recherche?mode=mots&question=sauvegardes'
```

Dans l’environnement Python, lancer les vérifications hors ligne après installation des dépendances de développement.

```bash
python -m pip install -r requirements-dev.txt
ruff check *.py
ruff format --check *.py
python -m unittest -v
```

Les tests couvrent notamment l’envoi de PDF, les limites de taille, la fusion des résultats, le rejet d’une citation absente et le repli en cas de panne. Les appels Ollama sont simulés dans cette suite. [GitHub Actions](.github/workflows/ci.yml) teste également l’API dans son conteneur. Chaque nouvelle version de [VERSION](VERSION) validée sur main publie une image Linux amd64 et sa somme de contrôle dans les [versions](https://github.com/zakou77/documind/releases).

## Périmètre et confidentialité

- Utiliser en local avec des PDF texte de confiance, jusqu’à 5 Mo et 80 pages. Les scans nécessitent un OCR préalable.
- L’application traite le fichier en mémoire et reconstruit l’index à chaque question. Au-delà de 150 passages ou si les embeddings sont indisponibles, elle revient à la recherche par mots.
- Le serveur est conçu pour un usage individuel. Il ne gère aucune authentification. La question figure dans l’URL, donc conserver les journaux d’accès désactivés et éviter d’exposer le service sur Internet.
