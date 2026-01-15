<div align="center">

# MLFlowX

> **Universal, Modular, and Hyper-Extensible ML Pipeline Toolkit** 🚀
>
> A lightweight, framework-agnostic DAG engine for orchestrating production ML/AI workflows—from data ingestion to deployment and monitoring.

[![CI](https://img.shields.io/github/actions/workflow/status/Abdul-Omira/MLFlowX/ci.yml?branch=main&label=CI&logo=github)](https://github.com/Abdul-Omira/MLFlowX/actions)
[![PyPI - Version](https://img.shields.io/pypi/v/mlflowx?label=PyPI&logo=python)](https://pypi.org/project/mlflowx/)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9--3.12-blue?logo=python)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![Docs](https://img.shields.io/badge/Docs-mkdocs-blue?logo=markdown)](https://github.com/Abdul-Omira/MLFlowX/tree/main/docs)

**[Documentation](https://github.com/Abdul-Omira/MLFlowX/tree/main/docs)** • **[Examples](https://github.com/Abdul-Omira/MLFlowX/tree/main/examples)** • **[API Reference](https://github.com/Abdul-Omira/MLFlowX/tree/main/docs/server-api.md)**

</div>

## ✨ Why MLFlowX?

Modern ML and AI systems require rapid iteration across multiple stages: **data ingestion → feature engineering → training → evaluation → deployment → monitoring**. Existing tools are often rigid, framework-specific, or overcomplicated.

MLFlowX solves this with:
- **Lightweight DAG engine** for composable, reusable pipelines
- **Framework-agnostic** architecture (works with scikit-learn, PyTorch, TensorFlow, Hugging Face, etc.)
- **Simple YAML-based specification** for non-technical stakeholders
- **Pluggable architecture** for custom executors, deployers, and cloud integrations
- **Built-in experiment tracking** with metrics, artifacts, and dashboard
- **Production-ready** with auth, monitoring, and scalability

Perfect for teams that need **flexibility without complexity**.

---

## 🎯 Key Features

| Feature | Details |
|---------|---------|
| **Modular Pipelines** | DAG-based architecture (ingest → preprocess → train → eval → deploy → monitor) |
| **Multi-Framework** | scikit-learn, PyTorch, TensorFlow, Hugging Face, Dask, Ray |
| **Plugin System** | Extensible executors, model wrappers, deployers (SageMaker, TF Serving, TorchServe, Vertex AI) |
| **Experiment Tracking** | Built-in metrics, artifacts, history, and comparison |
| **Web Dashboard** | FastAPI-powered UI with filters, pagination, CSV export, charts |
| **CLI & SDK** | Python API and command-line interface for automation |
| **Enterprise-Ready** | Auth, CORS, rate-limiting, Prometheus `/metrics` endpoint |
| **Cloud Native** | Kubernetes deployment, container support, cloud integrations |

## 🚀 Quick Start

### Installation

```bash
# Basic installation
pip install mlflowx

# With all optional dependencies
pip install mlflowx[all]

# Specific framework support
pip install mlflowx[pytorch,sklearn,huggingface]
```

### 5-Minute Tutorial

1. **Start the dashboard**
   ```bash
   mlflowx server
   # Open http://127.0.0.1:8000/ui
   ```

2. **Run a built-in example**
   ```bash
   python examples/tabular_basic.py
   ```

3. **Create a pipeline from YAML**
   ```bash
   mlflowx new-spec mypipe.yaml
   mlflowx run-spec mypipe.yaml --experiment my-experiment
   ```

4. **Check the CLI**
   ```bash
   mlflowx --help
   ```

### Example: Build a Pipeline in Python

```python
from mlflowx.core import DAG, Node, Pipeline

def load(_):
    return {"X": [[0,1],[1,0]], "y": [1,0]}

def train(inputs):
    class Model:
        def predict(self, X): 
            return [1 if sum(r) >= 1 else 0 for r in X]
    return {"model": Model()}

def evaluate(inputs):
    acc = sum(int(p==t) for p,t in zip(
        inputs["model"].predict(inputs["X"]), 
        inputs["y"]
    )) / len(inputs["y"]) 
    return {"accuracy": acc}

# Build DAG
dag = DAG()
dag.add_node(Node("load", load, outputs={"X","y"}))
dag.add_node(Node("train", train, outputs={"model"}))
dag.add_node(Node("eval", evaluate, outputs={"accuracy"}))
dag.add_edge("load", "train")
dag.add_edge("train", "eval")

# Execute
result = Pipeline(dag).run({})
print(f"Accuracy: {result['accuracy']:.2%}")
```

---

## 📚 Documentation

| Resource | Description |
|----------|-------------|
| [Getting Started](docs/getting-started.md) | Installation, setup, and first pipeline |
| [YAML Spec Schema](docs/spec-schema.md) | Detailed specification format reference |
| [Plugin Guide](docs/plugin-guide.md) | Building custom plugins and extensions |
| [Server API](docs/server-api.md) | REST API reference for the dashboard |
| [Deployment](docs/deployment.md) | Production deployment and Kubernetes |
| [Examples](examples/) | Real-world examples (tabular, text, vision) |

---

## 🔧 Plugin Architecture

MLFlowX's strength lies in its **extensibility**. Build custom plugins for:

- **Model Executors** (Dask, Ray, Spark, custom distributed systems)
- **Model Wrappers** (ONNX, TensorFlow, PyTorch, scikit-learn)
- **Deployers** (SageMaker, TF Serving, TorchServe, Vertex AI, Seldon Core)
- **Cloud Integrations** (AWS, GCP, Azure, Lambda)

See [Plugin Guide](docs/plugin-guide.md) for details and examples.

---

## 💡 Use Cases

### **Data Scientists & ML Engineers**
- Iterate on features, models, and pipelines without rewriting deployment code
- Track experiments and reproducibly run pipelines across teams

### **MLOps Teams**
- Monitor pipelines in production with built-in metrics and dashboards
- Deploy models to multiple targets (SageMaker, TF Serving, Kubernetes)

### **Research Teams**
- Rapidly prototype new architectures and compare results
- Share reproducible pipelines via YAML specs

### **Production Teams**
- Scale pipelines with Dask, Ray, or Kubernetes
- Integrate with monitoring (Prometheus), auth (OAuth), and logging (structured logs)

## 🔐 Security & Configuration

### Environment Variables

```bash
# API Token (protect write endpoints)
export MLFLOWX_API_TOKEN="your-secure-token"

# CORS Configuration
export MLFLOWX_CORS_ALLOW_ALL=1
# OR
export MLFLOWX_CORS_ORIGINS="https://myapp.com,https://dashboard.com"

# Rate Limiting (requires slowapi)
export MLFLOWX_RATE_LIMIT="100/minute"

# Server Configuration
export MLFLOWX_HOST="0.0.0.0"
export MLFLOWX_PORT="8000"
```

### Authentication

- **Token-based auth** for API endpoints
- **OAuth integration** support (via plugins)
- **Role-based access control** (coming soon)

---

## 📊 Comparison with Other Tools

| Tool | DAG | YAML | Dashboard | Tracking | Plugins | Lightweight |
|------|-----|------|-----------|----------|---------|-------------|
| **MLFlowX** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Apache Airflow | ✅ | ⚠️ | ✅ | ❌ | ✅ | ❌ |
| Prefect | ✅ | ⚠️ | ✅ | ✅ | ✅ | ⚠️ |
| Kubeflow | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ |
| MLflow | ❌ | ❌ | ✅ | ✅ | ⚠️ | ✅ |
| Metaflow | ✅ | ❌ | ⚠️ | ✅ | ⚠️ | ✅ |

**MLFlowX shines with lightweight, modular DAG pipelines + built-in ML tracking.**

---

## 🤝 Contributing

We welcome contributions from the community! Whether it's bug reports, feature requests, or code—all help us improve.

- **Report bugs**: [GitHub Issues](https://github.com/Abdul-Omira/MLFlowX/issues)
- **Contribute code**: [CONTRIBUTING.md](CONTRIBUTING.md)
- **Discuss features**: [GitHub Discussions](https://github.com/Abdul-Omira/MLFlowX/discussions)

See [CONTRIBUTING.md](CONTRIBUTING.md) for development setup and guidelines.

---

## 📜 License

MLFlowX is licensed under the **MIT License**. See [LICENSE](LICENSE) for details.

---

## 🎓 Learning Resources

- **Blog Posts** (coming soon)
- **Video Tutorials** (coming soon)
- **Community Forum** (coming soon)

---

## 📞 Support

- 📖 **Documentation**: [docs/](docs/)
- 💬 **GitHub Discussions**: Ask questions and share ideas
- 🐛 **Issues**: Report bugs and request features
- 📧 **Email**: Reach out via [GitHub](https://github.com/Abdul-Omira)

---

## 🌟 Acknowledgments

MLFlowX is built on the shoulders of giants:
- [Pydantic](https://pydantic-ai.jina.ai/) for configuration
- [NetworkX](https://networkx.org/) for DAG operations
- [FastAPI](https://fastapi.tiangolo.com/) for the web dashboard
- [Typer](https://typer.tiangolo.com/) for the CLI

---

<div align="center">

**If you find MLFlowX helpful, please consider giving it a ⭐ on [GitHub](https://github.com/Abdul-Omira/MLFlowX)!**

Made with ❤️ by [Abdulwahab Omira](https://github.com/Abdul-Omira)

**Join the community. Build the future of ML pipelines.**

</div>
