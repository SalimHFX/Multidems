#!/usr/bin/env bash
# Set up the evaluation environment (not your summariser's: that is submission/setup.sh).
#
#   ./setup.sh
#
# Creates a Python 3.12 virtual environment with uv (default ./.venv; set VENV=path to change), installs the pinned
# packages in requirements.txt, downloads the AlignScore-base checkpoint and the NLTK sentence tokenizer, and downloads the
# LLM's weights at a fixed revision (Qwen3-30B-A3B, Q4_K_M, 18.6 GB), checks their checksum and loads them into
# Ollama as multidems-qwen3-30b-a3b (evaluation/qwen3.Modelfile).
# Needs: uv (https://docs.astral.sh/uv/) and Ollama (https://ollama.com).
set -euo pipefail
cd "$(dirname "$0")"

VENV="${VENV:-.venv}"
MODEL="multidems-qwen3-30b-a3b"
GGUF_REPO="Qwen/Qwen3-30B-A3B-GGUF"
GGUF_FILE="Qwen3-30B-A3B-Q4_K_M.gguf"
GGUF_REV="e4d4bafdfb96a411a163846265362aceb0b9c63a"
GGUF_SHA256="0d003f6662faee786ed5da3e31b29c978de5ae5d275c8794c606a7f3c01aa8f5"
ALIGNSCORE="alignscore @ git+https://github.com/yuh-zha/AlignScore.git@a0936d5afee642a46b22f6c02a163478447aa493"

command -v uv >/dev/null || { echo "uv not found: install it from https://docs.astral.sh/uv/" >&2; exit 1; }
command -v ollama >/dev/null || { echo "ollama not found: install it from https://ollama.com" >&2; exit 1; }

echo "== Python environment ($VENV)"
[ -x "$VENV/bin/python" ] || uv venv "$VENV" --python 3.12
uv pip install --python "$VENV/bin/python" -r requirements.txt
# AlignScore declares torch<2 and training-only packages; inference needs only requirements.txt, so skip its dependencies.
uv pip install --python "$VENV/bin/python" --no-deps "$ALIGNSCORE"

echo "== Model files"
"$VENV/bin/python" - <<'PY'
import os, sys
import certifi
os.environ["SSL_CERT_FILE"] = certifi.where()  # some Python builds (e.g. python.org on macOS) ship without certificates
import nltk
from huggingface_hub import hf_hub_download
if not nltk.download("punkt_tab", quiet=True):
    sys.exit("could not download the NLTK sentence tokenizer (punkt_tab)")
print("AlignScore checkpoint:", hf_hub_download("yzha/AlignScore", "AlignScore-base.ckpt"))
PY

echo "== LLM ($MODEL, pinned: $GGUF_REPO@$GGUF_REV)"
curl -sf http://localhost:11434/api/tags >/dev/null || { echo "Ollama is not running: start it (ollama serve) and re-run" >&2; exit 1; }
GGUF="$("$VENV/bin/python" -c "from huggingface_hub import hf_hub_download as d; print(d('$GGUF_REPO', '$GGUF_FILE', revision='$GGUF_REV'))")"
echo "checking checksum of $GGUF"
"$VENV/bin/python" - "$GGUF" "$GGUF_SHA256" <<'PY' || { echo "checksum mismatch for $GGUF" >&2; exit 1; }
import hashlib, sys
h = hashlib.sha256()
with open(sys.argv[1], "rb") as f:
    for block in iter(lambda: f.read(1 << 24), b""):
        h.update(block)
sys.exit(h.hexdigest() != sys.argv[2])
PY
sed "s#^FROM GGUF_PATH#FROM $GGUF#" evaluation/qwen3.Modelfile > "$VENV/qwen3.Modelfile"
ollama create "$MODEL" -f "$VENV/qwen3.Modelfile"

echo "Setup complete. Run ./run_submission.sh, or ./evaluate.sh DATA_DIR SUMMARY.txt"
