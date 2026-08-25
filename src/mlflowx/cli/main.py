from __future__ import annotations

import json
from pathlib import Path

import typer
from rich import print

from ..config import get_settings
from ..registry import PipelineRegistry
from ..server.app import create_app
from ..spec import load_pipeline
from ..tracking import Experiment

app = typer.Typer(help="MLFlowX CLI")


@app.command()
def init() -> None:
    """Initialize local workspace directories."""
    s = get_settings()
    s.ensure_dirs()
    print(f"[green]Initialized[/green] workspace at {s.workdir}")


@app.command()
def run(experiment: str = typer.Option("default", help="Experiment name")) -> None:
    """Run a quick demo job to verify tracking works."""
    exp = Experiment(experiment)
    with exp.run() as r:
        r.log_param("demo", True)
        r.log_metric("accuracy", 0.9)
        print({"run_id": r.run_id, "metrics": r.metrics})


@app.command()
def list_runs(
    experiment: str = typer.Option("default", help="Experiment name"),
    limit: int = typer.Option(100, help="Max runs to show"),
    run_id_substr: str = typer.Option("", help="Filter run_id contains"),
    tag_key: str = typer.Option("", help="Require tag key exists"),
    param_key: str = typer.Option("", help="Require param key exists"),
    export: str = typer.Option("", help="Export path (.json or .csv)"),
) -> None:
    base = get_settings().tracking_dir / experiment
    data = []
    if base.exists():
        for child in sorted(base.iterdir()):
            f = child / "run.json"
            if f.exists():
                rec = json.loads(f.read_text())
                if run_id_substr and run_id_substr not in rec.get("run_id", ""):
                    continue
                if tag_key and tag_key not in (rec.get("tags", {}) or {}):
                    continue
                if param_key and param_key not in (rec.get("params", {}) or {}):
                    continue
                data.append(rec)
    data = data[: max(0, limit)]
    if export:
        p = Path(export)
        if p.suffix.lower() == ".json":
            p.write_text(json.dumps(data, indent=2))
        elif p.suffix.lower() == ".csv":
            # flatten minimal fields
            from csv import DictWriter
            keys = set()
            for r in data:
                keys.update(["run_id", "started_at", "ended_at", "status"])  
            with p.open("w", newline="", encoding="utf-8") as fh:
                w = DictWriter(fh, fieldnames=sorted(keys))
                w.writeheader()
                for r in data:
                    w.writerow({k: r.get(k) for k in w.fieldnames})
        print({"exported": str(p), "count": len(data)})
    else:
        print(data)


@app.command()
def server(host: str = "127.0.0.1", port: int = 8000) -> None:
    """Start the MLFlowX dashboard server."""
    import uvicorn

    uvicorn.run(create_app(), host=host, port=port)


@app.command()
def run_spec(
    path: str,
    experiment: str = typer.Option("default", help="Experiment name"),
    backend: str = typer.Option("local", help="Execution backend: local|ray|dask"),
) -> None:
    """Run a pipeline from a YAML spec file."""
    pipe = load_pipeline(path)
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
        print(result)


@app.command()
def new_spec(path: str) -> None:
    """Scaffold a new pipeline spec YAML."""
    sample = """
    # MLFlowX pipeline spec
    nodes:
      - name: load
        fn: examples.sample:load
        outputs: [X, y]
      - name: train
        fn: examples.sample:train
        outputs: [model]
      - name: eval
        fn: examples.sample:evaluate
        outputs: [accuracy]
    edges:
      - [load, train]
      - [train, eval]
    """.strip()
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(sample)
    print(f"[green]Created[/green] {p}")


@app.command()
def pipeline_register(name: str, path: str) -> None:
    """Register a pipeline spec under a name."""
    reg = PipelineRegistry()
    dest = reg.register(name, Path(path))
    print({"name": name, "path": str(dest)})


@app.command()
def pipeline_remove(name: str) -> None:
    """Remove a registered pipeline by name."""
    reg = PipelineRegistry()
    p = reg.root / f"{name}.yaml"
    if p.exists():
        p.unlink()
        print({"removed": name})
    else:
        print({"removed": False, "reason": "not found"})


