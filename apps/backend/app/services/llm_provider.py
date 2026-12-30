"""LLM Provider abstraction supporting Google Gemini and future providers (OpenAI, Anthropic)."""

from abc import ABC, abstractmethod
from typing import Any, Optional

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings

from app.core.config import normalize_gemini_model, settings
from app.core.logging import get_logger

logger = get_logger("agentflow.llm")


class LLMNotConfiguredError(RuntimeError):
    """Raised when the requested LLM provider lacks valid credentials."""


class BaseLLMProvider(ABC):
    name: str

    @abstractmethod
    def is_configured(self) -> bool:
        """Return True if API credentials are present."""

    @abstractmethod
    def get_chat_model(
        self,
        model_name: Optional[str] = None,
        temperature: float = 0.3,
        streaming: bool = False,
    ) -> BaseChatModel:
        """Return a LangChain-compatible chat model."""

    @abstractmethod
    def get_embeddings(self) -> Any:
        """Return a LangChain-compatible embedding model."""


class GeminiLLMProvider(BaseLLMProvider):
    name = "gemini"

    def is_configured(self) -> bool:
        key = (settings.GEMINI_API_KEY or "").strip()
        return bool(key) and not key.startswith("your-")

    def get_chat_model(
        self,
        model_name: Optional[str] = None,
        temperature: float = 0.3,
        streaming: bool = False,
    ) -> BaseChatModel:
        if not self.is_configured():
            raise LLMNotConfiguredError(
                "GEMINI_API_KEY is not configured. Set a valid Google Gemini API key in .env."
            )
        resolved_model = normalize_gemini_model(model_name, settings.GEMINI_MODEL)
        logger.info("Initializing LLM provider=%s model=%s streaming=%s", self.name, resolved_model, streaming)
        return ChatGoogleGenerativeAI(
            model=resolved_model,
            google_api_key=settings.GEMINI_API_KEY,
            temperature=temperature,
            streaming=streaming,
            convert_system_message_to_human=True,
        )

    def get_embeddings(self) -> Any:
        if not self.is_configured():
            raise LLMNotConfiguredError(
                "GEMINI_API_KEY is not configured for embeddings."
            )
        return GoogleGenerativeAIEmbeddings(
            model=settings.GEMINI_EMBEDDING_MODEL,
            google_api_key=settings.GEMINI_API_KEY,
        )


class LLMProviderFactory:
    _providers: dict[str, BaseLLMProvider] = {
        "gemini": GeminiLLMProvider(),
    }

    @classmethod
    def register(cls, name: str, provider: BaseLLMProvider) -> None:
        cls._providers[name.lower()] = provider

    @classmethod
    def get_provider(cls, name: Optional[str] = None) -> BaseLLMProvider:
        provider_name = (name or settings.DEFAULT_LLM_PROVIDER).lower()
        provider = cls._providers.get(provider_name)
        if not provider:
            raise ValueError(
                f"LLM provider '{provider_name}' is not registered. "
                f"Available providers: {list(cls._providers.keys())}"
            )
        return provider
