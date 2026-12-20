import unittest

from prompt_eval_studio.engine import EvaluationError
from prompt_eval_studio.provider import OpenAICompatibleProvider


class ProviderConfigTests(unittest.TestCase):
    def test_requires_api_key_and_valid_url(self):
        with self.assertRaisesRegex(EvaluationError, "OPENAI_API_KEY"):
            OpenAICompatibleProvider("https://example.test/v1", "", "model")
        with self.assertRaisesRegex(EvaluationError, "Base URL"):
            OpenAICompatibleProvider("example.test/v1", "key", "model")

    def test_rejects_non_positive_timeout(self):
        with self.assertRaisesRegex(EvaluationError, "Timeout"):
            OpenAICompatibleProvider("https://example.test/v1", "key", "model", timeout=0)


if __name__ == "__main__":
    unittest.main()