@app.command()
def pipeline_list() -> None:
    """List registered pipelines."""
    reg = PipelineRegistry()
    print(reg.list())


@app.command()
def pipeline_run(
    name: str,
    experiment: str = typer.Option("default", help="Experiment name"),
    backend: str = typer.Option("local", help="Execution backend: local|ray|dask"),
) -> None:
    """Run a registered pipeline by name."""
    reg = PipelineRegistry()
    path = reg.path_for(name)
    pipe = load_pipeline(path)
    exp = Experiment(experiment)
    with exp.run() as r:
        if backend == "ray":
            from ..plugins.ray import RayExecutor
            out = RayExecutor(pipe).run({}, run=r)
        elif backend == "dask":
            from ..plugins.dask import DaskExecutor
            out = DaskExecutor(pipe).run({}, run=r)
        else:
            out = pipe.run({}, run=r)
        print(out)


if __name__ == "__main__":
    app()

# change-note: 2024-01-01 commit 2

# change-note: 2024-01-02 commit 1

# change-note: 2024-01-03 commit 0

# change-note: 2024-01-05 commit 4

# change-note: 2024-01-06 commit 3

# change-note: 2024-01-07 commit 2

# change-note: 2024-01-08 commit 1

# change-note: 2024-01-09 commit 0

# change-note: 2024-01-12 commit 3

# change-note: 2024-01-13 commit 2

# change-note: 2024-01-14 commit 1

# change-note: 2024-01-15 commit 0

# change-note: 2024-01-18 commit 3

# change-note: 2024-01-19 commit 2

# change-note: 2024-01-20 commit 1

# change-note: 2024-01-21 commit 0

# change-note: 2024-01-23 commit 4

# change-note: 2024-01-25 commit 2

# change-note: 2024-01-26 commit 1

# change-note: 2024-01-27 commit 0

# change-note: 2024-01-29 commit 4

# change-note: 2024-01-31 commit 2

# change-note: 2024-02-01 commit 1

# change-note: 2024-02-02 commit 0

# change-note: 2024-02-04 commit 4

# change-note: 2024-02-06 commit 2

# change-note: 2024-02-07 commit 1

# change-note: 2024-02-08 commit 0

# change-note: 2024-02-12 commit 2

# change-note: 2024-02-13 commit 1

# change-note: 2024-02-14 commit 0

# change-note: 2024-02-17 commit 3

# change-note: 2024-02-18 commit 2

# change-note: 2024-02-19 commit 1

# change-note: 2024-02-20 commit 0

# change-note: 2024-02-24 commit 2

# change-note: 2024-02-25 commit 1

# change-note: 2024-02-26 commit 0

# change-note: 2024-03-01 commit 2

# change-note: 2024-03-02 commit 1

# change-note: 2024-03-03 commit 0

# change-note: 2024-03-05 commit 4

# change-note: 2024-03-07 commit 2

# change-note: 2024-03-08 commit 1

# change-note: 2024-03-09 commit 0

# change-note: 2024-03-12 commit 3

# change-note: 2024-03-13 commit 2

# change-note: 2024-03-14 commit 1

# change-note: 2024-03-15 commit 0

# change-note: 2024-03-20 commit 1

# change-note: 2024-03-21 commit 0

# change-note: 2024-03-24 commit 3

# change-note: 2024-03-25 commit 2

# change-note: 2024-03-26 commit 1

# change-note: 2024-03-27 commit 0

# change-note: 2024-04-01 commit 1

# change-note: 2024-04-02 commit 0

# change-note: 2024-04-07 commit 1

# change-note: 2024-04-08 commit 0

# change-note: 2024-04-12 commit 2

# change-note: 2024-04-13 commit 1

# change-note: 2024-04-14 commit 0

# change-note: 2024-04-19 commit 1

# change-note: 2024-04-20 commit 0

# change-note: 2024-04-24 commit 2

# change-note: 2024-04-25 commit 1

# change-note: 2024-04-26 commit 0

