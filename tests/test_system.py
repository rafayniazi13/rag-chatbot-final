import pytest
import uuid
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.db.models import Base, User
from app.db.database import get_db
from app.services.user_service import user_service
from app.rag.vector_store import UserVectorStore
from app.rag.ingestor import document_ingestor
from app.services.chat_service import chat_service
from pathlib import Path
import tempfile


@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


@pytest.fixture
def test_user(db_session):
    user, api_key = user_service.create_user(
        db=db_session,
        email="test@example.com",
    )
    return user, api_key


def test_user_creation(db_session):
    user, api_key = user_service.create_user(
        db=db_session,
        email="user@test.com",
    )
    
    assert user.id is not None
    assert user.email == "user@test.com"
    assert api_key.startswith("rag_")
    assert user.is_active is True
    assert user.queries_today == 0


def test_api_key_hashing(db_session):
    user1, api_key1 = user_service.create_user(db_session, "user1@test.com")
    user2, api_key2 = user_service.create_user(db_session, "user2@test.com")
    
    assert api_key1 != api_key2
    assert user1.api_key_hash != user2.api_key_hash
    
    retrieved = db_session.query(User).filter(
        User.api_key_hash == User.hash_api_key(api_key1)
    ).first()
    assert retrieved.id == user1.id


def test_document_ingestion():
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write("This is a test document about deployment. " * 50)
        f.flush()
        temp_path = f.name
    
    try:
        result = document_ingestor.ingest_file(temp_path, "test_user")
        
        assert "chunks" in result
        assert "metadatas" in result
        assert len(result["chunks"]) > 0
        assert len(result["chunks"]) == len(result["metadatas"])
        
        assert result["metadatas"][0]["source"] == Path(temp_path).name
        assert result["metadatas"][0]["chunk_index"] == 0
        
    finally:
        Path(temp_path).unlink()


def test_vector_store_isolation():
    user1_id = str(uuid.uuid4())
    user2_id = str(uuid.uuid4())
    
    store1 = UserVectorStore(user1_id)
    store2 = UserVectorStore(user2_id)
    
    store1.add_documents(
        ["User 1 secret data"],
        [{"source": "user1.txt"}],
    )
    store2.add_documents(
        ["User 2 different data"],
        [{"source": "user2.txt"}],
    )
    
    results1 = store1.search("secret", k=1)
    results2 = store2.search("secret", k=1)
    
    assert len(results1) == 1
    assert "User 1" in results1[0]["text"]
    
    if len(results2) > 0:
        assert "User 2" in results2[0]["text"]
    
    store1.clear()
    store2.clear()


def test_chunking():
    text = "Word " * 200
    ingestor = document_ingestor
    chunks = ingestor._chunk_text(text)
    
    assert len(chunks) > 1
    
    for chunk in chunks:
        assert len(chunk) <= ingestor.chunk_size + 100


def test_metadata_parsing():
    ingestor = document_ingestor
    
    version, module = ingestor._parse_metadata("api-docs-v2.0.pdf")
    assert version == "2.0"
    assert module == "api"
    
    version, module = ingestor._parse_metadata("deployment-guide.txt")
    assert module == "deployment"
    
    version, module = ingestor._parse_metadata("random-file.pdf")
    assert version == "unversioned"
    assert module == "general"


def test_chat_with_no_documents(db_session, test_user):
    user, _ = test_user
    
    result = chat_service.handle_query(
        user_id=user.id,
        query="What is deployment?",
        db=db_session,
    )
    
    assert result["refused"] is True
    assert result["num_chunks"] == 0
    assert "no documents" in result["answer"].lower()


def test_rate_limit_reset(db_session):
    from datetime import datetime, timedelta
    user, _ = user_service.create_user(db_session, "rate@test.com")
    
    user.queries_today = 5
    user.last_query_date = datetime.utcnow() - timedelta(days=1)
    db_session.commit()
    
    user.reset_daily_quota()
    
    assert user.queries_today == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
