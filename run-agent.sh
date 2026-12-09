#!/bin/zsh
# Runs the RAG coding agent (aider + qwen2.5-coder:3b + nomic-embed-text)
source "$(conda info --base)/etc/profile.d/conda.sh"
conda activate aider-ai
export OLLAMA_API_BASE=http://127.0.0.1:11434
cd "$(dirname "$0")"
python agent.py "$@"