# change-note: 2024-04-28 commit 4

# change-note: 2024-04-29 commit 3

# change-note: 2024-05-01 commit 1

# change-note: 2024-05-02 commit 0

# change-note: 2024-05-04 commit 4

# change-note: 2024-05-07 commit 1

# change-note: 2024-05-08 commit 0

# change-note: 2024-05-10 commit 4

# change-note: 2024-05-12 commit 2

# change-note: 2024-05-13 commit 1

# change-note: 2024-05-14 commit 0

# change-note: 2024-05-18 commit 2

# change-note: 2024-05-19 commit 1

# change-note: 2024-05-20 commit 0

# change-note: 2024-05-23 commit 3

# change-note: 2024-05-24 commit 2

# change-note: 2024-05-25 commit 1

# change-note: 2024-05-26 commit 0

# change-note: 2024-05-28 commit 4

# change-note: 2024-05-29 commit 3

# change-note: 2024-05-31 commit 1

# change-note: 2024-06-01 commit 0

# change-note: 2024-06-05 commit 2

# change-note: 2024-06-06 commit 1

# change-note: 2024-06-07 commit 0

# change-note: 2024-06-11 commit 2

# change-note: 2024-06-12 commit 1

# change-note: 2024-06-13 commit 0

# change-note: 2024-06-17 commit 2

# change-note: 2024-06-18 commit 1

# change-note: 2024-06-19 commit 0

# change-note: 2024-06-23 commit 2

# change-note: 2024-06-24 commit 1

# change-note: 2024-06-25 commit 0

# change-note: 2024-06-27 commit 4

# change-note: 2024-06-29 commit 2

# change-note: 2024-06-30 commit 1

# change-note: 2024-07-01 commit 0

# change-note: 2024-07-05 commit 2

# change-note: 2024-07-06 commit 1

# change-note: 2024-07-07 commit 0

# change-note: 2024-07-10 commit 3

# change-note: 2024-07-12 commit 1

# change-note: 2024-07-13 commit 0

# change-note: 2024-07-17 commit 2

# change-note: 2024-07-18 commit 1

# change-note: 2024-07-19 commit 0

# change-note: 2024-07-22 commit 3

# change-note: 2024-07-23 commit 2

# change-note: 2024-07-24 commit 1

# change-note: 2024-07-25 commit 0

# change-note: 2024-07-28 commit 3

# change-note: 2024-07-29 commit 2

# change-note: 2024-07-30 commit 1

# change-note: 2024-07-31 commit 0

# change-note: 2024-08-05 commit 1

# change-note: 2024-08-06 commit 0

# change-note: 2024-08-09 commit 3

# change-note: 2024-08-10 commit 2

# change-note: 2024-08-11 commit 1

# change-note: 2024-08-12 commit 0

# change-note: 2024-08-16 commit 2

# change-note: 2024-08-17 commit 1

# change-note: 2024-08-18 commit 0

# change-note: 2024-08-21 commit 3

# change-note: 2024-08-22 commit 2

# change-note: 2024-08-23 commit 1

# change-note: 2024-08-24 commit 0

# change-note: 2024-08-26 commit 4

# change-note: 2024-08-28 commit 2

# change-note: 2024-08-29 commit 1

# change-note: 2024-08-30 commit 0

# change-note: 2024-09-01 commit 4

# change-note: 2024-09-03 commit 2

# change-note: 2024-09-04 commit 1

# change-note: 2024-09-05 commit 0

# change-note: 2024-09-09 commit 2

# change-note: 2024-09-10 commit 1

# change-note: 2024-09-11 commit 0

# change-note: 2024-09-14 commit 3

# change-note: 2024-09-15 commit 2

# change-note: 2024-09-16 commit 1

# change-note: 2024-09-17 commit 0

# change-note: 2024-09-20 commit 3

# change-note: 2024-09-22 commit 1

# change-note: 2024-09-23 commit 0

# change-note: 2024-09-25 commit 4

# change-note: 2024-09-27 commit 2

# change-note: 2024-09-28 commit 1

# change-note: 2024-09-29 commit 0

