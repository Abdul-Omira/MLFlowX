from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class VertexAIDeployer:
    url: str  # Fully qualified prediction endpoint URL
    timeout: float = 10.0
    auth_bearer: str | None = None

    def predict(self, instances: list[Any]) -> dict[str, Any]:
        import requests

        headers = {"Content-Type": "application/json"}
        if self.auth_bearer:
            headers["Authorization"] = f"Bearer {self.auth_bearer}"
        r = requests.post(self.url, json={"instances": instances}, headers=headers, timeout=self.timeout)
        r.raise_for_status()
        return r.json()

