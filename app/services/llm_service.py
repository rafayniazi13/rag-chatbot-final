from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from app.core.config import settings
from app.core.logging import get_logger
import ollama
from openai import OpenAI, OpenAIError, RateLimitError, APITimeoutError
from anthropic import Anthropic, APIError

logger = get_logger(__name__)

SYSTEM_PROMPT = """You are a technical documentation assistant. Answer questions using ONLY the provided context.
If the answer is not in the context, say so clearly. Be precise and cite specific sections when possible."""

ANSWER_TEMPLATE = """Context from documentation:
{context}

{conversation_history}
Question: {question}

Answer based only on the context above. If the context doesn't contain the answer, say "The provided documentation doesn't contain information about this topic." """


class LLMService:
    def __init__(self):
        self.provider = settings.LLM_PROVIDER
        self.model = settings.LLM_MODEL

        if self.provider == "openai":
            self.client = OpenAI(api_key=settings.OPENAI_API_KEY)
        elif self.provider == "anthropic":
            self.client = Anthropic(api_key=settings.ANTHROPIC_API_KEY)
        elif self.provider == "ollama":
            self.client = ollama.Client(host=settings.OLLAMA_BASE_URL)
        else:
            raise ValueError(f"Unsupported LLM provider: {self.provider}")

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(min=1, max=10),
        retry=retry_if_exception_type((OpenAIError, APIError, ConnectionError)),
    )
    def generate(self, prompt: str, context: str = "", conversation_history: str = "") -> str:
        full_prompt = ANSWER_TEMPLATE.format(
            context=context,
            conversation_history=conversation_history,
            question=prompt,
        )

        try:
            if self.provider == "ollama":
                return self._call_ollama(full_prompt)
            elif self.provider == "openai":
                return self._call_openai(full_prompt)
            elif self.provider == "anthropic":
                return self._call_anthropic(full_prompt)
        except RateLimitError as e:
            logger.error("llm_rate_limit", provider=self.provider)
            raise Exception("LLM service rate limit exceeded. Try again in a minute.") from e
        except APITimeoutError as e:
            logger.error("llm_timeout", provider=self.provider)
            raise Exception("LLM request timed out. Try again.") from e
        except Exception as e:
            logger.error("llm_error", provider=self.provider, error=str(e))
            raise Exception(f"LLM service error: {str(e)}") from e

    def _call_ollama(self, prompt: str) -> str:
        response = self.client.chat(
            model=self.model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
        )
        return response["message"]["content"].strip()

    def _call_openai(self, prompt: str) -> str:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
            max_tokens=500,
            timeout=30,
        )
        return response.choices[0].message.content.strip()

    def _call_anthropic(self, prompt: str) -> str:
        response = self.client.messages.create(
            model=self.model,
            max_tokens=500,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}],
            timeout=30,
        )
        return response.content[0].text.strip()


llm_service = LLMService()