# change-note: 2024-10-02 commit 3

# change-note: 2024-10-03 commit 2

# change-note: 2024-10-04 commit 1

# change-note: 2024-10-05 commit 0

# change-note: 2024-10-08 commit 3

# change-note: 2024-10-10 commit 1

# change-note: 2024-10-11 commit 0

# change-note: 2024-10-15 commit 2

# change-note: 2024-10-16 commit 1

# change-note: 2024-10-17 commit 0

# change-note: 2024-10-21 commit 2

# change-note: 2024-10-22 commit 1

# change-note: 2024-10-23 commit 0

# change-note: 2024-10-26 commit 3

# change-note: 2024-10-27 commit 2

# change-note: 2024-10-28 commit 1

# change-note: 2024-10-29 commit 0

# change-note: 2024-11-01 commit 3

# change-note: 2024-11-02 commit 2

# change-note: 2024-11-03 commit 1

# change-note: 2024-11-04 commit 0

# change-note: 2024-11-06 commit 4

# change-note: 2024-11-08 commit 2

# change-note: 2024-11-09 commit 1

# change-note: 2024-11-10 commit 0

# change-note: 2024-11-14 commit 2

# change-note: 2024-11-15 commit 1

# change-note: 2024-11-16 commit 0

# change-note: 2024-11-21 commit 1

# change-note: 2024-11-22 commit 0

# change-note: 2024-11-25 commit 3

# change-note: 2024-11-27 commit 1

# change-note: 2024-11-28 commit 0

# change-note: 2024-12-01 commit 3

# change-note: 2024-12-02 commit 2

# change-note: 2024-12-03 commit 1

# change-note: 2024-12-04 commit 0

# change-note: 2024-12-08 commit 2

# change-note: 2024-12-09 commit 1

# change-note: 2024-12-10 commit 0

# change-note: 2024-12-13 commit 3

# change-note: 2024-12-14 commit 2

# change-note: 2024-12-15 commit 1

# change-note: 2024-12-16 commit 0

# change-note: 2024-12-18 commit 4

# change-note: 2024-12-21 commit 1

# change-note: 2024-12-22 commit 0

# change-note: 2024-12-27 commit 1

# change-note: 2024-12-28 commit 0

# change-note: 2024-12-31 commit 3

# change-note: 2025-01-01 commit 2

# change-note: 2025-01-02 commit 1

# change-note: 2025-01-03 commit 0

# change-note: 2025-01-05 commit 4

# change-note: 2025-01-07 commit 2

# change-note: 2025-01-08 commit 1

# change-note: 2025-01-09 commit 0

# change-note: 2025-01-12 commit 3

# change-note: 2025-01-14 commit 1

# change-note: 2025-01-15 commit 0

# change-note: 2025-01-17 commit 4

# change-note: 2025-01-18 commit 3

# change-note: 2025-01-19 commit 2

# change-note: 2025-01-20 commit 1

# change-note: 2025-01-21 commit 0

# change-note: 2025-01-24 commit 3

# change-note: 2025-01-25 commit 2

# change-note: 2025-01-26 commit 1

# change-note: 2025-01-27 commit 0

# change-note: 2025-01-31 commit 2

# change-note: 2025-02-01 commit 1

# change-note: 2025-02-02 commit 0

# change-note: 2025-02-05 commit 3

# change-note: 2025-02-07 commit 1

# change-note: 2025-02-08 commit 0

# change-note: 2025-02-11 commit 3

# change-note: 2025-02-13 commit 1

# change-note: 2025-02-14 commit 0

# change-note: 2025-02-16 commit 4

# change-note: 2025-02-18 commit 2

# change-note: 2025-02-19 commit 1

# change-note: 2025-02-20 commit 0

# change-note: 2025-02-24 commit 2

# change-note: 2025-02-25 commit 1

# change-note: 2025-02-26 commit 0

# change-note: 2025-03-02 commit 2

# change-note: 2025-03-03 commit 1

# change-note: 2025-03-04 commit 0

# change-note: 2025-03-08 commit 2

# change-note: 2025-03-09 commit 1

