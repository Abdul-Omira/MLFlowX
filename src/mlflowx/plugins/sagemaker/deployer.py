from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict
import base64
import json


@dataclass
class SageMakerDeployer:
    endpoint_name: str
    region: str | None = None
    content_type: str = "application/json"

    def _client(self):
        import importlib

        boto3 = importlib.import_module("boto3")
        session = getattr(boto3, "session").Session(region_name=self.region) if self.region else boto3.session.Session()
        return session.client("sagemaker-runtime")

    def predict(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        cli = self._client()
        body = json.dumps(payload).encode("utf-8")
        resp = cli.invoke_endpoint(
            EndpointName=self.endpoint_name,
            Body=body,
            ContentType=self.content_type,
        )
        data = resp.get("Body")
        if hasattr(data, "read"):
            data = data.read()
        if isinstance(data, (bytes, bytearray)):
            data = data.decode("utf-8")
        return json.loads(data)

