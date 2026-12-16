import json
import socket
import ssl
import sys
from typing import Protocol
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, HTTPSHandler, Request, build_opener

from app.config.settings import AI_API_KEY, AI_BASE_URL, AI_MODEL, AI_PROVIDER


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Never forward a backend API key to a redirected destination.
        return None


def _provider_opener():
    if sys.platform == "win32":
        # Use the Windows trust policy for enterprise roots installed on this machine.
        # truststore still verifies the certificate chain and hostname.
        import truststore

        return build_opener(NoRedirect(), HTTPSHandler(context=truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)))
    return build_opener(NoRedirect())


urlopen = _provider_opener().open


class AIProviderError(Exception):
    pass


class AIProviderNotConfigured(AIProviderError):
    pass


class AIProviderRateLimited(AIProviderError):
    def __init__(self, retry_after: str | None):
        super().__init__("The AI provider rate limit was reached.")
        self.retry_after = retry_after if retry_after and retry_after.isascii() and retry_after.isdigit() and len(retry_after) <= 5 else None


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
    endpoint = urlsplit(url)
    if endpoint.path in {"", "/"} and not endpoint.query:
        return f"{url}/v1/chat/completions"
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
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "User-Agent": "MindTwinn/1.0",
            },
            method="POST",
        )
        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:
                payload = json.loads(response.read())
        except HTTPError as error:
            if error.code == 429:
                raise AIProviderRateLimited(error.headers.get("Retry-After") if error.headers else None) from error
            raise AIProviderError(f"The AI provider returned HTTP {error.code}.") from error
        except (TimeoutError, socket.timeout) as error:
            raise AIProviderTimeout("The AI provider timed out.") from error
        except URLError as error:
            if isinstance(error.reason, (TimeoutError, socket.timeout)):
                raise AIProviderTimeout("The AI provider timed out.") from error
            raise AIProviderError("The AI provider could not be reached.") from error
        except (ValueError, UnicodeDecodeError, OSError) as error:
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
    try:
        endpoint = urlsplit(normalize_chat_completions_url(AI_BASE_URL))
        valid_endpoint = endpoint.scheme in {"http", "https"} and endpoint.hostname and not endpoint.username and not endpoint.password
        # Reading port validates malformed or out-of-range values.
        endpoint.port
    except ValueError:
        return False
    return AI_PROVIDER == "openai-compatible" and bool(AI_API_KEY.strip() and AI_MODEL.strip() and valid_endpoint)


def get_companion_provider() -> CompanionAIProvider:
    if not is_companion_configured():
        raise AIProviderNotConfigured("Companion AI is not configured. Check AI_API_KEY, AI_PROVIDER, AI_BASE_URL and AI_MODEL in the backend environment.")
    return OpenAICompatibleProvider(AI_API_KEY, AI_BASE_URL, AI_MODEL)
