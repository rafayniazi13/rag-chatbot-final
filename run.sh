#!/bin/bash

echo "Starting RAG Q&A API..."
echo ""
echo "Make sure:"
echo "1. Ollama is running: ollama serve"
echo "2. Models are pulled: ollama list"
echo ""

uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
