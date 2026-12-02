import json
import socket
from typing import Protocol
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from app.config.settings import AI_API_KEY, AI_BASE_URL, AI_MODEL, AI_PROVIDER


class AIProviderError(Exception):
    pass


class AIProviderNotConfigured(AIProviderError):
    pass


class AIProviderTimeout(AIProviderError):
    pass


class CompanionAIProvider(Protocol):
    def generate_reply(self, messages: list[dict[str, str]]) -> str: ...


def normalize_chat_completions_url(base_url: str) -> str:
    url = (base_url or "").strip().rstrip("/")
    if not url:
        return "https://api.openai.com/v1/chat/completions"
    if url.endswith("/chat/completions"):
        return url
    if url.endswith("/v1"):
        return f"{url}/chat/completions"
    return url


class OpenAICompatibleProvider:
    def __init__(self, api_key: str, base_url: str, model: str, timeout_seconds: float = 20):
        self.api_key = api_key
        self.base_url = normalize_chat_completions_url(base_url)
        self.model = model
        self.timeout_seconds = timeout_seconds

    def generate_reply(self, messages: list[dict[str, str]]) -> str:
        request = Request(
            self.base_url,
            data=json.dumps({"model": self.model, "messages": messages, "max_tokens": 700, "temperature": 0.6}).encode("utf-8"),
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:
                payload = json.loads(response.read())
        except HTTPError as error:
            raise AIProviderError(f"The AI provider returned HTTP {error.code}.") from error
        except (TimeoutError, socket.timeout) as error:
            raise AIProviderTimeout("The AI provider timed out.") from error
        except URLError as error:
            if isinstance(error.reason, (TimeoutError, socket.timeout)):
                raise AIProviderTimeout("The AI provider timed out.") from error
            raise AIProviderError("The AI provider could not be reached.") from error
        except (json.JSONDecodeError, UnicodeDecodeError, OSError) as error:
            raise AIProviderError("The AI provider returned an invalid response.") from error

        try:
            content = payload["choices"][0]["message"]["content"]
            if isinstance(content, list):
                content = "".join(part.get("text", "") for part in content if isinstance(part, dict))
            reply = content.strip()
        except (KeyError, IndexError, AttributeError, TypeError) as error:
            raise AIProviderError("The AI provider returned an invalid response.") from error
        if not reply:
            raise AIProviderError("The AI provider returned an empty response.")
        return reply[:12000]


def is_companion_configured() -> bool:
    return AI_PROVIDER == "openai-compatible" and bool(AI_API_KEY.strip())


def get_companion_provider() -> CompanionAIProvider:
    if not is_companion_configured():
        raise AIProviderNotConfigured("Companion AI is not configured. Set AI_API_KEY and AI_PROVIDER in backend/.env.")
    return OpenAICompatibleProvider(AI_API_KEY, AI_BASE_URL, AI_MODEL)
