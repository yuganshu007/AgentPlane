from __future__ import annotations

import azure_openai
import httpx
from azure_openai import AzureOpenAIConfig, AzureOpenAIEvaluator


def test_azure_openai_relevance_score_uses_chat_completions(monkeypatch) -> None:
    captured = {}

    def fake_post(url: str, **kwargs):
        captured["url"] = url
        captured["headers"] = kwargs["headers"]
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": "0.91"}}]},
            request=httpx.Request("POST", url),
        )

    monkeypatch.setattr(azure_openai.httpx, "post", fake_post)
    evaluator = AzureOpenAIEvaluator(
        AzureOpenAIConfig(endpoint="https://example.openai.azure.com", api_key="secret", deployment="eval-model")
    )

    score = evaluator.score_relevance("incident", "root cause latency", ["root cause", "latency"])

    assert score == 0.91
    assert "/openai/deployments/eval-model/chat/completions" in captured["url"]
    assert captured["headers"]["api-key"] == "secret"
