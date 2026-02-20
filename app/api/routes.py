import uuid
import shutil
from pathlib import Path
from fastapi import APIRouter, HTTPException, UploadFile, File, Depends
from pydantic import BaseModel, Field, field_validator
from typing import Optional, Dict
from sqlalchemy.orm import Session

from app.auth.dependencies import verify_api_key, check_rate_limit
from app.db.database import get_db
from app.db.models import User, Document
from app.services.chat_service import chat_service
from app.rag.ingestor import document_ingestor
from app.rag.vector_store import UserVectorStore
from app.core.logging import get_logger

router = APIRouter()
logger = get_logger(__name__)


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    metadata_filter: Optional[Dict[str, str]] = None
    session_id: Optional[str] = None

    @field_validator("question")
    def validate_question(cls, v):
        if not v.strip():
            raise ValueError("Question cannot be empty")
        return v.strip()


class ChatResponse(BaseModel):
    answer: str
    sources: list = []
    confidence: Optional[str] = None
    num_chunks: Optional[int] = None
    session_id: Optional[str] = None


class UploadResponse(BaseModel):
    filename: str
    chunks_created: int
    version: str
    module: str


class StatsResponse(BaseModel):
    total_chunks: int
    total_documents: int


@router.post("/chat", response_model=ChatResponse)
def chat(
    request: ChatRequest,
    user: User = Depends(verify_api_key),
    db: Session = Depends(get_db),
):
    check_rate_limit(user, db)
    
    session_id = request.session_id or str(uuid.uuid4())
    
    try:
        result = chat_service.handle_query(
            user_id=user.id,
            query=request.question,
            db=db,
            session_id=session_id,
            metadata_filter=request.metadata_filter,
        )
        
        return ChatResponse(
            answer=result["answer"],
            sources=result.get("sources", []),
            confidence=result.get("confidence"),
            num_chunks=result.get("num_chunks"),
            session_id=session_id,
        )
    except Exception as e:
        logger.error("chat_endpoint_error", user_id=user.id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to process query")


@router.post("/upload", response_model=UploadResponse)
async def upload(
    file: UploadFile = File(...),
    user: User = Depends(verify_api_key),
    db: Session = Depends(get_db),
):
    safe_filename = Path(file.filename).name
    if safe_filename != file.filename:
        raise HTTPException(status_code=400, detail="Invalid filename")
    
    upload_dir = Path("data/temp_uploads") / user.id
    upload_dir.mkdir(parents=True, exist_ok=True)
    file_path = upload_dir / safe_filename
    
    try:
        with file_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        result = document_ingestor.ingest_file(str(file_path), user.id)
        
        vector_store = UserVectorStore(user.id)
        vector_store.add_documents(result["chunks"], result["metadatas"])
        
        doc = Document(
            id=str(uuid.uuid4()),
            user_id=user.id,
            filename=safe_filename,
            chunk_count=len(result["chunks"]),
            version=result["version"],
            module=result["module"],
        )
        db.add(doc)
        db.commit()
        
        logger.info("document_uploaded", 
                   user_id=user.id, 
                   filename=safe_filename,
                   chunks=len(result["chunks"]))
        
        return UploadResponse(
            filename=safe_filename,
            chunks_created=len(result["chunks"]),
            version=result["version"],
            module=result["module"],
        )
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("upload_error", user_id=user.id, error=str(e))
        raise HTTPException(status_code=500, detail="Upload failed")
    finally:
        if file_path.exists():
            file_path.unlink()


@router.get("/stats", response_model=StatsResponse)
def stats(
    user: User = Depends(verify_api_key),
    db: Session = Depends(get_db),
):
    vector_store = UserVectorStore(user.id)
    doc_count = db.query(Document).filter(Document.user_id == user.id).count()
    
    return StatsResponse(
        total_chunks=vector_store.get_count(),
        total_documents=doc_count,
    )


@router.delete("/clear")
def clear(
    user: User = Depends(verify_api_key),
    db: Session = Depends(get_db),
):
    try:
        vector_store = UserVectorStore(user.id)
        vector_store.clear()
        
        db.query(Document).filter(Document.user_id == user.id).delete()
        db.commit()
        
        logger.info("documents_cleared", user_id=user.id)
        return {"message": "All documents cleared"}
    except Exception as e:
        logger.error("clear_error", user_id=user.id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to clear documents")