# change-note: 2025-03-10 commit 0

# change-note: 2025-03-14 commit 2

# change-note: 2025-03-15 commit 1

# change-note: 2025-03-16 commit 0

# change-note: 2025-03-20 commit 2

# change-note: 2025-03-21 commit 1

# change-note: 2025-03-22 commit 0

# change-note: 2025-03-26 commit 2

# change-note: 2025-03-27 commit 1

# change-note: 2025-03-28 commit 0

# change-note: 2025-03-31 commit 3

# change-note: 2025-04-01 commit 2

# change-note: 2025-04-02 commit 1

# change-note: 2025-04-03 commit 0

# change-note: 2025-04-08 commit 1

# change-note: 2025-04-09 commit 0

# change-note: 2025-04-13 commit 2

# change-note: 2025-04-14 commit 1

# change-note: 2025-04-15 commit 0

# change-note: 2025-04-18 commit 3

# change-note: 2025-04-19 commit 2

# change-note: 2025-04-20 commit 1

# change-note: 2025-04-21 commit 0

# change-note: 2025-04-25 commit 2

# change-note: 2025-04-26 commit 1

# change-note: 2025-04-27 commit 0

# change-note: 2025-04-30 commit 3

# change-note: 2025-05-02 commit 1

# change-note: 2025-05-03 commit 0

# change-note: 2025-05-05 commit 4

# change-note: 2025-05-06 commit 3

# change-note: 2025-05-07 commit 2

# change-note: 2025-05-08 commit 1

# change-note: 2025-05-09 commit 0

# change-note: 2025-05-13 commit 2

# change-note: 2025-05-14 commit 1

# change-note: 2025-05-15 commit 0

# change-note: 2025-05-17 commit 4

# change-note: 2025-05-18 commit 3

# change-note: 2025-05-19 commit 2

# change-note: 2025-05-20 commit 1

# change-note: 2025-05-21 commit 0

# change-note: 2025-05-24 commit 3

# change-note: 2025-05-25 commit 2

# change-note: 2025-05-26 commit 1

# change-note: 2025-05-27 commit 0

# change-note: 2025-05-30 commit 3

# change-note: 2025-05-31 commit 2

# change-note: 2025-06-01 commit 1

# change-note: 2025-06-02 commit 0

# change-note: 2025-06-06 commit 2

# change-note: 2025-06-07 commit 1

# change-note: 2025-06-08 commit 0

# change-note: 2025-06-10 commit 4

# change-note: 2025-06-12 commit 2

# change-note: 2025-06-13 commit 1

# change-note: 2025-06-14 commit 0

# change-note: 2025-06-17 commit 3

# change-note: 2025-06-18 commit 2

# change-note: 2025-06-19 commit 1

# change-note: 2025-06-20 commit 0

# change-note: 2025-06-24 commit 2

# change-note: 2025-06-25 commit 1

# change-note: 2025-06-26 commit 0

# change-note: 2025-06-29 commit 3

# change-note: 2025-06-30 commit 2

# change-note: 2025-07-01 commit 1

# change-note: 2025-07-02 commit 0

# change-note: 2025-07-05 commit 3

# change-note: 2025-07-06 commit 2

# change-note: 2025-07-07 commit 1

# change-note: 2025-07-08 commit 0

# change-note: 2025-07-12 commit 2

# change-note: 2025-07-13 commit 1

# change-note: 2025-07-14 commit 0

# change-note: 2025-07-17 commit 3

# change-note: 2025-07-18 commit 2

# change-note: 2025-07-19 commit 1

# change-note: 2025-07-20 commit 0

# change-note: 2025-07-25 commit 1

# change-note: 2025-07-26 commit 0

# change-note: 2025-07-31 commit 1

# change-note: 2025-08-01 commit 0

# change-note: 2025-08-05 commit 2

# change-note: 2025-08-06 commit 1

# change-note: 2025-08-07 commit 0

# change-note: 2025-08-11 commit 2

# change-note: 2025-08-12 commit 1

# change-note: 2025-08-13 commit 0

# change-note: 2025-08-16 commit 3

