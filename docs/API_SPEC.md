# API Spec

Base URL: `http://localhost:8000`. Interactive docs at `/docs` (OpenAPI).

## Assets
| Method | Path | Purpose |
|---|---|---|
| GET | `/api/assets` | list + filter (search, status, category, provider, license_group, file_format, commercial, tag, min/max triangles, min/max size, favorite, sort, offset, limit) |
| GET | `/api/assets/{id}` | full detail (license, tags, components, preview urls) |
| POST | `/api/assets/import` | multipart upload import |
| DELETE | `/api/assets/{id}` | delete asset + files |
| GET | `/api/assets/{id}/manifest` | validated manifest JSON |
| GET | `/api/assets/{id}/components` | component list |
| GET | `/api/assets/{id}/analysis` | latest analysis summary + detail |
| POST | `/api/assets/{id}/reanalyze` | enqueue re-analysis |
| PATCH | `/api/assets/{id}/tags` | add/remove manual tags |
| PATCH | `/api/assets/{id}/license` | correct license (+ history) |

## Resource Discovery
| Method | Path | Purpose |
|---|---|---|
| GET | `/api/providers` | list providers |
| GET | `/api/providers/{id}/health` | provider health |
| POST | `/api/discovery/search` | search a provider |
| GET | `/api/discovery/{external_id}?provider_id=` | external metadata |
| POST | `/api/discovery/import` | apply policy + import/enqueue |
| GET | `/api/discovery/tasks` | import tasks |

## Licenses
| Method | Path | Purpose |
|---|---|---|
| GET | `/api/licenses` | license catalog |
| GET | `/api/licenses/{license_id}` | one license definition |

## Tasks
| Method | Path | Purpose |
|---|---|---|
| GET | `/api/tasks` | list tasks (status, type, pagination) |
| GET | `/api/tasks/{id}` | task detail |
| POST | `/api/tasks/{id}/retry` | retry a failed task |

## System
| Method | Path | Purpose |
|---|---|---|
| GET | `/api/system/health` | health |
| GET | `/api/system/storage` | disk usage |
| GET | `/api/system/statistics` | dashboard stats |

## Static files
`GET /files/{relative-path}` serves previews/thumbnails/manifests from `data/`
(local-dev only).

All request/response bodies are typed with Pydantic (`backend/schemas/api.py`).
