import os
import shutil
from typing import List, Dict, Any
import numpy as np
import faiss
import pickle
from pathlib import Path
from app.services.embedding_service import embedding_service
from app.core.logging import get_logger

logger = get_logger(__name__)


class UserVectorStore:
    def __init__(self, user_id: str):
        self.user_id = user_id
        self.store_dir = Path(f"data/vector_stores/{user_id}")
        self.store_dir.mkdir(parents=True, exist_ok=True)
        self.index_path = self.store_dir / "index.faiss"
        self.metadata_path = self.store_dir / "metadata.pkl"
        
        self.index: faiss.IndexFlatL2 = None
        self.metadata: List[Dict[str, Any]] = []
        self._dimension = None
        
        self._load()

    def add_documents(self, texts: List[str], metadatas: List[Dict[str, Any]]):
        if not texts:
            return

        embeddings = embedding_service.embed_texts(texts)
        
        if self._dimension is None:
            self._dimension = len(embeddings[0])
            self.index = faiss.IndexFlatL2(self._dimension)
        
        if self.index is None:
            self.index = faiss.IndexFlatL2(self._dimension)

        vectors = np.array(embeddings).astype('float32')
        self.index.add(vectors)
        
        for text, meta in zip(texts, metadatas):
            self.metadata.append({
                "text": text,
                **meta,
            })
        
        self._save()
        logger.info("documents_added", user_id=self.user_id, count=len(texts))

    def search(self, query: str, k: int = 3) -> List[Dict[str, Any]]:
        if self.index is None or self.index.ntotal == 0:
            return []

        query_embedding = embedding_service.embed_texts([query])[0]
        query_vector = np.array([query_embedding]).astype('float32')
        
        distances, indices = self.index.search(query_vector, min(k, self.index.ntotal))
        
        results = []
        for dist, idx in zip(distances[0], indices[0]):
            if idx < len(self.metadata):
                results.append({
                    **self.metadata[idx],
                    "score": float(dist),
                })
        
        return results

    def get_count(self) -> int:
        return self.index.ntotal if self.index else 0

    def clear(self):
        self.index = None
        self.metadata = []
        self._dimension = None
        if self.store_dir.exists():
            shutil.rmtree(self.store_dir)
            self.store_dir.mkdir(parents=True, exist_ok=True)
        logger.info("vector_store_cleared", user_id=self.user_id)

    def _save(self):
        try:
            if self.index is not None:
                faiss.write_index(self.index, str(self.index_path))
            
            with open(self.metadata_path, 'wb') as f:
                pickle.dump(self.metadata, f)
            
            logger.debug("vector_store_saved", user_id=self.user_id)
        except Exception as e:
            logger.error("vector_store_save_failed", user_id=self.user_id, error=str(e))

    def _load(self):
        try:
            if self.index_path.exists():
                self.index = faiss.read_index(str(self.index_path))
                self._dimension = self.index.d
            
            if self.metadata_path.exists():
                with open(self.metadata_path, 'rb') as f:
                    self.metadata = pickle.load(f)
            
            logger.debug("vector_store_loaded", user_id=self.user_id, count=self.get_count())
        except Exception as e:
            logger.warning("vector_store_load_failed", user_id=self.user_id, error=str(e))
            self.index = None
            self.metadata = []