# change-note: 2025-08-18 commit 1

# change-note: 2025-08-19 commit 0

# change-note: 2025-08-22 commit 3

# change-note: 2025-08-23 commit 2

# change-note: 2025-08-24 commit 1

# change-note: 2025-08-25 commit 0

# change-note: 2025-08-28 commit 3

# change-note: 2025-08-29 commit 2

# change-note: 2025-08-30 commit 1

# change-note: 2025-08-31 commit 0

# change-note: 2025-09-04 commit 2

# change-note: 2025-09-05 commit 1

# change-note: 2025-09-06 commit 0

# change-note: 2025-09-10 commit 2

# change-note: 2025-09-11 commit 1

# change-note: 2024-01-02 commit 1

# change-note: 2024-01-03 commit 0

# change-note: 2024-01-05 commit 4

# change-note: 2024-01-07 commit 2

# change-note: 2024-01-08 commit 1

# change-note: 2024-01-09 commit 0

# change-note: 2024-01-11 commit 4

# change-note: 2024-01-13 commit 2

# change-note: 2024-01-14 commit 1

# change-note: 2024-01-15 commit 0

# change-note: 2024-01-20 commit 1

# change-note: 2024-01-21 commit 0

# change-note: 2024-01-24 commit 3

# change-note: 2024-01-25 commit 2

# change-note: 2024-01-26 commit 1

# change-note: 2024-01-27 commit 0

# change-note: 2024-01-31 commit 2

# change-note: 2024-02-01 commit 1

# change-note: 2024-02-02 commit 0

# change-note: 2024-02-04 commit 4

# change-note: 2024-02-05 commit 3

# change-note: 2024-02-06 commit 2

# change-note: 2024-02-07 commit 1

# change-note: 2024-02-08 commit 0

# change-note: 2024-02-10 commit 4

# change-note: 2024-02-12 commit 2

# change-note: 2024-02-13 commit 1

# change-note: 2024-02-14 commit 0

# change-note: 2024-02-18 commit 2

# change-note: 2024-02-19 commit 1

# change-note: 2024-02-20 commit 0

# change-note: 2024-02-25 commit 1

# change-note: 2024-02-26 commit 0

# change-note: 2024-03-02 commit 1

# change-note: 2024-03-03 commit 0

# change-note: 2024-03-06 commit 3

# change-note: 2024-03-07 commit 2

# change-note: 2024-03-08 commit 1

# change-note: 2024-03-09 commit 0

# change-note: 2024-03-12 commit 3

# change-note: 2024-03-14 commit 1

# change-note: 2024-03-15 commit 0

# change-note: 2024-03-19 commit 2

# change-note: 2024-03-20 commit 1

# change-note: 2024-03-21 commit 0

# change-note: 2024-03-24 commit 3

# change-note: 2024-03-25 commit 2

# change-note: 2024-03-26 commit 1

# change-note: 2024-03-27 commit 0

# change-note: 2024-03-29 commit 4

# change-note: 2024-03-30 commit 3

# change-note: 2024-03-31 commit 2

# change-note: 2024-04-01 commit 1

# change-note: 2024-04-02 commit 0

# change-note: 2024-04-05 commit 3

# change-note: 2024-04-06 commit 2

# change-note: 2024-04-07 commit 1

# change-note: 2024-04-08 commit 0

# change-note: 2024-04-11 commit 3

# change-note: 2024-04-13 commit 1

# change-note: 2024-04-14 commit 0

# change-note: 2024-04-17 commit 3

# change-note: 2024-04-18 commit 2

# change-note: 2024-04-19 commit 1

# change-note: 2024-04-20 commit 0

# change-note: 2024-04-23 commit 3

# change-note: 2024-04-25 commit 1

# change-note: 2024-04-26 commit 0

# change-note: 2024-04-29 commit 3

# change-note: 2024-04-30 commit 2

# change-note: 2024-05-01 commit 1

# change-note: 2024-05-02 commit 0

# change-note: 2024-05-06 commit 2

# change-note: 2024-05-07 commit 1

