import os
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

import llm
import extract_w_instructor
from Instructor import ner_azure


class LLMProviderTests(unittest.TestCase):
    def test_openai_selected_in_extraction(self):
        client = MagicMock()
        env = {
            "OPENAI_PROVIDER": "openai",
            "OPENAI_API_KEY": "test-key",
            "OPENAI_MODEL": "test-model",
        }
        with patch.dict(os.environ, env, clear=True), \
             patch.object(llm, "OpenAI", return_value=client) as openai, \
             patch.object(llm, "AzureOpenAI") as azure, \
             patch.object(llm.instructor, "patch", return_value=client):
            completion = extract_w_instructor.initiate_llm()
            completion(messages=[])
        openai.assert_called_once_with(api_key="test-key")
        azure.assert_not_called()
        client.chat.completions.create.assert_called_once_with(
            model="test-model", temperature=0, max_retries=2, messages=[]
        )

    def test_azure_default_preserves_each_deployment_setting(self):
        env = {
            "AZURE_OPENAI_API_KEY": "test-key",
            "AZURE_OPENAI_API_ENDPOINT": "https://example.test",
            "AZURE_OPENAI_API_VERSION": "test-version",
            "AZURE_OPENAI_API_ENGINE": "engine",
            "AZURE_OPENAI_API_DEPLOYMENT": "deployment",
            "AZURE_OPENAI_API_MODEL": "test-model",
        }
        client = MagicMock()
        with patch.dict(os.environ, env, clear=True), \
             patch.object(llm, "AzureOpenAI", return_value=client) as azure, \
             patch.object(llm, "OpenAI") as openai, \
             patch.object(llm.instructor, "patch", return_value=client):
            extract_w_instructor.initiate_llm()(messages=[])
            self.assertEqual(azure.call_args.kwargs["azure_deployment"], "engine")
            llm.initiate_llm()(messages=[])
            self.assertEqual(azure.call_args.kwargs["azure_deployment"], "deployment")
        openai.assert_not_called()
        self.assertEqual(client.chat.completions.create.call_count, 2)

    def test_explicit_config_validation(self):
        for env, message in [
            ({"OPENAI_PROVIDER": "unknown"}, "OPENAI_PROVIDER"),
            ({"OPENAI_PROVIDER": "openai", "OPENAI_API_KEY": ""}, "OPENAI_API_KEY"),
            ({"OPENAI_PROVIDER": "openai", "OPENAI_API_KEY": "test"}, "OPENAI_MODEL"),
            ({}, "AZURE_OPENAI_API_KEY"),
        ]:
            with self.subTest(env=env), patch.dict(os.environ, env, clear=True):
                with self.assertRaisesRegex(ValueError, message):
                    llm.initiate_llm()

    def test_api_example_uses_shared_provider_factory(self):
        response = ner_azure.NERResponse(entities=[])
        with patch.object(ner_azure, "initiate_llm") as factory:
            factory.return_value.return_value = response
            result = ner_azure.extract_entities(ner_azure.TextInput(text="sample"))
        self.assertIs(result, response)
        factory.assert_called_once_with(
            azure_deployment_setting="AZURE_OPENAI_API_ENGINE",
            temperature=0,
            max_retries=2,
        )
        self.assertEqual(factory.return_value.call_args.kwargs["response_model"], ner_azure.NERResponse)


if __name__ == "__main__":
    unittest.main()
