from __future__ import annotations

import os
from dataclasses import dataclass

import httpx
from retries import retry_call


@dataclass(frozen=True)
class AzureOpenAIConfig:
    endpoint: str
    api_key: str
    deployment: str
    api_version: str = "2024-02-15-preview"

    @classmethod
    def from_env(cls) -> AzureOpenAIConfig:
        endpoint = os.getenv("AZURE_OPENAI_ENDPOINT", "").rstrip("/")
        api_key = os.getenv("AZURE_OPENAI_API_KEY", "")
        deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT", "")
        if not endpoint or not api_key or not deployment:
            raise ValueError("AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY, and AZURE_OPENAI_DEPLOYMENT are required")
        return cls(endpoint=endpoint, api_key=api_key, deployment=deployment)


class AzureOpenAIEvaluator:
    def __init__(self, config: AzureOpenAIConfig):
        self.config = config

    def score_relevance(self, input_text: str, output_text: str, expected_keywords: list[str]) -> float:
        prompt = (
            "Score answer relevance from 0.0 to 1.0. "
            f"Input: {input_text}\nOutput: {output_text}\nExpected keywords: {', '.join(expected_keywords)}. "
            "Return only a decimal number."
        )

        def request_score() -> float:
            response = httpx.post(
                self._url(),
                headers={"api-key": self.config.api_key, "Content-Type": "application/json"},
                json={
                    "messages": [
                        {"role": "system", "content": "You are a strict evaluation judge."},
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": 0,
                    "max_tokens": 8,
                },
                timeout=20,
            )
            response.raise_for_status()
            raw = response.json()["choices"][0]["message"]["content"].strip()
            return max(0.0, min(1.0, float(raw)))

        return retry_call(
            request_score,
            attempts=3,
            base_delay_ms=100,
            retry_on=(httpx.HTTPError, ValueError, KeyError),
        )

    def _url(self) -> str:
        return (
            f"{self.config.endpoint}/openai/deployments/{self.config.deployment}/chat/completions"
            f"?api-version={self.config.api_version}"
        )
