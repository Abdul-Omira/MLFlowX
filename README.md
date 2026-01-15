<div align="center">

# MLFlowX

Universal, modular, and hyper‑extensible Machine Learning pipeline toolkit.

[![CI](https://img.shields.io/github/actions/workflow/status/Abdul-Omira/MLFlowX/ci.yml?branch=main&label=CI)](https://github.com/Abdul-Omira/MLFlowX/actions)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.9--3.12-blue)](#)

</div>

## Why MLFlowX?

Modern ML and AI systems need to iterate quickly across data ingestion, feature processing, training, evaluation, deployment, and monitoring. Many tools are rigid or tied to a single framework. MLFlowX gives you a lightweight, framework‑agnostic DAG engine, a simple spec format, a pluggable architecture, an extensible web UI, and batteries‑included experiment tracking.

## Features

- Modular DAG pipelines (ingest → preprocess → train → eval → deploy → monitor)
- Plugin architecture (executors, model wrappers, deployers, cloud)
- Multi‑framework: scikit‑learn, PyTorch, TensorFlow, Hugging Face
- Built‑in experiment tracking, metric history, artifacts
- Web dashboard (FastAPI) with filters, pagination, CSV export, and charts
- CLI and Python SDK for one‑liners and automation
- Optional auth, CORS, rate‑limiting, and Prometheus `/metrics`

## Quickstart

1. Install

   ```bash
   pip install -e .[all]
   ```

2. CLI help

   ```bash
   mlflowx --help
   ```

3. Start the dashboard

   ```bash
   mlflowx server
   # open http://127.0.0.1:8000/ui
   ```

4. Run the example

   ```bash
   python examples/tabular_basic.py
   ```

5. Scaffold and run a pipeline from YAML

   ```bash
   mlflowx new-spec mypipe.yaml
   mlflowx run-spec mypipe.yaml --experiment demo
   ```

## How it works

Pipeline steps are defined as nodes that take a dict of inputs and return a dict of outputs:

```python
from mlflowx.core import DAG, Node, Pipeline

def load(_):
    return {"X": [[0,1],[1,0]], "y": [1,0]}

def train(inputs):
    class Model:
        def predict(self, X): return [1 if sum(r)>=1 else 0 for r in X]
    return {"model": Model()}

def evaluate(inputs):
    acc = sum(int(p==t) for p,t in zip(inputs["model"].predict(inputs["X"]), inputs["y"])) / len(inputs["y"]) 
    return {"accuracy": acc}

dag = DAG()

dag.add_node(Node("load", load, outputs={"X","y"}))

dag.add_node(Node("train", train, outputs={"model"}))

dag.add_node(Node("eval", evaluate, outputs={"accuracy"}))

dag.add_edge("load","train"); dag.add_edge("train","eval")

result = Pipeline(dag).run({})
print(result["accuracy"])
```

You can also define pipelines in YAML. See `docs/spec-schema.md`.

## Plugins and extensibility

- Discover plugins via entry points (`mlflowx.plugins`). See `docs/plugin-guide.md`.
- Use optional extras: `ray`, `dask`, `deploy` (`requests`, `boto3`), `huggingface`, `tensorflow`, `pytorch`, `sklearn`.
- Add deployers (SageMaker, TF Serving, TorchServe, Vertex AI) and model wrappers.

## Documentation

- Getting started: `docs/getting-started.md`
- Spec schema: `docs/spec-schema.md`
- Server API: `docs/server-api.md`
- Deployment: `docs/deployment.md`
- Contributing: `CONTRIBUTING.md`

## Security and auth

- Protect write endpoints with a token: set `MLFLOWX_API_TOKEN`.
- CORS: `MLFLOWX_CORS_ALLOW_ALL=1` or `MLFLOWX_CORS_ORIGINS=origin1,origin2`.
- Optional rate limit: `MLFLOWX_RATE_LIMIT="100/minute"` (requires `slowapi`).

## SEO/Keywords

Machine Learning pipelines, MLOps, orchestration, DAG engine, FastAPI dashboard, experiment tracking, model deployment, Ray, Dask, scikit‑learn, PyTorch, TensorFlow, Hugging Face, ONNX Runtime, SageMaker, TF Serving, TorchServe, Vertex AI.

---

Made with ❤️ by the MLFlowX community. Contributions welcome!