# change-note: 2024-05-08 commit 0

# change-note: 2024-05-12 commit 2

# change-note: 2024-05-13 commit 1

# change-note: 2024-05-14 commit 0

# change-note: 2024-05-17 commit 3

# change-note: 2024-05-18 commit 2

# change-note: 2024-05-19 commit 1

# change-note: 2024-05-20 commit 0

# change-note: 2024-05-25 commit 1

# change-note: 2024-05-26 commit 0

# change-note: 2024-05-28 commit 4

# change-note: 2024-05-31 commit 1

# change-note: 2024-06-01 commit 0

# change-note: 2024-06-03 commit 4

# change-note: 2024-06-05 commit 2

# change-note: 2024-06-06 commit 1

# change-note: 2024-06-07 commit 0

# change-note: 2024-06-11 commit 2

# change-note: 2024-06-12 commit 1

# change-note: 2024-06-13 commit 0

# change-note: 2024-06-17 commit 2

# change-note: 2024-06-18 commit 1

# change-note: 2024-06-19 commit 0

# change-note: 2024-06-23 commit 2

# change-note: 2024-06-24 commit 1

# change-note: 2024-06-25 commit 0

# change-note: 2024-06-28 commit 3

# change-note: 2024-06-30 commit 1

# change-note: 2024-07-01 commit 0

# change-note: 2024-07-06 commit 1

# change-note: 2024-07-07 commit 0

# change-note: 2024-07-11 commit 2

# change-note: 2024-07-12 commit 1

# change-note: 2024-07-13 commit 0

# change-note: 2024-07-17 commit 2

# change-note: 2024-07-18 commit 1

# change-note: 2024-07-19 commit 0

# change-note: 2024-07-22 commit 3

# change-note: 2024-07-23 commit 2

# change-note: 2024-07-24 commit 1

# change-note: 2024-07-25 commit 0

# change-note: 2024-07-28 commit 3

# change-note: 2024-07-30 commit 1

# change-note: 2024-07-31 commit 0

# change-note: 2024-08-03 commit 3

# change-note: 2024-08-05 commit 1

# change-note: 2024-08-06 commit 0

# change-note: 2024-08-10 commit 2

# change-note: 2024-08-11 commit 1

# change-note: 2024-08-12 commit 0

# change-note: 2024-08-15 commit 3

# change-note: 2024-08-17 commit 1

# change-note: 2024-08-18 commit 0

# change-note: 2024-08-22 commit 2

# change-note: 2024-08-23 commit 1

# change-note: 2024-08-24 commit 0

# change-note: 2024-08-27 commit 3

# change-note: 2024-08-29 commit 1

# change-note: 2024-08-30 commit 0

# change-note: 2024-09-01 commit 4

# change-note: 2024-09-02 commit 3

# change-note: 2024-09-03 commit 2

# change-note: 2024-09-04 commit 1

# change-note: 2024-09-05 commit 0

# change-note: 2024-09-08 commit 3

# change-note: 2024-09-10 commit 1

# change-note: 2024-09-11 commit 0

# change-note: 2024-09-16 commit 1

# change-note: 2024-09-17 commit 0

# change-note: 2024-09-19 commit 4

# change-note: 2024-09-20 commit 3

# change-note: 2024-09-21 commit 2

# change-note: 2024-09-22 commit 1

# change-note: 2024-09-23 commit 0

# change-note: 2024-09-27 commit 2

# change-note: 2024-09-28 commit 1

# change-note: 2024-09-29 commit 0

# change-note: 2024-10-02 commit 3

# change-note: 2024-10-03 commit 2

# change-note: 2024-10-04 commit 1

# change-note: 2024-10-05 commit 0

# change-note: 2024-10-08 commit 3

# change-note: 2024-10-09 commit 2

# change-note: 2024-10-10 commit 1

# change-note: 2024-10-11 commit 0

# change-note: 2024-10-16 commit 1

# change-note: 2024-10-17 commit 0

# change-note: 2024-10-21 commit 2

# change-note: 2024-10-22 commit 1

# change-note: 2024-10-23 commit 0

