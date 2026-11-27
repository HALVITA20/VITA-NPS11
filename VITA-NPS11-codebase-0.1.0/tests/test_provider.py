import json
import unittest
from unittest.mock import patch

from vita_nps11.providers.base import (
    ChatMessage, GenerationOptions, MessageRole, ProviderError
)
from vita_nps11.providers.ollama import OllamaChatProvider


class FakeResponse:
    def __init__(self, data):
        self.data = json.dumps(data).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.data


class OllamaProviderTests(unittest.TestCase):
    def test_request_returns_model_output_and_metadata(self):
        payload = {
            "model": "qwen2.5:7b",
            "message": {"role": "assistant", "content": "Ответ персонажа."},
            "prompt_eval_count": 12,
            "eval_count": 8,
            "total_duration": 1234,
        }
        provider = OllamaChatProvider()
        with patch("vita_nps11.providers.ollama.urlopen", return_value=FakeResponse(payload)):
            result = provider.generate((
                ChatMessage(MessageRole.SYSTEM, "Ты — персонаж."),
                ChatMessage(MessageRole.USER, "Что произошло?"),
            ), GenerationOptions(max_tokens=100))

        self.assertEqual(result.content, "Ответ персонажа.")
        self.assertEqual(result.provider, "ollama")
        self.assertEqual(result.model, "qwen2.5:7b")
        self.assertEqual(result.prompt_tokens, 12)

    def test_empty_messages_rejected(self):
        with self.assertRaises(ValueError):
            OllamaChatProvider().generate(())

    def test_provider_does_not_fake_fallback_on_failure(self):
        from urllib.error import URLError
        provider = OllamaChatProvider()
        with patch("vita_nps11.providers.ollama.urlopen", side_effect=URLError("offline")):
            with self.assertRaises(ProviderError):
                provider.generate((ChatMessage(MessageRole.USER, "Привет"),))

    def test_empty_model_response_rejected(self):
        provider = OllamaChatProvider()
        with patch("vita_nps11.providers.ollama.urlopen", return_value=FakeResponse({"message": {"content": ""}})):
            with self.assertRaises(ProviderError):
                provider.generate((ChatMessage(MessageRole.USER, "Привет"),))


if __name__ == "__main__":
    unittest.main()
