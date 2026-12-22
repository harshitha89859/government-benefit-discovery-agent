import logging
import time
from typing import Any

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)


class LLMConfigurationError(RuntimeError):
    """Raised when LLM provider credentials or configuration are invalid/missing."""


class LLMService:
    """
    Provider-independent LLM service supporting Google Gemini and OpenAI.

    Handles missing API keys, timeouts, and transient provider errors gracefully.
    """

    def __init__(
        self,
        settings: Settings | None = None,
        client_override: Any = None,
    ) -> None:
        self.settings = settings or get_settings()
        self._client_override = client_override

    def is_configured(self) -> bool:
        if self._client_override is not None:
            return True
        return bool(self.settings.LLM_API_KEY and self.settings.LLM_API_KEY.strip())

    def get_chat_model(self):
        if self._client_override is not None:
            return self._client_override

        if not self.is_configured():
            raise LLMConfigurationError(
                f"LLM credentials are not configured for provider '{self.settings.LLM_PROVIDER}'. "
                "Set LLM_API_KEY in backend/.env to enable LLM generation."
            )

        provider = self.settings.LLM_PROVIDER.lower().strip()
        if provider == "gemini":
            from langchain_google_genai import ChatGoogleGenerativeAI

            return ChatGoogleGenerativeAI(
                model=self.settings.LLM_MODEL or "gemini-2.5-flash",
                google_api_key=self.settings.LLM_API_KEY,
                temperature=0.1,
                timeout=self.settings.LLM_TIMEOUT_SECONDS,
                max_retries=self.settings.LLM_MAX_RETRIES,
            )

        if provider == "openai":
            from langchain_openai import ChatOpenAI

            return ChatOpenAI(
                model=self.settings.LLM_MODEL or "gpt-4o-mini",
                api_key=self.settings.LLM_API_KEY,
                temperature=0.1,
                timeout=self.settings.LLM_TIMEOUT_SECONDS,
                max_retries=self.settings.LLM_MAX_RETRIES,
            )

        raise LLMConfigurationError(
            f"Unsupported LLM_PROVIDER '{self.settings.LLM_PROVIDER}'. Use 'gemini' or 'openai'."
        )

    def invoke_with_retry(self, messages: list[Any]) -> str:
        """Invoke the configured chat model with bounded retries for transient failures."""
        model = self.get_chat_model()
        attempts = max(1, self.settings.LLM_MAX_RETRIES + 1)
        last_error: Exception | None = None

        for attempt in range(attempts):
            try:
                response = model.invoke(messages)
                content = getattr(response, "content", response)
                if isinstance(content, list):
                    return " ".join(
                        part.get("text", str(part)) if isinstance(part, dict) else str(part)
                        for part in content
                    ).strip()
                return str(content).strip()
            except Exception as exc:
                last_error = exc
                logger.warning(
                    "LLM invocation attempt %d/%d failed (%s)",
                    attempt + 1,
                    attempts,
                    exc,
                )
                if attempt + 1 < attempts:
                    time.sleep(min(1.5 * (attempt + 1), 3.0))

        raise RuntimeError(f"LLM invocation failed after {attempts} attempts: {last_error}")
