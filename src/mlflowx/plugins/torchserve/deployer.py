from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict


@dataclass
class TorchServeDeployer:
    url: str  # e.g., http://host:8080/predictions/<model>
    timeout: float = 10.0

    def _post(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        import requests

        r = requests.post(self.url, json=payload, timeout=self.timeout)
        r.raise_for_status()
        data = r.json()
        return data

    def predict(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self._post(payload)

