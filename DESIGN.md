# System Design

## Architecture

```
┌─────────────┐
│   Client    │
└──────┬──────┘
       │ X-API-Key
       ↓
┌─────────────────────────────────────┐
│     Authentication Middleware       │
│  - Verify API key                   │
│  - Check rate limits                │
└──────┬──────────────────────────────┘
       ↓
┌─────────────────────────────────────┐
│        Chat Service                 │
│  - Query processing                 │
│  - Context retrieval                │
│  - Response generation              │
└──┬────────────┬──────────────┬──────┘
   │            │              │
   ↓            ↓              ↓
┌──────────┐ ┌──────────┐ ┌───────────┐
│  Vector  │ │   LLM    │ │ Database  │
│  Store   │ │ Service  │ │ (SQLite)  │
│ (FAISS)  │ │ (Ollama) │ │           │
└──────────┘ └──────────┘ └───────────┘
```

## Core Components

### 1. API Layer (`app/api/`)
- RESTful endpoints for chat, upload, stats
- Request validation with Pydantic models
- Admin endpoints for user management

### 2. Authentication (`app/auth/`)
- API key verification (SHA-256 hashing)
- Per-user rate limiting
- Request logging for audit trails

### 3. Database (`app/db/`)
**Schema:**
- `users`: User accounts and API keys
- `documents`: Document metadata per user
- `conversations`: Chat history with sessions
- `query_logs`: Performance and usage metrics

### 4. RAG Pipeline (`app/rag/`)
**Vector Store:**
- Per-user FAISS indices for data isolation
- Persistent storage to disk
- Embeddings via Ollama or OpenAI

**Document Ingestion:**
- Support for PDF, TXT, DOCX
- Chunking with configurable size and overlap
- Metadata extraction (version, module from filename)

### 5. Services (`app/services/`)
**LLM Service:**
- Multi-provider support (Ollama, OpenAI, Anthropic)
- Retry logic with exponential backoff
- Structured prompting for grounded responses

**Chat Service:**
- Query orchestration
- Confidence scoring
- Citation generation
- Conversation context management

## Data Flow

### Document Upload
```
1. Client uploads file with API key
2. Auth middleware validates user
3. File saved temporarily
4. Document ingestor:
   - Extracts text
   - Chunks content
   - Generates embeddings
5. Chunks stored in user's vector store
6. Metadata saved to database
7. Temporary file deleted
```

### Query Processing
```
1. Client sends question with API key
2. Auth middleware validates and rate limits
3. Chat service:
   - Embeds query
   - Searches user's vector store
   - Checks confidence threshold
   - Retrieves conversation history
4. LLM service generates answer
5. Response formatted with citations
6. Query logged to database
```

## Design Decisions

### Multi-Tenancy via Isolated Stores
**Decision:** Separate FAISS index per user  
**Rationale:** Prevents data leakage, simpler access control  
**Trade-off:** Higher storage usage vs guaranteed isolation

### SQLite for Initial Scale
**Decision:** SQLite for <10K queries/day  
**Rationale:** Zero configuration, sufficient for MVP  
**Migration path:** Switch to PostgreSQL for production scale

### Local LLM as Default
**Decision:** Ollama with Llama 3.1  
**Rationale:** Zero API costs, privacy, works offline  
**Trade-off:** Slower inference (5-10s) vs free operation

### FAISS for Vector Search
**Decision:** Local FAISS indices  
**Rationale:** Fast, no external dependencies, free  
**Migration path:** Move to Qdrant/Pinecone for distributed search

### Retry Logic on LLM Calls
**Decision:** 3 attempts with exponential backoff  
**Rationale:** Handle transient failures gracefully  
**Implementation:** Tenacity library decorators

## Security Model

### Authentication
- API keys hashed with SHA-256 before storage
- Keys prefixed with `rag_` for easy identification
- No plaintext keys stored

### Authorization
- All operations scoped to authenticated user
- Vector store paths include user ID
- Database queries filtered by user_id

### Input Validation
- File size limits (50MB)
- Query length limits (2000 chars)
- Filename sanitization (path traversal prevention)
- File type whitelist

### Rate Limiting
- Per-user request counters in database
- Configurable limits (default: 10/min)
- Automatic reset on date change

## Performance Characteristics

### Latency (Ollama)
- Authentication: <10ms
- Vector search: 10-50ms
- LLM generation: 5-10s
- Total: ~5-10s p95

### Latency (OpenAI)
- Authentication: <10ms
- Vector search: 10-50ms
- LLM generation: 1-2s
- Total: ~1-2s p95

### Storage
- Vector index: ~1MB per 10K chunks
- Database: ~100KB per 1K queries
- Scales linearly with usage

## Scaling Considerations

### Current Limits
- Concurrent users: ~10 (SQLite write lock)
- Documents per user: ~100K chunks (FAISS limit)
- Queries per day: ~10K (SQLite capacity)

### Scaling Path

**Phase 1 (100+ concurrent users):**
- SQLite → PostgreSQL
- Add Redis for rate limiting
- Connection pooling

**Phase 2 (1M+ documents total):**
- FAISS → Qdrant
- Add result caching
- Background job queue (Celery)

**Phase 3 (Distributed):**
- Load balancer
- Horizontal scaling
- Managed vector DB
- PostgreSQL replication

## Error Handling

### Retry Strategy
- LLM timeouts: Retry 3x
- Rate limits: Return 429, no retry
- Auth failures: Return 401, no retry

### Graceful Degradation
- LLM unavailable: Return error, don't hallucinate
- Empty vector store: Prompt user to upload docs
- Low confidence: Refuse answer with explanation

## Monitoring

### Metrics Tracked
- Queries per user per day
- Average response time by user
- Error rates by type
- Storage usage per user

### Logging
- Structured JSON logs
- Log levels: DEBUG, INFO, WARNING, ERROR
- All queries logged with performance metrics

## Testing Strategy

### Unit Tests
- Database models (CRUD)
- Vector store isolation
- API key hashing
- Rate limit logic

### Integration Tests
- Full query flow
- User isolation verification
- Authentication paths
- Error scenarios

### Performance Tests
- Concurrent user simulation
- Latency measurement
- Storage growth tracking
