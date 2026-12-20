import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from prompt_eval_studio.engine import EvaluationError
from prompt_eval_studio.provider import AnthropicProvider, OpenAICompatibleProvider


class ProviderRequestTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.requests = []

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                length = int(self.headers["Content-Length"])
                payload = json.loads(self.rfile.read(length))
                ProviderRequestTests.requests.append((self.path, dict(self.headers), payload))
                if self.path.endswith("/messages"):
                    response = {"content": [{"type": "text", "text": "Bonjour"}]}
                else:
                    response = {"choices": [{"message": {"content": "Hello"}}]}
                body = json.dumps(response).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *_):
                pass

        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.server_thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.server_thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.server.server_port}/v1"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.server_thread.join(timeout=2)

    def setUp(self):
        self.requests.clear()

    def test_openai_compatible_request_and_response(self):
        provider = OpenAICompatibleProvider(self.base_url, "test-key", "example-model")
        self.assertEqual(provider("Say hello"), "Hello")
        path, headers, payload = self.requests[0]
        self.assertEqual(path, "/v1/chat/completions")
        self.assertEqual(headers["Authorization"], "Bearer test-key")
        self.assertEqual(payload["model"], "example-model")
        self.assertEqual(payload["messages"], [{"role": "user", "content": "Say hello"}])
        self.assertEqual(payload["temperature"], 0)

    def test_anthropic_request_and_response(self):
        provider = AnthropicProvider(self.base_url, "test-key", "claude-test")
        self.assertEqual(provider("Bonjour"), "Bonjour")
        path, headers, payload = self.requests[0]
        self.assertEqual(path, "/v1/messages")
        normalized_headers = {key.lower(): value for key, value in headers.items()}
        self.assertEqual(normalized_headers["x-api-key"], "test-key")
        self.assertEqual(normalized_headers["anthropic-version"], "2023-06-01")
        self.assertEqual(payload["model"], "claude-test")
        self.assertEqual(payload["max_tokens"], 1024)
        self.assertEqual(payload["messages"], [{"role": "user", "content": "Bonjour"}])

    def test_rejects_missing_key_invalid_url_and_non_positive_timeout(self):
        with self.assertRaisesRegex(EvaluationError, "API key"):
            OpenAICompatibleProvider(self.base_url, "", "model")
        with self.assertRaisesRegex(EvaluationError, "Base URL"):
            OpenAICompatibleProvider("example.test/v1", "key", "model")
        with self.assertRaisesRegex(EvaluationError, "Invalid API"):
            OpenAICompatibleProvider("https://example.test:not-a-port/v1", "key", "model")
        with self.assertRaisesRegex(EvaluationError, "HTTPS"):
            OpenAICompatibleProvider("http://api.example.test/v1", "key", "model")
        with self.assertRaisesRegex(EvaluationError, "credentials"):
            AnthropicProvider("https://user:pass@example.test/v1", "key", "model")
        with self.assertRaisesRegex(EvaluationError, "Timeout"):
            AnthropicProvider(self.base_url, "key", "model", timeout=0)


if __name__ == "__main__":
    unittest.main()