# change-note: 2024-10-27 commit 2

# change-note: 2024-10-28 commit 1

# change-note: 2024-10-29 commit 0

# change-note: 2024-11-03 commit 1

# change-note: 2024-11-04 commit 0

# change-note: 2024-11-08 commit 2

# change-note: 2024-11-09 commit 1

# change-note: 2024-11-10 commit 0

# change-note: 2024-11-13 commit 3

# change-note: 2024-11-14 commit 2

# change-note: 2024-11-15 commit 1

# change-note: 2024-11-16 commit 0

# change-note: 2024-11-19 commit 3

# change-note: 2024-11-20 commit 2

# change-note: 2024-11-21 commit 1

# change-note: 2024-11-22 commit 0

# change-note: 2024-11-25 commit 3

# change-note: 2024-11-26 commit 2

# change-note: 2024-11-27 commit 1

# change-note: 2024-11-28 commit 0

# change-note: 2024-11-30 commit 4

# change-note: 2024-12-02 commit 2

# change-note: 2024-12-03 commit 1

# change-note: 2024-12-04 commit 0

# change-note: 2024-12-07 commit 3

# change-note: 2024-12-08 commit 2

# change-note: 2024-12-09 commit 1

# change-note: 2024-12-10 commit 0

# change-note: 2024-12-13 commit 3

# change-note: 2024-12-14 commit 2

# change-note: 2024-12-15 commit 1

# change-note: 2024-12-16 commit 0

# change-note: 2024-12-18 commit 4

# change-note: 2024-12-19 commit 3

# change-note: 2024-12-20 commit 2

# change-note: 2024-12-21 commit 1

# change-note: 2024-12-22 commit 0

# change-note: 2024-12-25 commit 3

# change-note: 2024-12-26 commit 2

# change-note: 2024-12-27 commit 1

# change-note: 2024-12-28 commit 0

# change-note: 2025-01-02 commit 1

# change-note: 2025-01-03 commit 0

# change-note: 2025-01-08 commit 1

# change-note: 2025-01-09 commit 0

# change-note: 2025-01-13 commit 2

# change-note: 2025-01-14 commit 1

# change-note: 2025-01-15 commit 0

# change-note: 2025-01-20 commit 1

# change-note: 2025-01-21 commit 0

# change-note: 2025-01-24 commit 3

# change-note: 2025-01-25 commit 2

# change-note: 2025-01-26 commit 1

# change-note: 2025-01-27 commit 0

# change-note: 2025-01-31 commit 2

# change-note: 2025-02-01 commit 1

# change-note: 2025-02-02 commit 0

# change-note: 2025-02-05 commit 3

# change-note: 2025-02-06 commit 2

# change-note: 2025-02-07 commit 1

# change-note: 2025-02-08 commit 0

# change-note: 2025-02-12 commit 2

# change-note: 2025-02-13 commit 1

# change-note: 2025-02-14 commit 0

# change-note: 2025-02-18 commit 2

# change-note: 2025-02-19 commit 1

# change-note: 2025-02-20 commit 0

# change-note: 2025-02-24 commit 2

# change-note: 2025-02-25 commit 1

# change-note: 2025-02-26 commit 0

# change-note: 2025-03-02 commit 2

# change-note: 2025-03-03 commit 1

# change-note: 2025-03-04 commit 0

# change-note: 2025-03-07 commit 3

# change-note: 2025-03-09 commit 1

# change-note: 2025-03-10 commit 0

# change-note: 2025-03-13 commit 3

# change-note: 2025-03-14 commit 2

# change-note: 2025-03-15 commit 1

# change-note: 2025-03-16 commit 0

# change-note: 2025-03-18 commit 4

# change-note: 2025-03-19 commit 3

# change-note: 2025-03-20 commit 2

# change-note: 2025-03-21 commit 1

# change-note: 2025-03-22 commit 0

# change-note: 2025-03-25 commit 3

# change-note: 2025-03-26 commit 2

# change-note: 2025-03-27 commit 1

# change-note: 2025-03-28 commit 0

# change-note: 2025-03-30 commit 4
