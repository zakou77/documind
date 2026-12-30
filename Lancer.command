#!/bin/zsh
set -eu
cd "$(dirname "$0")"
if [[ ! -x .venv/bin/python ]]; then
  echo "Crée d’abord le dossier .venv en suivant le README."
  exit 1
fi
if [[ -x .runtime/ollama/ollama ]]; then
  export OLLAMA_HOST=127.0.0.1:11438 DOCUMIND_OLLAMA=http://127.0.0.1:11438
  export OLLAMA_NO_CLOUD=1 OLLAMA_NUM_PARALLEL=1 OLLAMA_CONTEXT_LENGTH=2048
  if ! curl -fsS --max-time 2 "$DOCUMIND_OLLAMA/api/version" >/dev/null 2>&1; then
    (export HOME="$PWD/.runtime/local-ai" OLLAMA_MODELS="$PWD/.runtime/local-ai/models"; exec .runtime/ollama/ollama serve) &
    serveur=$!
    trap 'kill "$serveur" 2>/dev/null || true' EXIT
  fi
fi
echo "DocuMind — http://127.0.0.1:8765"
echo "Pour arrêter le serveur, appuie sur Ctrl+C."
.venv/bin/python -m uvicorn app:app --host 127.0.0.1 --port 8765 --no-access-log
