"""Model providers implemented with the Python standard library."""

from __future__ import annotations

import ipaddress
import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from .engine import EvaluationError


def _validate_base_url(base_url: str) -> str:
    try:
        parsed = urlsplit(base_url)
        hostname = parsed.hostname
        parsed.port
    except ValueError as error:
        raise EvaluationError("Invalid API base URL") from error
    if parsed.scheme not in {"https", "http"} or not hostname:
        raise EvaluationError("Base URL must be an absolute https:// URL")
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise EvaluationError("Base URL must not contain credentials, a query, or a fragment")
    if parsed.scheme == "http":
        try:
            is_loopback = ipaddress.ip_address(hostname).is_loopback
        except ValueError:
            is_loopback = hostname.lower() == "localhost"
        if not is_loopback:
            raise EvaluationError("Use HTTPS for remote API URLs; HTTP is allowed only on localhost")
    return base_url.rstrip("/")


def _post_json(
    endpoint: str, headers: dict[str, str], payload: dict[str, object], timeout: int
) -> object:
    request = Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        raise EvaluationError(f"Model API returned HTTP {error.code}") from error
    except URLError as error:
        raise EvaluationError(f"Could not reach model API: {error.reason}") from error
    except TimeoutError as error:
        raise EvaluationError(f"Model API request timed out after {timeout} seconds") from error
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise EvaluationError("Model API returned invalid JSON") from error


class OpenAICompatibleProvider:
    """Call a chat-completions endpoint compatible with the OpenAI API."""

    def __init__(self, base_url: str, api_key: str, model: str, timeout: int = 60) -> None:
        base_url = _validate_base_url(base_url)
        if not api_key:
            raise EvaluationError("An API key is required")
        if not model:
            raise EvaluationError("A model name is required")
        if timeout < 1:
            raise EvaluationError("Timeout must be at least 1 second")
        self.endpoint = f"{base_url}/chat/completions"
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    def __call__(self, prompt: str) -> str:
        data = _post_json(
            self.endpoint,
            {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            {
                "model": self.model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0,
            },
            self.timeout,
        )
        if not isinstance(data, dict):
            raise EvaluationError("Model API response did not contain a chat completion")
        choices = data.get("choices")
        if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
            raise EvaluationError("Model API response did not contain a chat completion")
        message = choices[0].get("message")
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str):
            raise EvaluationError("Model API returned a non-text completion")
        return content


class AnthropicProvider:
    """Call Anthropic's Messages API without third-party dependencies."""

    def __init__(self, base_url: str, api_key: str, model: str, timeout: int = 60) -> None:
        base_url = _validate_base_url(base_url)
        if not api_key:
            raise EvaluationError("An API key is required")
        if not model:
            raise EvaluationError("A model name is required")
        if timeout < 1:
            raise EvaluationError("Timeout must be at least 1 second")
        self.endpoint = f"{base_url}/messages"
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    def __call__(self, prompt: str) -> str:
        data = _post_json(
            self.endpoint,
            {
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01",
                "Content-Type": "application/json",
            },
            {
                "model": self.model,
                "max_tokens": 1024,
                "messages": [{"role": "user", "content": prompt}],
            },
            self.timeout,
        )
        if not isinstance(data, dict) or "content" not in data:
            raise EvaluationError("Anthropic API response did not contain message content")
        content_blocks = data["content"]
        if not isinstance(content_blocks, list):
            raise EvaluationError("Anthropic API returned invalid message content")
        text = "".join(
            block["text"]
            for block in content_blocks
            if isinstance(block, dict)
            and block.get("type") == "text"
            and isinstance(block.get("text"), str)
        )
        if not text:
            raise EvaluationError("Anthropic API response contained no text")
        return text
