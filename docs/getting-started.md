# Getting Started

Install in editable mode:

```
pip install -e .[all]
```

Initialize workspace:

```
mlflowx init
```

Run demo tracking:

```
mlflowx run --experiment demo
```

Create and run a pipeline spec:

```
mlflowx new-spec pipeline.yaml
mlflowx run-spec pipeline.yaml --experiment demo
```

Server CSV Export and Filters
- The dashboard supports server-side filtering and CSV export for BI tools.
- Endpoint: `/export/csv/{experiment}` with optional query params:
  - `run_id_substr`, `start_from`, `start_to`, `tag`, repeated `tag_eq=key=value`, and `metric_key/op/value`.
- Example: `curl 'http://127.0.0.1:8000/export/csv/demo?tag_eq=env=prod&run_id_substr=abc' -o runs.csv`

API Tokens for Write Endpoints
- Protect POST/DELETE endpoints by setting `MLFLOWX_API_TOKEN` before starting the server.
- UI: Enter your token in the Settings card (“API Token”) — it’s stored locally and sent as `Authorization: Bearer <token>` for run/schedule actions.
- CLI/curl example:
  - `export MLFLOWX_API_TOKEN=secret123`
  - `curl -X POST 'http://127.0.0.1:8000/api/run?name=mypipe&experiment=demo' -H 'Authorization: Bearer secret123'`
