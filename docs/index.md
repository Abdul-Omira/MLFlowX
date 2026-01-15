# MLFlowX Documentation

Welcome to **MLFlowX** — the modern, modular, and hyper-extensible ML pipeline toolkit designed for data scientists, ML engineers, and MLOps teams.

MLFlowX combines the power of **directed acyclic graph (DAG) execution**, **experiment tracking**, and **cloud deployment** into a single, lightweight framework. Whether you're prototyping in Jupyter or deploying to production Kubernetes clusters, MLFlowX adapts to your workflow.

## 📋 Quick Navigation

### Getting Started
- **[Installation & Setup](getting-started.md)** — Install MLFlowX and run your first pipeline in 5 minutes
- **[Architecture Overview](getting-started.md#architecture)** — Understand how MLFlowX works under the hood
- **[Your First Pipeline](getting-started.md#your-first-pipeline)** — Build a simple end-to-end pipeline

### Core Concepts
- **[YAML Specification](spec-schema.md)** — Define pipelines declaratively without code
- **[DAG Pipelines](spec-schema.md#dag)** — Design complex, reusable workflows
- **[Node Types](spec-schema.md#nodes)** — Data processing, training, evaluation, and deployment nodes
- **[Plugin System](plugin-guide.md)** — Extend MLFlowX with custom executors, model wrappers, and deployers

### Production Deployment
- **[Deployment Guide](deployment.md)** — Deploy to Docker, Kubernetes, or serverless platforms
- **[Server API Reference](server-api.md)** — REST API for the MLFlowX dashboard and automation
- **[Security & Auth](getting-started.md#security)** — Token-based auth, CORS, and rate limiting
- **[Monitoring & Metrics](server-api.md#metrics)** — Prometheus-compatible metrics endpoint

### Learning & Examples
- **[Examples](../examples/)** — Real-world pipelines for tabular, text, and vision data
- **[Plugin Development Guide](plugin-guide.md)** — Create custom plugins for your unique needs
- **[CLI Reference](../README.md#-quick-start)** — Command-line interface documentation

---

## 🎯 Common Workflows

### "I want to build a quick ML pipeline"
→ See [Getting Started](getting-started.md) + [Examples](../examples/)

### "I need to deploy my model to production"
→ See [Deployment Guide](deployment.md) + [Plugin Guide](plugin-guide.md)

### "I want to track experiments and compare results"
→ See [YAML Spec](spec-schema.md) + [Server API](server-api.md)

### "I need custom integrations (Spark, Kubernetes, cloud services)"
→ See [Plugin Development](plugin-guide.md)

### "I want to scale pipelines with Ray or Dask"
→ See [Plugin Guide](plugin-guide.md#distributed-execution)

---

## 🔗 Related Resources

- **[GitHub Repository](https://github.com/Abdul-Omira/MLFlowX)** — Source code, issues, discussions
- **[PyPI Package](https://pypi.org/project/mlflowx/)** — Installation and version info
- **[Contributing Guide](../CONTRIBUTING.md)** — How to contribute to MLFlowX
- **[Code of Conduct](../CODE_OF_CONDUCT.md)** — Community guidelines
- **[License](../LICENSE)** — MIT License

