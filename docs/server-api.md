# Server API Reference

Base URL: `/`

- GET `/health`
- GET `/experiments`
- GET `/runs/{experiment}`
  - Query: `tag`, `limit`, `metric_key`, `op` (gt|gte|lt|lte|eq), `value`, `run_id_substr`, `start_from`, `start_to`, `tag_eq=key=value` (repeatable)
- GET `/runs_page/{experiment}`
  - Query: above + `page`, `page_size`
- GET `/run/{experiment}/{run_id}`
- GET `/export/compact/{experiment}`
- GET `/export/csv/{experiment}`
- GET `/dag/preview?path=...`
- POST `/api/run?name=...&experiment=...&retries=...&use_cache=...&backend=...`
- POST `/api/schedules?name=...&experiment=...&interval_sec=...`
- GET `/api/schedules`
- DELETE `/api/schedules/{sid}`

Auth: set env `MLFLOWX_API_TOKEN`; send `Authorization: Bearer <token>` or `X-API-Token: <token>`.
CORS: set `MLFLOWX_CORS_ALLOW_ALL=1` or `MLFLOWX_CORS_ORIGINS=origin1,origin2`.
