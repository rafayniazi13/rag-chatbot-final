import uuid
import time
from typing import Dict, Any, Optional, List
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from app.rag.vector_store import UserVectorStore
from app.services.llm_service import llm_service
from app.db.models import Conversation, QueryLog
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class ChatService:
    def __init__(self):
        self.confidence_threshold = settings.CONFIDENCE_THRESHOLD

    def handle_query(
        self,
        user_id: str,
        query: str,
        db: Session,
        session_id: Optional[str] = None,
        metadata_filter: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        start_time = time.time()
        log_id = str(uuid.uuid4())
        
        try:
            vector_store = UserVectorStore(user_id)
            
            results = vector_store.search(query, k=settings.TOP_K_RESULTS)
            
            if metadata_filter:
                results = self._filter_by_metadata(results, metadata_filter)
            
            if not results:
                response = self._no_context_response()
                self._log_query(db, user_id, log_id, query, response, start_time)
                return response
            
            best_score = results[0]["score"]
            
            if best_score > self.confidence_threshold:
                response = self._low_confidence_response(best_score)
                self._log_query(db, user_id, log_id, query, response, start_time)
                return response
            
            context = "\n\n".join([r["text"] for r in results])
            
            conversation_history = ""
            if session_id:
                conversation_history = self._get_conversation_context(db, user_id, session_id)
            
            answer = llm_service.generate(
                prompt=query,
                context=context,
                conversation_history=conversation_history,
            )
            
            sources = self._format_sources(results)
            citations = self._format_citations(sources)
            answer = f"{answer}\n\n{citations}"
            
            if session_id:
                self._save_conversation(db, user_id, session_id, query, answer)
            
            confidence = self._calculate_confidence(best_score)
            
            response = {
                "answer": answer,
                "sources": sources,
                "confidence": confidence,
                "num_chunks": len(results),
                "session_id": session_id,
            }
            
            self._log_query(db, user_id, log_id, query, response, start_time)
            
            return response
            
        except Exception as e:
            logger.error("chat_error", user_id=user_id, error=str(e))
            response = {
                "answer": "An error occurred processing your request. Please try again.",
                "error": str(e),
            }
            self._log_query(db, user_id, log_id, query, response, start_time, error=str(e))
            raise

    def _filter_by_metadata(
        self,
        results: List[Dict[str, Any]],
        metadata_filter: Dict[str, str],
    ) -> List[Dict[str, Any]]:
        filtered = []
        for r in results:
            match = True
            for key, value in metadata_filter.items():
                if r.get(key) != value:
                    match = False
                    break
            if match:
                filtered.append(r)
        
        return filtered if filtered else results

    def _no_context_response(self) -> Dict[str, Any]:
        return {
            "answer": "No documents have been uploaded yet. Please upload documentation first.",
            "sources": [],
            "confidence": "none",
            "num_chunks": 0,
            "refused": True,
        }

    def _low_confidence_response(self, score: float) -> Dict[str, Any]:
        return {
            "answer": (
                f"No relevant content found in your documents. "
                f"Best match score: {score:.2f} (threshold: {self.confidence_threshold}). "
                "Try rephrasing your question or upload more relevant documentation."
            ),
            "sources": [],
            "confidence": "low",
            "num_chunks": 0,
            "refused": True,
        }

    def _format_sources(self, results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        sources = []
        seen = set()
        
        for r in results:
            key = (r["source"], r.get("version"), r.get("module"))
            if key not in seen:
                sources.append({
                    "filename": r["source"],
                    "chunk": f"{r['chunk_index'] + 1}/{r['total_chunks']}",
                    "version": r.get("version", "unversioned"),
                    "module": r.get("module", "general"),
                    "relevance": round(1.0 / (1.0 + r["score"]), 2),
                })
                seen.add(key)
        
        return sources

    def _format_citations(self, sources: List[Dict[str, Any]]) -> str:
        if not sources:
            return ""
        
        citations = ["Sources:"]
        for src in sources:
            citations.append(
                f"- {src['filename']} (chunk {src['chunk']}, "
                f"v{src['version']}, {src['module']}, relevance: {src['relevance']})"
            )
        
        return "\n".join(citations)

    def _calculate_confidence(self, score: float) -> str:
        if score < 0.5:
            return "high"
        elif score < 1.0:
            return "medium"
        else:
            return "acceptable"

    def _get_conversation_context(self, db: Session, user_id: str, session_id: str) -> str:
        cutoff = datetime.utcnow() - timedelta(hours=1)
        
        messages = db.query(Conversation).filter(
            Conversation.user_id == user_id,
            Conversation.session_id == session_id,
            Conversation.created_at > cutoff,
        ).order_by(Conversation.created_at.desc()).limit(4).all()
        
        if not messages:
            return ""
        
        lines = ["Recent conversation:"]
        for msg in reversed(messages):
            role = "User" if msg.role == "user" else "Assistant"
            lines.append(f"{role}: {msg.content}")
        
        return "\n".join(lines) + "\n"

    def _save_conversation(self, db: Session, user_id: str, session_id: str, query: str, answer: str):
        db.add(Conversation(
            id=str(uuid.uuid4()),
            user_id=user_id,
            session_id=session_id,
            role="user",
            content=query,
        ))
        db.add(Conversation(
            id=str(uuid.uuid4()),
            user_id=user_id,
            session_id=session_id,
            role="assistant",
            content=answer,
        ))
        db.commit()

    def _log_query(
        self,
        db: Session,
        user_id: str,
        log_id: str,
        query: str,
        response: Dict[str, Any],
        start_time: float,
        error: Optional[str] = None,
    ):
        response_time = (time.time() - start_time) * 1000
        
        db.add(QueryLog(
            id=log_id,
            user_id=user_id,
            query=query,
            response_time_ms=response_time,
            num_chunks=response.get("num_chunks", 0),
            confidence=response.get("confidence"),
            refused=response.get("refused", False),
            error=error,
        ))
        db.commit()


chat_service = ChatService()
