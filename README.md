# RAG Q&A System

A production-ready Retrieval-Augmented Generation system with multi-tenant architecture, API key authentication, and local LLM support.

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## Overview

This system enables semantic search over uploaded documents using vector embeddings and generates contextual answers with source attribution. Built for production use with proper authentication, rate limiting, and data isolation.

**Key capabilities:**
- Multi-tenant document storage with complete user isolation
- API key authentication with configurable rate limits
- Support for local (Ollama) and cloud-based (OpenAI/Anthropic) LLMs
- Persistent conversation history and query analytics
- Citation-based answers with source tracking

## Quick Start

### Prerequisites

- Python 3.11 or higher
- 8GB RAM minimum
- Ollama (for local LLM) or OpenAI API key

### Installation

```bash
git clone https://github.com/yourusername/rag-system.git
cd rag-system

python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

pip install -r requirements.txt
cp .env.example .env
```

### Local LLM Setup (Free Option)

```bash
# Install Ollama
curl -fsSL https://ollama.ai/install.sh | sh

# Pull required models (~4.5GB total)
ollama pull llama3.1:8b
ollama pull nomic-embed-text

# Start Ollama server
ollama serve
```

### Initialize System

```bash
python setup.py
# Follow prompts to create your first user
# Save the API key provided - it won't be shown again
```

### Start Server

```bash
# API server
uvicorn app.main:app --reload

# Optional: Start UI (separate terminal)
streamlit run streamlit_app.py
```

Access the API documentation at `http://localhost:8000/docs`

## Usage

### Upload Document

```bash
curl -X POST http://localhost:8000/api/upload \
  -H "X-API-Key: your_api_key" \
  -F "file=@documentation.pdf"
```

### Query Documents

```bash
curl -X POST http://localhost:8000/api/chat \
  -H "X-API-Key: your_api_key" \
  -H "Content-Type: application/json" \
  -d '{"question": "How do I deploy this application?"}'
```

### Conversation Context

Maintain context across multiple queries using session IDs:

```bash
curl -X POST http://localhost:8000/api/chat \
  -H "X-API-Key: your_api_key" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What ports does it use?",
    "session_id": "unique-session-id"
  }'
```

## Architecture

```
Client Request (API Key)
    ↓
Authentication Layer
    ↓
Chat Service
    ├─ User Vector Store (FAISS)
    ├─ LLM Service (Ollama/OpenAI)
    └─ Database (SQLite)
    ↓
Response + Citations
```

### Components

- **FastAPI** - REST API framework
- **SQLAlchemy** - Database ORM
- **FAISS** - Vector similarity search
- **Ollama/OpenAI** - Language models
- **SQLite** - Metadata and conversation storage

See [DESIGN.md](DESIGN.md) for detailed architecture documentation.

## Configuration

Edit `.env` file:

```bash
# LLM Provider (ollama, openai, anthropic)
LLM_PROVIDER=ollama
LLM_MODEL=llama3.1:8b
EMBEDDING_PROVIDER=ollama
EMBEDDING_MODEL=nomic-embed-text

# For OpenAI (requires API key)
# LLM_PROVIDER=openai
# OPENAI_API_KEY=sk-...

# Database
DATABASE_URL=sqlite:///./data/app.db

# Security
SECRET_KEY=your-secret-key-here
API_KEY_EXPIRY_DAYS=90

# Rate Limiting
RATE_LIMIT_PER_MINUTE=10
RATE_LIMIT_PER_HOUR=100

# RAG Parameters
CHUNK_SIZE=500
CHUNK_OVERLAP=50
TOP_K_RESULTS=3
CONFIDENCE_THRESHOLD=1.5
```

## API Reference

### Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/chat` | Submit query |
| `POST` | `/api/upload` | Upload document |
| `GET` | `/api/stats` | Get statistics |
| `DELETE` | `/api/clear` | Clear documents |
| `POST` | `/admin/users` | Create user |

### Authentication

All requests require the `X-API-Key` header:

```bash
X-API-Key: rag_your_api_key_here
```

### Rate Limits

- Default: 10 requests/minute per user
- Configurable per user in database
- Returns 429 status when exceeded

## Development

### Run Tests

```bash
pytest tests/ -v
```

### Run Evaluation

```bash
python evaluate.py
```

### Project Structure

```
rag-system/
├── app/
│   ├── api/          # API routes
│   ├── auth/         # Authentication
│   ├── core/         # Configuration
│   ├── db/           # Database models
│   ├── rag/          # Vector store & ingestion
│   └── services/     # Business logic
├── tests/            # Integration tests
├── data/             # Sample documents
├── setup.py          # Initial setup
└── evaluate.py       # Benchmarking
```

## Deployment

### Docker

```bash
docker build -t rag-system .
docker run -p 8000:8000 --env-file .env rag-system
```

### Production Considerations

- Use PostgreSQL instead of SQLite for >100 users
- Add Redis for caching and rate limiting
- Use managed vector database (Qdrant/Pinecone) for scale
- Enable HTTPS with proper certificates
- Set up monitoring and alerting

## Performance

Based on Ollama with llama3.1:8b:

- Query latency: 5-10 seconds (p95)
- Throughput: ~6 queries/minute (single user)
- Storage: ~1MB per 10,000 document chunks
- Cost: $0/query (using local LLM)

With OpenAI API:

- Query latency: 1-2 seconds (p95)
- Cost: ~$0.0003/query

## Security

- API key authentication with SHA-256 hashing
- Per-user data isolation (separate vector stores)
- Input validation and sanitization
- Configurable rate limiting
- Secure file upload handling

**Important**: Never commit `.env` files or database files to version control.

## Troubleshooting

### "Connection refused" error
Ensure Ollama is running: `ollama serve`

### "Invalid API key"
Verify your API key format (should start with `rag_`)

### Slow responses
Switch to OpenAI for faster inference or reduce `CHUNK_SIZE`

### Out of memory
Reduce document count or use a smaller model

## Contributing

Contributions are welcome. Please:

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Ensure all tests pass
5. Submit a pull request

## License

MIT License - see LICENSE file for details

## Acknowledgments

Built with FastAPI, LangChain, FAISS, and Ollama.

## Contact

For issues and questions, please use GitHub Issues.
