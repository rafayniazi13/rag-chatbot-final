from typing import List
from tenacity import retry, stop_after_attempt, wait_exponential
from app.core.config import settings
from app.core.logging import get_logger
import ollama
from openai import OpenAI

logger = get_logger(__name__)


class EmbeddingService:
    def __init__(self):
        self.provider = settings.EMBEDDING_PROVIDER
        self.model = settings.EMBEDDING_MODEL

        if self.provider == "openai":
            self.client = OpenAI(api_key=settings.OPENAI_API_KEY)
        elif self.provider == "ollama":
            self.client = ollama.Client(host=settings.OLLAMA_BASE_URL)
        else:
            raise ValueError(f"Unsupported embedding provider: {self.provider}")

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(min=1, max=10),
    )
    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        try:
            if self.provider == "ollama":
                return self._embed_ollama(texts)
            elif self.provider == "openai":
                return self._embed_openai(texts)
        except Exception as e:
            logger.error("embedding_error", provider=self.provider, error=str(e))
            raise

    def _embed_ollama(self, texts: List[str]) -> List[List[float]]:
        embeddings = []
        for text in texts:
            response = ollama.embeddings(
                model=self.model,
                prompt=text,
            )
            embeddings.append(response["embedding"])
        return embeddings

    def _embed_openai(self, texts: List[str]) -> List[List[float]]:
        response = self.client.embeddings.create(
            model=self.model,
            input=texts,
        )
        return [item.embedding for item in response.data]


embedding_service = EmbeddingService()
