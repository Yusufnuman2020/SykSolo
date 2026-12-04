"""LLM arka uclari. Uretimde yerel Ollama; testlerde sahte (mock) arka uc."""
from __future__ import annotations
import json
import urllib.request
from typing import Protocol

from ..schema import MissionPlan


class LLMBackend(Protocol):
    def generate(self, system: str, user: str) -> str: ...


class OllamaBackend:
    """Yerel Ollama. Sema, Ollama'nin 'format' alani ile kisitli cikti icin verilir.
    NOT: Gercek Ollama ile henuz denenmedi (gelistirme ortaminda Ollama yoktu)."""

    def __init__(self, model: str = "qwen2.5:7b", host: str = "http://localhost:11434", timeout: float = 120.0):
        self.model, self.host, self.timeout = model, host.rstrip("/"), timeout

    def generate(self, system: str, user: str) -> str:
        body = {
            "model": self.model,
            "stream": False,
            "format": MissionPlan.model_json_schema(),
            "options": {"temperature": 0},
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        }
        req = urllib.request.Request(f"{self.host}/api/chat", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            return json.loads(r.read())["message"]["content"]


class MockBackend:
    """Sirayla hazir yanitlar dondurur (test icin). Liste biterse sonuncuyu tekrarlar."""

    def __init__(self, responses: list[str]):
        self.responses, self.calls = responses, []

    def generate(self, system: str, user: str) -> str:
        self.calls.append(user)
        i = min(len(self.calls) - 1, len(self.responses) - 1)
        return self.responses[i]
