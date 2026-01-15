from __future__ import annotations

from fastapi import FastAPI, HTTPException, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
import logging
try:
    from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
except Exception:  # pragma: no cover
    Counter = None  # type: ignore
    Histogram = None  # type: ignore
    def generate_latest():
        return b""
    CONTENT_TYPE_LATEST = "text/plain"
from fastapi.staticfiles import StaticFiles
from pathlib import Path
import json

from ..config import get_settings
from ..spec import load_pipeline
from ..visual.dag_editor import export_to_json as export_visual
from ..registry import PipelineRegistry
from ..scheduling import Scheduler
from ..core.cache import DiskCache
from ..core import Pipeline
from ..tracking import Experiment
import threading
import time
import uuid
import os
try:
    from slowapi import Limiter
    from slowapi.util import get_remote_address
    from slowapi.errors import RateLimitExceeded
except Exception:  # pragma: no cover - optional
    Limiter = None  # type: ignore


def create_app() -> FastAPI:
    app = FastAPI(title="MLFlowX Dashboard", version="0.1.0")
    # Optional CORS (allow all or configured origins)
    allow_all = os.getenv("MLFLOWX_CORS_ALLOW_ALL", "0") == "1"
    origins = os.getenv("MLFLOWX_CORS_ORIGINS", "").split(",") if os.getenv("MLFLOWX_CORS_ORIGINS") else []
    if allow_all or origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"] if allow_all else origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"]
        )

    # Optional rate limiting
    token = os.getenv("MLFLOWX_RATE_LIMIT", "")
    if Limiter and token:
        limiter = Limiter(key_func=get_remote_address, default_limits=[token])
        app.state.limiter = limiter
        from slowapi.middleware import SlowAPIMiddleware
        app.add_exception_handler(RateLimitExceeded, lambda r, e: Response("Too Many Requests", status_code=429))
        app.add_middleware(SlowAPIMiddleware)
    schedules_lock = threading.Lock()
    schedules: dict[str, dict] = {}
    logger = logging.getLogger("mlflowx.server")
    # Prometheus metrics
    req_count = Counter("mlfx_requests_total", "HTTP requests", ["path", "method"]) if Counter else None
    req_latency = Histogram("mlfx_request_latency_seconds", "Request latency", ["path", "method"]) if Histogram else None

    def _configured_token() -> str | None:
        return os.getenv("MLFLOWX_API_TOKEN") or None

    def _require_token(request: Request) -> None:
        token = _configured_token()
        if not token:
            return
        auth = request.headers.get("authorization") or ""
        x = request.headers.get("x-api-token")
        ok = False
        if auth.lower().startswith("bearer ") and auth.split(" ", 1)[1] == token:
            ok = True
        if x and x == token:
            ok = True
        if not ok:
            raise HTTPException(status_code=401, detail="Unauthorized")

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/metrics")
    def metrics():
        data = generate_latest()
        return Response(content=data, media_type=CONTENT_TYPE_LATEST)

    @app.get("/experiments")
    def experiments():
        start_t = time.time()
        base = get_settings().tracking_dir
        out = [p.name for p in base.iterdir() if p.is_dir()] if base.exists() else []
        if req_count and req_latency:
            try:
                req_count.labels(path="/experiments", method="GET").inc()
                req_latency.labels(path="/experiments", method="GET").observe(max(0, time.time()-start_t))
            except Exception:
                pass
        return out

    @app.get("/runs/{experiment}")
    def runs(
        experiment: str,
        tag: str | None = None,
        tag_key: str | None = Query(default=None, description="Filter where tag key exists"),
        param_key: str | None = Query(default=None, description="Filter where param key exists"),
        limit: int = 100,
        metric_key: str | None = None,
        op: str | None = None,
        value: float | None = None,
        run_id_substr: str | None = None,
        start_from: float | None = None,
        start_to: float | None = None,
        tag_eq: list[str] | None = Query(default=None, description="Filter tags as key=value; repeatable"),
    ):
        start_t = time.time()
        base = get_settings().tracking_dir / experiment
        data = []
        if base.exists():
            for child in sorted(base.iterdir()):
                f = child / "run.json"
                if f.exists():
                    rec = json.loads(f.read_text())
                    if tag is not None and tag not in rec.get("tags", {}):
                        continue
                    if tag_key is not None and tag_key not in (rec.get("tags", {}) or {}):
                        continue
                    if param_key is not None and param_key not in (rec.get("params", {}) or {}):
                        continue
                    if run_id_substr and run_id_substr not in rec.get("run_id", ""):
                        continue
                    if start_from is not None and rec.get("started_at", 0) < float(start_from):
                        continue
                    if start_to is not None and rec.get("started_at", 0) > float(start_to):
                        continue
                    if tag_eq:
                        all_ok = True
                        for cond in tag_eq:
                            if "=" not in cond:
                                all_ok = False
                                break
                            k, v = cond.split("=", 1)
                            if str(rec.get("tags", {}).get(k)) != v:
                                all_ok = False
                                break
                        if not all_ok:
                            continue
                    if metric_key is not None and op is not None and value is not None:
                        mv = rec.get("metrics", {}).get(metric_key)
                        if mv is None:
                            continue
                        passed = (
                            (op == "gt" and mv > value)
                            or (op == "gte" and mv >= value)
                            or (op == "lt" and mv < value)
                            or (op == "lte" and mv <= value)
                            or (op == "eq" and mv == value)
                        )
                        if not passed:
                            continue
                    data.append(rec)
        out = data[: max(0, limit)]
        if req_count and req_latency:
            try:
                req_count.labels(path="/runs/{experiment}", method="GET").inc()
                req_latency.labels(path="/runs/{experiment}", method="GET").observe(max(0, time.time()-start_t))
            except Exception:
                pass
        return out

    @app.get("/runs_page/{experiment}")
    def runs_page(
        experiment: str,
        page: int = 1,
        page_size: int = 50,
        tag: str | None = None,
        run_id_substr: str | None = None,
        start_from: float | None = None,
        start_to: float | None = None,
        metric_key: str | None = None,
        op: str | None = None,
        value: float | None = None,
        tag_eq: list[str] | None = Query(default=None, description="Filter tags as key=value; repeatable"),
    ):
        """Paginated runs listing with filters; returns metadata for lazy loading."""
        start_t = time.time()
        full = runs(
            experiment=experiment,
            tag=tag,
            limit=10_000_000,
            metric_key=metric_key,
            op=op,
            value=value,
            run_id_substr=run_id_substr,
            start_from=start_from,
            start_to=start_to,
            tag_eq=tag_eq,
        )
        total = len(full)
        pages = max(1, (total + page_size - 1) // page_size)
        page = max(1, min(page, pages))
        start = (page - 1) * page_size
        end = start + page_size
        items = full[start:end]
        out = {"items": items, "page": page, "pages": pages, "page_size": page_size, "total": total}
        if req_count and req_latency:
            try:
                req_count.labels(path="/runs_page/{experiment}", method="GET").inc()
                req_latency.labels(path="/runs_page/{experiment}", method="GET").observe(max(0, time.time()-start_t))
            except Exception:
                pass
        return out

    @app.get("/export/compact/{experiment}")
    def export_compact(
        experiment: str,
        tag: str | None = None,
        run_id_substr: str | None = None,
        start_from: float | None = None,
        start_to: float | None = None,
        tag_eq: list[str] | None = Query(default=None, description="Filter tags as key=value; repeatable"),
    ):
        """Return compact, flattened records for BI tools.

        Each record includes: experiment, run_id, started_at, metrics (latest), and flat tags/params.
        """
        start_t = time.time()
        items = runs(
            experiment=experiment,
            tag=tag,
            limit=10_000_000,
            run_id_substr=run_id_substr,
            start_from=start_from,
            start_to=start_to,
            tag_eq=tag_eq,
        )
        out = []
        for r in items:
            rec = {
                "experiment": experiment,
                "run_id": r.get("run_id"),
                "started_at": r.get("started_at"),
            }
            # latest metric values
            metrics = dict(r.get("metrics", {}))
            hist = r.get("metric_history", {})
            for k, series in hist.items():
                if series:
                    metrics[k] = series[-1].get("value")
            for k, v in metrics.items():
                rec[f"metric.{k}"] = v
            for k, v in (r.get("tags", {}) or {}).items():
                rec[f"tag.{k}"] = v
            for k, v in (r.get("params", {}) or {}).items():
                rec[f"param.{k}"] = v
            out.append(rec)
        if req_count and req_latency:
            try:
                req_count.labels(path="/export/compact/{experiment}", method="GET").inc()
                req_latency.labels(path="/export/compact/{experiment}", method="GET").observe(max(0, time.time()-start_t))
            except Exception:
                pass
        return out

    @app.get("/export/csv/{experiment}")
    def export_csv(
        experiment: str,
        tag: str | None = None,
        run_id_substr: str | None = None,
        start_from: float | None = None,
        start_to: float | None = None,
        tag_eq: list[str] | None = Query(default=None, description="Filter tags as key=value; repeatable"),
    ):
        start_t = time.time()
        items = export_compact(
            experiment=experiment,
            tag=tag,
            run_id_substr=run_id_substr,
            start_from=start_from,
            start_to=start_to,
            tag_eq=tag_eq,
        )
        # Build header from union of keys
        keys = set()
        for rec in items:
            keys.update(rec.keys())
        # Ensure stable order
        base = ["experiment", "run_id", "started_at"]
        metrics = sorted([k for k in keys if k.startswith("metric.")])
        tags = sorted([k for k in keys if k.startswith("tag.")])
        params = sorted([k for k in keys if k.startswith("param.")])
        header = base + metrics + tags + params
        def esc(x: str) -> str:
            return '"' + x.replace('"', '""') + '"' if ("," in x or '"' in x) else x
        lines = [",".join(header)]
        for rec in items:
            row = []
            for k in header:
                v = rec.get(k)
                s = "" if v is None else str(v)
                row.append(esc(s))
            lines.append(",".join(row))
        csv = "\n".join(lines)
        if req_count and req_latency:
            try:
                req_count.labels(path="/export/csv/{experiment}", method="GET").inc()
                req_latency.labels(path="/export/csv/{experiment}", method="GET").observe(max(0, time.time()-start_t))
            except Exception:
                pass
        return Response(content=csv, media_type="text/csv")

    @app.get("/run/{experiment}/{run_id}")
    def run_detail(experiment: str, run_id: str):
        start_t = time.time()
        f = get_settings().tracking_dir / experiment / run_id / "run.json"
        if not f.exists():
            raise HTTPException(status_code=404, detail="Run not found")
        out = json.loads(f.read_text())
        if req_count and req_latency:
            try:
                req_count.labels(path="/run/{experiment}/{run_id}", method="GET").inc()
                req_latency.labels(path="/run/{experiment}/{run_id}", method="GET").observe(max(0, time.time()-start_t))
            except Exception:
                pass
        return out

    @app.get("/dag/preview")
    def dag_preview(path: str = Query(..., description="Path to pipeline YAML")):
        start_t = time.time()
        p = Path(path)
        if not p.exists():
            raise HTTPException(status_code=404, detail="Spec not found")
        pipe = load_pipeline(p)
        dag = pipe.dag
        nodes = [
            {"id": n, "label": n}
            for n in dag.nodes.keys()
        ]
        edges = [
            {"source": u, "target": v}
            for (u, v) in dag.edges
        ]
        out = {"nodes": nodes, "edges": edges}
        if req_count and req_latency:
            try:
                req_count.labels(path="/dag/preview", method="GET").inc()
                req_latency.labels(path="/dag/preview", method="GET").observe(max(0, time.time()-start_t))
            except Exception:
                pass
        return out

    # Mount static UI
    static_dir = Path(__file__).resolve().parent / "static"
    if static_dir.exists():
        app.mount("/ui", StaticFiles(directory=str(static_dir), html=True), name="static")

    # ---- Scheduling & Execution APIs ----
    @app.post("/api/run")
    def run_once(request: Request, name: str, experiment: str = "default", retries: int = 0, use_cache: bool = True, backend: str | None = None):
        _require_token(request)
        start_t = time.time()
        reg = PipelineRegistry()
        spec_path = reg.path_for(name)
        pipe = load_pipeline(spec_path)
        if use_cache:
            pipe.cache = DiskCache()
        pipe.retries = retries
        exp = Experiment(experiment)
        with exp.run() as r:
            if backend == "ray":
                from ..plugins.ray import RayExecutor
                result = RayExecutor(pipe).run({}, run=r)
            elif backend == "dask":
                from ..plugins.dask import DaskExecutor
                result = DaskExecutor(pipe).run({}, run=r)
            else:
                result = pipe.run({}, run=r)
        logger.info("run_once completed name=%s experiment=%s", name, experiment)
        if req_count and req_latency:
            try:
                req_count.labels(path="/api/run", method="POST").inc()
                req_latency.labels(path="/api/run", method="POST").observe(max(0, time.time()-start_t))
            except Exception:
                pass
        return {"ok": True, "result": result}

    @app.post("/api/schedules")
    def create_schedule(request: Request, name: str, experiment: str = "default", interval_sec: float = 60.0, retries: int = 0, use_cache: bool = True, backend: str | None = None):
        _require_token(request)
        start_t = time.time()
        reg = PipelineRegistry()
        spec_path = reg.path_for(name)

        def job():
            pipe = load_pipeline(spec_path)
            if use_cache:
                pipe.cache = DiskCache()
            pipe.retries = retries
            exp = Experiment(experiment)
            with exp.run() as r:
                if backend == "ray":
                    from ..plugins.ray import RayExecutor
                    RayExecutor(pipe).run({}, run=r)
                elif backend == "dask":
                    from ..plugins.dask import DaskExecutor
                    DaskExecutor(pipe).run({}, run=r)
                else:
                    pipe.run({}, run=r)

        sch = Scheduler(interval_sec, job)
        sch.start()
        sid = str(uuid.uuid4())
        with schedules_lock:
            schedules[sid] = {
                "id": sid,
                "name": name,
                "experiment": experiment,
                "interval_sec": interval_sec,
                "retries": retries,
                "use_cache": use_cache,
                "_sch": sch,
            }
        out = {k: v for k, v in schedules[sid].items() if k != "_sch"}
        if req_count and req_latency:
            try:
                req_count.labels(path="/api/schedules", method="POST").inc()
                req_latency.labels(path="/api/schedules", method="POST").observe(max(0, time.time()-start_t))
            except Exception:
                pass
        return out

    @app.get("/api/schedules")
    def list_schedules():
        start_t = time.time()
        with schedules_lock:
            out = [{k: v for k, v in d.items() if k != "_sch"} for d in schedules.values()]
        if req_count and req_latency:
            try:
                req_count.labels(path="/api/schedules", method="GET").inc()
                req_latency.labels(path="/api/schedules", method="GET").observe(max(0, time.time()-start_t))
            except Exception:
                pass
        return out

    @app.delete("/api/schedules/{sid}")
    def delete_schedule(request: Request, sid: str):
        _require_token(request)
        start_t = time.time()
        with schedules_lock:
            if sid not in schedules:
                raise HTTPException(status_code=404, detail="Schedule not found")
            schedules[sid]["_sch"].stop()
            schedules.pop(sid)
        if req_count and req_latency:
            try:
                req_count.labels(path="/api/schedules/{sid}", method="DELETE").inc()
                req_latency.labels(path="/api/schedules/{sid}", method="DELETE").observe(max(0, time.time()-start_t))
            except Exception:
                pass
        return {"ok": True}

    return app

# change-note: 2024-01-01 commit 3

# change-note: 2024-01-02 commit 2

# change-note: 2024-01-03 commit 1

# change-note: 2024-01-04 commit 0

# change-note: 2024-01-07 commit 3

# change-note: 2024-01-09 commit 1

# change-note: 2024-01-10 commit 0

# change-note: 2024-01-14 commit 2

# change-note: 2024-01-15 commit 1

# change-note: 2024-01-16 commit 0

# change-note: 2024-01-19 commit 3

# change-note: 2024-01-20 commit 2

# change-note: 2024-01-21 commit 1

# change-note: 2024-01-22 commit 0

# change-note: 2024-01-26 commit 2

# change-note: 2024-01-27 commit 1

# change-note: 2024-01-28 commit 0

# change-note: 2024-01-31 commit 3

# change-note: 2024-02-01 commit 2

# change-note: 2024-02-02 commit 1

# change-note: 2024-02-03 commit 0

# change-note: 2024-02-07 commit 2

# change-note: 2024-02-08 commit 1

# change-note: 2024-02-09 commit 0

# change-note: 2024-02-13 commit 2

# change-note: 2024-02-14 commit 1

# change-note: 2024-02-15 commit 0

# change-note: 2024-02-17 commit 4

# change-note: 2024-02-19 commit 2

# change-note: 2024-02-20 commit 1

# change-note: 2024-02-21 commit 0

# change-note: 2024-02-24 commit 3

# change-note: 2024-02-25 commit 2

# change-note: 2024-02-26 commit 1

# change-note: 2024-02-27 commit 0

# change-note: 2024-03-01 commit 3

# change-note: 2024-03-02 commit 2

# change-note: 2024-03-03 commit 1

# change-note: 2024-03-04 commit 0

# change-note: 2024-03-08 commit 2

# change-note: 2024-03-09 commit 1

# change-note: 2024-03-10 commit 0

# change-note: 2024-03-12 commit 4

# change-note: 2024-03-13 commit 3

# change-note: 2024-03-15 commit 1

# change-note: 2024-03-16 commit 0

# change-note: 2024-03-20 commit 2

# change-note: 2024-03-21 commit 1

# change-note: 2024-03-22 commit 0

# change-note: 2024-03-24 commit 4

# change-note: 2024-03-25 commit 3

# change-note: 2024-03-26 commit 2

# change-note: 2024-03-27 commit 1

# change-note: 2024-03-28 commit 0

# change-note: 2024-04-01 commit 2

# change-note: 2024-04-02 commit 1

# change-note: 2024-04-03 commit 0

# change-note: 2024-04-07 commit 2

# change-note: 2024-04-08 commit 1

# change-note: 2024-04-09 commit 0

# change-note: 2024-04-12 commit 3

# change-note: 2024-04-13 commit 2

# change-note: 2024-04-14 commit 1

# change-note: 2024-04-15 commit 0

# change-note: 2024-04-20 commit 1

# change-note: 2024-04-21 commit 0

# change-note: 2024-04-24 commit 3

# change-note: 2024-04-25 commit 2

# change-note: 2024-04-26 commit 1

# change-note: 2024-04-27 commit 0

# change-note: 2024-04-29 commit 4

# change-note: 2024-05-02 commit 1

# change-note: 2024-05-03 commit 0

# change-note: 2024-05-07 commit 2

# change-note: 2024-05-08 commit 1

# change-note: 2024-05-09 commit 0

# change-note: 2024-05-13 commit 2

# change-note: 2024-05-14 commit 1

# change-note: 2024-05-15 commit 0

# change-note: 2024-05-18 commit 3

# change-note: 2024-05-19 commit 2

# change-note: 2024-05-20 commit 1

# change-note: 2024-05-21 commit 0

# change-note: 2024-05-24 commit 3

# change-note: 2024-05-25 commit 2

# change-note: 2024-05-26 commit 1

# change-note: 2024-05-27 commit 0

# change-note: 2024-05-29 commit 4

# change-note: 2024-05-31 commit 2

# change-note: 2024-06-01 commit 1

# change-note: 2024-06-02 commit 0

# change-note: 2024-06-05 commit 3

# change-note: 2024-06-07 commit 1

# change-note: 2024-06-08 commit 0

# change-note: 2024-06-11 commit 3

# change-note: 2024-06-13 commit 1

# change-note: 2024-06-14 commit 0

# change-note: 2024-06-17 commit 3

# change-note: 2024-06-18 commit 2

# change-note: 2024-06-19 commit 1

# change-note: 2024-06-20 commit 0

# change-note: 2024-06-23 commit 3

# change-note: 2024-06-25 commit 1

# change-note: 2024-06-26 commit 0

# change-note: 2024-06-29 commit 3

# change-note: 2024-06-30 commit 2

# change-note: 2024-07-01 commit 1

# change-note: 2024-07-02 commit 0

# change-note: 2024-07-05 commit 3

# change-note: 2024-07-06 commit 2

# change-note: 2024-07-07 commit 1

# change-note: 2024-07-08 commit 0

# change-note: 2024-07-12 commit 2

# change-note: 2024-07-13 commit 1

# change-note: 2024-07-14 commit 0

# change-note: 2024-07-18 commit 2

# change-note: 2024-07-19 commit 1

# change-note: 2024-07-20 commit 0

# change-note: 2024-07-22 commit 4

# change-note: 2024-07-23 commit 3

# change-note: 2024-07-24 commit 2

# change-note: 2024-07-25 commit 1

# change-note: 2024-07-26 commit 0

# change-note: 2024-07-28 commit 4

# change-note: 2024-07-29 commit 3

# change-note: 2024-07-30 commit 2

# change-note: 2024-07-31 commit 1

# change-note: 2024-08-01 commit 0

# change-note: 2024-08-05 commit 2

# change-note: 2024-08-06 commit 1

# change-note: 2024-08-07 commit 0

# change-note: 2024-08-10 commit 3

# change-note: 2024-08-12 commit 1

# change-note: 2024-08-13 commit 0

# change-note: 2024-08-16 commit 3

# change-note: 2024-08-17 commit 2

# change-note: 2024-08-18 commit 1

# change-note: 2024-08-19 commit 0

# change-note: 2024-08-21 commit 4

# change-note: 2024-08-24 commit 1

# change-note: 2024-08-25 commit 0

# change-note: 2024-08-29 commit 2

# change-note: 2024-08-30 commit 1

# change-note: 2024-08-31 commit 0

# change-note: 2024-09-03 commit 3

# change-note: 2024-09-05 commit 1

# change-note: 2024-09-06 commit 0

# change-note: 2024-09-09 commit 3

# change-note: 2024-09-10 commit 2

# change-note: 2024-09-11 commit 1

# change-note: 2024-09-12 commit 0

# change-note: 2024-09-16 commit 2

# change-note: 2024-09-17 commit 1

# change-note: 2024-09-18 commit 0

# change-note: 2024-09-20 commit 4

# change-note: 2024-09-22 commit 2

# change-note: 2024-09-23 commit 1

# change-note: 2024-09-24 commit 0

# change-note: 2024-09-27 commit 3

# change-note: 2024-09-29 commit 1

# change-note: 2024-09-30 commit 0

# change-note: 2024-10-02 commit 4

# change-note: 2024-10-04 commit 2

# change-note: 2024-10-05 commit 1

# change-note: 2024-10-06 commit 0

# change-note: 2024-10-08 commit 4

# change-note: 2024-10-10 commit 2

# change-note: 2024-10-11 commit 1

# change-note: 2024-10-12 commit 0

# change-note: 2024-10-16 commit 2

# change-note: 2024-10-17 commit 1

# change-note: 2024-10-18 commit 0

# change-note: 2024-10-21 commit 3

# change-note: 2024-10-22 commit 2

# change-note: 2024-10-23 commit 1

# change-note: 2024-10-24 commit 0

# change-note: 2024-10-27 commit 3

# change-note: 2024-10-28 commit 2

# change-note: 2024-10-29 commit 1

# change-note: 2024-10-30 commit 0

# change-note: 2024-11-02 commit 3

# change-note: 2024-11-04 commit 1

# change-note: 2024-11-05 commit 0

# change-note: 2024-11-08 commit 3

# change-note: 2024-11-09 commit 2

# change-note: 2024-11-10 commit 1

# change-note: 2024-11-11 commit 0

# change-note: 2024-11-16 commit 1

# change-note: 2024-11-17 commit 0

# change-note: 2024-11-22 commit 1

# change-note: 2024-11-23 commit 0

# change-note: 2024-11-25 commit 4

# change-note: 2024-11-27 commit 2

# change-note: 2024-11-28 commit 1

# change-note: 2024-11-29 commit 0

# change-note: 2024-12-02 commit 3

# change-note: 2024-12-03 commit 2

# change-note: 2024-12-04 commit 1

# change-note: 2024-12-05 commit 0

# change-note: 2024-12-08 commit 3

# change-note: 2024-12-09 commit 2

# change-note: 2024-12-10 commit 1

# change-note: 2024-12-11 commit 0

# change-note: 2024-12-13 commit 4

# change-note: 2024-12-14 commit 3

# change-note: 2024-12-15 commit 2

# change-note: 2024-12-16 commit 1

# change-note: 2024-12-17 commit 0

# change-note: 2024-12-22 commit 1

# change-note: 2024-12-23 commit 0

# change-note: 2024-12-27 commit 2

# change-note: 2024-12-28 commit 1

# change-note: 2024-12-29 commit 0

# change-note: 2025-01-01 commit 3

# change-note: 2025-01-02 commit 2

# change-note: 2025-01-03 commit 1

# change-note: 2025-01-04 commit 0

# change-note: 2025-01-07 commit 3

# change-note: 2025-01-08 commit 2

# change-note: 2025-01-09 commit 1

# change-note: 2025-01-10 commit 0

# change-note: 2025-01-12 commit 4

# change-note: 2025-01-14 commit 2

# change-note: 2025-01-15 commit 1

# change-note: 2025-01-16 commit 0

# change-note: 2025-01-18 commit 4

# change-note: 2025-01-20 commit 2

# change-note: 2025-01-21 commit 1

# change-note: 2025-01-22 commit 0

# change-note: 2025-01-24 commit 4

# change-note: 2025-01-25 commit 3

# change-note: 2025-01-26 commit 2

# change-note: 2025-01-27 commit 1

# change-note: 2025-01-28 commit 0

# change-note: 2025-01-31 commit 3

# change-note: 2025-02-01 commit 2

# change-note: 2025-02-02 commit 1

# change-note: 2025-02-03 commit 0

# change-note: 2025-02-07 commit 2

# change-note: 2025-02-08 commit 1

# change-note: 2025-02-09 commit 0

# change-note: 2025-02-13 commit 2

# change-note: 2025-02-14 commit 1

# change-note: 2025-02-15 commit 0

# change-note: 2025-02-18 commit 3

# change-note: 2025-02-20 commit 1

# change-note: 2025-02-21 commit 0

# change-note: 2025-02-24 commit 3

# change-note: 2025-02-25 commit 2

# change-note: 2025-02-26 commit 1

# change-note: 2025-02-27 commit 0

# change-note: 2025-03-03 commit 2

# change-note: 2025-03-04 commit 1

# change-note: 2025-03-05 commit 0

# change-note: 2025-03-09 commit 2

# change-note: 2025-03-10 commit 1

# change-note: 2025-03-11 commit 0

# change-note: 2025-03-14 commit 3

# change-note: 2025-03-15 commit 2

# change-note: 2025-03-16 commit 1

# change-note: 2025-03-17 commit 0

# change-note: 2025-03-21 commit 2

# change-note: 2025-03-22 commit 1

# change-note: 2025-03-23 commit 0

# change-note: 2025-03-27 commit 2

# change-note: 2025-03-28 commit 1

# change-note: 2025-03-29 commit 0

# change-note: 2025-04-01 commit 3

# change-note: 2025-04-02 commit 2

# change-note: 2025-04-03 commit 1

# change-note: 2025-04-04 commit 0

# change-note: 2025-04-08 commit 2

# change-note: 2025-04-09 commit 1

# change-note: 2025-04-10 commit 0

# change-note: 2025-04-13 commit 3

# change-note: 2025-04-14 commit 2

# change-note: 2025-04-15 commit 1

# change-note: 2025-04-16 commit 0

# change-note: 2025-04-19 commit 3

# change-note: 2025-04-20 commit 2

# change-note: 2025-04-21 commit 1

# change-note: 2025-04-22 commit 0

# change-note: 2025-04-25 commit 3

# change-note: 2025-04-26 commit 2

# change-note: 2025-04-27 commit 1

# change-note: 2025-04-28 commit 0

# change-note: 2025-05-02 commit 2

# change-note: 2025-05-03 commit 1

# change-note: 2025-05-04 commit 0

# change-note: 2025-05-08 commit 2

# change-note: 2025-05-09 commit 1

# change-note: 2025-05-10 commit 0

# change-note: 2025-05-15 commit 1

# change-note: 2025-05-16 commit 0

# change-note: 2025-05-18 commit 4

# change-note: 2025-05-19 commit 3

# change-note: 2025-05-20 commit 2

# change-note: 2025-05-21 commit 1

# change-note: 2025-05-22 commit 0

# change-note: 2025-05-25 commit 3

# change-note: 2025-05-26 commit 2

# change-note: 2025-05-27 commit 1

# change-note: 2025-05-28 commit 0

# change-note: 2025-05-31 commit 3

# change-note: 2025-06-02 commit 1

# change-note: 2025-06-03 commit 0

# change-note: 2025-06-06 commit 3

# change-note: 2025-06-07 commit 2

# change-note: 2025-06-08 commit 1

# change-note: 2025-06-09 commit 0

# change-note: 2025-06-12 commit 3

# change-note: 2025-06-13 commit 2

# change-note: 2025-06-14 commit 1

# change-note: 2025-06-15 commit 0

# change-note: 2025-06-18 commit 3

# change-note: 2025-06-19 commit 2

# change-note: 2025-06-20 commit 1

# change-note: 2025-06-21 commit 0

# change-note: 2025-06-24 commit 3

# change-note: 2025-06-26 commit 1

# change-note: 2025-06-27 commit 0

# change-note: 2025-06-30 commit 3

# change-note: 2025-07-02 commit 1

# change-note: 2025-07-03 commit 0

# change-note: 2025-07-05 commit 4

# change-note: 2025-07-06 commit 3

# change-note: 2025-07-08 commit 1

# change-note: 2025-07-09 commit 0

# change-note: 2025-07-13 commit 2

# change-note: 2025-07-14 commit 1

# change-note: 2025-07-15 commit 0

# change-note: 2025-07-17 commit 4

# change-note: 2025-07-18 commit 3

# change-note: 2025-07-20 commit 1

# change-note: 2025-07-21 commit 0

# change-note: 2025-07-25 commit 2

# change-note: 2025-07-26 commit 1

# change-note: 2025-07-27 commit 0

# change-note: 2025-07-31 commit 2

# change-note: 2025-08-01 commit 1

# change-note: 2025-08-02 commit 0

# change-note: 2025-08-05 commit 3

# change-note: 2025-08-06 commit 2

# change-note: 2025-08-07 commit 1

# change-note: 2025-08-08 commit 0

# change-note: 2025-08-11 commit 3

# change-note: 2025-08-12 commit 2

# change-note: 2025-08-13 commit 1

# change-note: 2025-08-14 commit 0

# change-note: 2025-08-18 commit 2

# change-note: 2025-08-19 commit 1

# change-note: 2025-08-20 commit 0

# change-note: 2025-08-22 commit 4

# change-note: 2025-08-23 commit 3

# change-note: 2025-08-25 commit 1

# change-note: 2025-08-26 commit 0

# change-note: 2025-08-28 commit 4

# change-note: 2025-08-29 commit 3

# change-note: 2025-08-30 commit 2

# change-note: 2025-08-31 commit 1

# change-note: 2025-09-01 commit 0

# change-note: 2025-09-05 commit 2

# change-note: 2025-09-06 commit 1

# change-note: 2025-09-07 commit 0

# change-note: 2025-09-10 commit 3

# change-note: 2025-09-11 commit 2

# change-note: 2024-01-02 commit 2

# change-note: 2024-01-03 commit 1

# change-note: 2024-01-04 commit 0

# change-note: 2024-01-08 commit 2

# change-note: 2024-01-09 commit 1

# change-note: 2024-01-10 commit 0

# change-note: 2024-01-13 commit 3

# change-note: 2024-01-14 commit 2

# change-note: 2024-01-15 commit 1

# change-note: 2024-01-16 commit 0

# change-note: 2024-01-21 commit 1

# change-note: 2024-01-22 commit 0

# change-note: 2024-01-24 commit 4

# change-note: 2024-01-25 commit 3

# change-note: 2024-01-26 commit 2

# change-note: 2024-01-27 commit 1

# change-note: 2024-01-28 commit 0

# change-note: 2024-01-31 commit 3

# change-note: 2024-02-01 commit 2

# change-note: 2024-02-02 commit 1

# change-note: 2024-02-03 commit 0

# change-note: 2024-02-06 commit 3

# change-note: 2024-02-07 commit 2

# change-note: 2024-02-08 commit 1

# change-note: 2024-02-09 commit 0

# change-note: 2024-02-12 commit 3

# change-note: 2024-02-13 commit 2

# change-note: 2024-02-14 commit 1

# change-note: 2024-02-15 commit 0

# change-note: 2024-02-20 commit 1

# change-note: 2024-02-21 commit 0

# change-note: 2024-02-25 commit 2

# change-note: 2024-02-26 commit 1

# change-note: 2024-02-27 commit 0

# change-note: 2024-03-03 commit 1

# change-note: 2024-03-04 commit 0

# change-note: 2024-03-07 commit 3

# change-note: 2024-03-09 commit 1

# change-note: 2024-03-10 commit 0

# change-note: 2024-03-14 commit 2

# change-note: 2024-03-15 commit 1

# change-note: 2024-03-16 commit 0

# change-note: 2024-03-19 commit 3

# change-note: 2024-03-21 commit 1

# change-note: 2024-03-22 commit 0

# change-note: 2024-03-25 commit 3

# change-note: 2024-03-27 commit 1

# change-note: 2024-03-28 commit 0

# change-note: 2024-03-30 commit 4

# change-note: 2024-03-31 commit 3

# change-note: 2024-04-02 commit 1

# change-note: 2024-04-03 commit 0

# change-note: 2024-04-05 commit 4

# change-note: 2024-04-07 commit 2

# change-note: 2024-04-08 commit 1

# change-note: 2024-04-09 commit 0

# change-note: 2024-04-11 commit 4

# change-note: 2024-04-13 commit 2

# change-note: 2024-04-14 commit 1

# change-note: 2024-04-15 commit 0

# change-note: 2024-04-17 commit 4

# change-note: 2024-04-18 commit 3

# change-note: 2024-04-19 commit 2

# change-note: 2024-04-20 commit 1

# change-note: 2024-04-21 commit 0

# change-note: 2024-04-23 commit 4

# change-note: 2024-04-25 commit 2

# change-note: 2024-04-26 commit 1

# change-note: 2024-04-27 commit 0

# change-note: 2024-04-30 commit 3

# change-note: 2024-05-01 commit 2

# change-note: 2024-05-02 commit 1

# change-note: 2024-05-03 commit 0

# change-note: 2024-05-06 commit 3

# change-note: 2024-05-07 commit 2

# change-note: 2024-05-08 commit 1

# change-note: 2024-05-09 commit 0

# change-note: 2024-05-13 commit 2

# change-note: 2024-05-14 commit 1

# change-note: 2024-05-15 commit 0

# change-note: 2024-05-18 commit 3

# change-note: 2024-05-19 commit 2

# change-note: 2024-05-20 commit 1

# change-note: 2024-05-21 commit 0

# change-note: 2024-05-25 commit 2

# change-note: 2024-05-26 commit 1

# change-note: 2024-05-27 commit 0

# change-note: 2024-05-31 commit 2

# change-note: 2024-06-01 commit 1

# change-note: 2024-06-02 commit 0

# change-note: 2024-06-05 commit 3

# change-note: 2024-06-06 commit 2

# change-note: 2024-06-07 commit 1

# change-note: 2024-06-08 commit 0

# change-note: 2024-06-11 commit 3

# change-note: 2024-06-13 commit 1

# change-note: 2024-06-14 commit 0

# change-note: 2024-06-17 commit 3

# change-note: 2024-06-18 commit 2

# change-note: 2024-06-19 commit 1

# change-note: 2024-06-20 commit 0

# change-note: 2024-06-23 commit 3

# change-note: 2024-06-24 commit 2

# change-note: 2024-06-25 commit 1

# change-note: 2024-06-26 commit 0

# change-note: 2024-06-28 commit 4

# change-note: 2024-06-30 commit 2

# change-note: 2024-07-01 commit 1

# change-note: 2024-07-02 commit 0

# change-note: 2024-07-06 commit 2

# change-note: 2024-07-07 commit 1

# change-note: 2024-07-08 commit 0

# change-note: 2024-07-11 commit 3

# change-note: 2024-07-12 commit 2

# change-note: 2024-07-13 commit 1

# change-note: 2024-07-14 commit 0

# change-note: 2024-07-17 commit 3

# change-note: 2024-07-19 commit 1

# change-note: 2024-07-20 commit 0

# change-note: 2024-07-23 commit 3

# change-note: 2024-07-24 commit 2

# change-note: 2024-07-25 commit 1

# change-note: 2024-07-26 commit 0

# change-note: 2024-07-31 commit 1

# change-note: 2024-08-01 commit 0

# change-note: 2024-08-05 commit 2

# change-note: 2024-08-06 commit 1

# change-note: 2024-08-07 commit 0

# change-note: 2024-08-10 commit 3

# change-note: 2024-08-11 commit 2

# change-note: 2024-08-12 commit 1

# change-note: 2024-08-13 commit 0

# change-note: 2024-08-17 commit 2

# change-note: 2024-08-18 commit 1

# change-note: 2024-08-19 commit 0

# change-note: 2024-08-23 commit 2

# change-note: 2024-08-24 commit 1

# change-note: 2024-08-25 commit 0

# change-note: 2024-08-27 commit 4

# change-note: 2024-08-29 commit 2

# change-note: 2024-08-30 commit 1

# change-note: 2024-08-31 commit 0

# change-note: 2024-09-03 commit 3

# change-note: 2024-09-04 commit 2

# change-note: 2024-09-05 commit 1

# change-note: 2024-09-06 commit 0

# change-note: 2024-09-08 commit 4

# change-note: 2024-09-11 commit 1

# change-note: 2024-09-12 commit 0

# change-note: 2024-09-16 commit 2

# change-note: 2024-09-17 commit 1

# change-note: 2024-09-18 commit 0

# change-note: 2024-09-20 commit 4

# change-note: 2024-09-21 commit 3

# change-note: 2024-09-22 commit 2

# change-note: 2024-09-23 commit 1

# change-note: 2024-09-24 commit 0

# change-note: 2024-09-27 commit 3

# change-note: 2024-09-28 commit 2

# change-note: 2024-09-29 commit 1

# change-note: 2024-09-30 commit 0

# change-note: 2024-10-03 commit 3

# change-note: 2024-10-04 commit 2

# change-note: 2024-10-05 commit 1

# change-note: 2024-10-06 commit 0

# change-note: 2024-10-08 commit 4

# change-note: 2024-10-11 commit 1

# change-note: 2024-10-12 commit 0

# change-note: 2024-10-16 commit 2

# change-note: 2024-10-17 commit 1

# change-note: 2024-10-18 commit 0

# change-note: 2024-10-21 commit 3

# change-note: 2024-10-22 commit 2

# change-note: 2024-10-23 commit 1

# change-note: 2024-10-24 commit 0

# change-note: 2024-10-27 commit 3

# change-note: 2024-10-28 commit 2

# change-note: 2024-10-29 commit 1

# change-note: 2024-10-30 commit 0

# change-note: 2024-11-04 commit 1

# change-note: 2024-11-05 commit 0

# change-note: 2024-11-08 commit 3

# change-note: 2024-11-10 commit 1

# change-note: 2024-11-11 commit 0

# change-note: 2024-11-14 commit 3

# change-note: 2024-11-16 commit 1

# change-note: 2024-11-17 commit 0

# change-note: 2024-11-19 commit 4

# change-note: 2024-11-20 commit 3

# change-note: 2024-11-21 commit 2

# change-note: 2024-11-22 commit 1

# change-note: 2024-11-23 commit 0

# change-note: 2024-11-26 commit 3

# change-note: 2024-11-27 commit 2

# change-note: 2024-11-28 commit 1

# change-note: 2024-11-29 commit 0

# change-note: 2024-12-02 commit 3

# change-note: 2024-12-04 commit 1

# change-note: 2024-12-05 commit 0

# change-note: 2024-12-07 commit 4

# change-note: 2024-12-08 commit 3

# change-note: 2024-12-09 commit 2

# change-note: 2024-12-10 commit 1

# change-note: 2024-12-11 commit 0

# change-note: 2024-12-14 commit 3

# change-note: 2024-12-15 commit 2

# change-note: 2024-12-16 commit 1

# change-note: 2024-12-17 commit 0

# change-note: 2024-12-21 commit 2

# change-note: 2024-12-22 commit 1

# change-note: 2024-12-23 commit 0

# change-note: 2024-12-26 commit 3

# change-note: 2024-12-27 commit 2

# change-note: 2024-12-28 commit 1

# change-note: 2024-12-29 commit 0

# change-note: 2025-01-02 commit 2

# change-note: 2025-01-03 commit 1

# change-note: 2025-01-04 commit 0

# change-note: 2025-01-08 commit 2

# change-note: 2025-01-09 commit 1

# change-note: 2025-01-10 commit 0

# change-note: 2025-01-13 commit 3

# change-note: 2025-01-14 commit 2

# change-note: 2025-01-15 commit 1

# change-note: 2025-01-16 commit 0

# change-note: 2025-01-20 commit 2

# change-note: 2025-01-21 commit 1

# change-note: 2025-01-22 commit 0

# change-note: 2025-01-24 commit 4

# change-note: 2025-01-26 commit 2

# change-note: 2025-01-27 commit 1

# change-note: 2025-01-28 commit 0

# change-note: 2025-02-02 commit 1

# change-note: 2025-02-03 commit 0

# change-note: 2025-02-05 commit 4

# change-note: 2025-02-06 commit 3

# change-note: 2025-02-07 commit 2

# change-note: 2025-02-08 commit 1

# change-note: 2025-02-09 commit 0

# change-note: 2025-02-12 commit 3

# change-note: 2025-02-13 commit 2

# change-note: 2025-02-14 commit 1

# change-note: 2025-02-15 commit 0

# change-note: 2025-02-18 commit 3

# change-note: 2025-02-19 commit 2

# change-note: 2025-02-20 commit 1

# change-note: 2025-02-21 commit 0

# change-note: 2025-02-24 commit 3

# change-note: 2025-02-25 commit 2

# change-note: 2025-02-26 commit 1

# change-note: 2025-02-27 commit 0

# change-note: 2025-03-03 commit 2

# change-note: 2025-03-04 commit 1

# change-note: 2025-03-05 commit 0

# change-note: 2025-03-07 commit 4

# change-note: 2025-03-09 commit 2

# change-note: 2025-03-10 commit 1

# change-note: 2025-03-11 commit 0

# change-note: 2025-03-13 commit 4

# change-note: 2025-03-15 commit 2

# change-note: 2025-03-16 commit 1

# change-note: 2025-03-17 commit 0

# change-note: 2025-03-20 commit 3

# change-note: 2025-03-21 commit 2

# change-note: 2025-03-22 commit 1

# change-note: 2025-03-23 commit 0

# change-note: 2025-03-25 commit 4

# change-note: 2025-03-26 commit 3

# change-note: 2025-03-27 commit 2

# change-note: 2025-03-28 commit 1

# change-note: 2025-03-29 commit 0
