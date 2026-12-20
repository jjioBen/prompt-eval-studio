"""OpenAI-compatible chat-completions provider using only the standard library."""

from __future__ import annotations

import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .engine import EvaluationError


class OpenAICompatibleProvider:
    def __init__(self, base_url: str, api_key: str, model: str, timeout: int = 60) -> None:
        if not base_url.startswith(("https://", "http://")):
            raise EvaluationError("Base URL must start with https:// or http://")
        if not api_key:
            raise EvaluationError("Set OPENAI_API_KEY before running the suite")
        if not model:
            raise EvaluationError("A model name is required")
        if timeout < 1:
            raise EvaluationError("Timeout must be at least 1 second")
        self.endpoint = f"{base_url.rstrip('/')}/chat/completions"
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    def __call__(self, prompt: str) -> str:
        payload = json.dumps(
            {
                "model": self.model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0,
            }
        ).encode("utf-8")
        request = Request(
            self.endpoint,
            data=payload,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urlopen(request, timeout=self.timeout) as response:
                data = json.loads(response.read().decode("utf-8"))
        except HTTPError as error:
            raise EvaluationError(f"Model API returned HTTP {error.code}") from error
        except URLError as error:
            raise EvaluationError(f"Could not reach model API: {error.reason}") from error
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise EvaluationError("Model API returned invalid JSON") from error

        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as error:
            raise EvaluationError("Model API response did not contain a chat completion") from error
        if not isinstance(content, str):
            raise EvaluationError("Model API returned a non-text completion")
        return content
