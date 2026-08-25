from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class TFServingDeployer:
    url: str  # e.g., http://host:8501/v1/models/my_model:predict
    timeout: float = 10.0

    def _post(self, payload: dict[str, Any]) -> dict[str, Any]:
        import requests

        r = requests.post(self.url, json=payload, timeout=self.timeout)
        r.raise_for_status()
        return r.json()

    def predict(self, instances: list[Any]) -> list[Any]:
        data = self._post({"instances": instances})
        return data.get("predictions", data)

