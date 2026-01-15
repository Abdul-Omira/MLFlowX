# Deployment

## Docker

Build:

```bash
docker build -t your-docker/mlflowx:latest .
```

Run:

```bash
docker run -p 8000:8000 \
  -e MLFLOWX_WORKDIR=/data/.mlflowx \
  -e MLFLOWX_API_TOKEN=changeme \
  -v $PWD/data:/data \
  your-docker/mlflowx:latest
```

## Kubernetes

See `deploy/k8s/server-deployment.yaml`. Add:
- Readiness and liveness probes on `/health`
- Resource requests/limits
- PersistentVolumeClaim mounted to `/data`
- Ingress as needed

Env vars:
- `MLFLOWX_WORKDIR` (default `.mlflowx`)
- `MLFLOWX_TRACKING_DIR`
- `MLFLOWX_ARTIFACTS_DIR`
- `MLFLOWX_API_TOKEN`
- `MLFLOWX_CORS_ALLOW_ALL` / `MLFLOWX_CORS_ORIGINS`
