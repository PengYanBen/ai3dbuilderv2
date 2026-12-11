# AI 3D Asset Library — V1

A local-deployment, web-based **3D asset collection, intelligence & management
platform**. It discovers legally-usable open 3D models, records per-asset
licenses, runs an automated **model inspection pipeline** (geometry / topology /
components / materials / spatial graph / connectors / classification /
reconstruction profile), produces a versioned **Asset Manifest**, and lets you
browse, search, filter and preview everything in a browser with an interactive
3D viewer.

> This is a foundation for a future AI 3D World Builder — not a scene generator.

---

## Architecture at a glance

```
frontend/   Next.js + React + TypeScript + Tailwind + three.js (3D viewer)
backend/    FastAPI + SQLAlchemy + Pydantic  (repository-abstracted data access)
  analysis/     the inspection engine (trimesh + numpy + scipy + networkx)
  providers/    pluggable resource-provider adapters (Poly Haven, ambientCG, sample)
  licenses/     license catalog + A–E classifier
  services/     ingestion, analysis, manifest, discovery, statistics, preview
  tasks/        DB-backed queue + background worker
schemas/    asset_manifest_v1.json (JSON Schema) + others
data/       local asset storage (source / normalized / preview / thumbnails / analysis / manifest)
tests/      unit + integration + e2e (pytest)
docs/       architecture, license policy, manifest spec, API spec, provider guide…
```

Key design choices (see `docs/ARCHITECTURE.md`):
- **DB is the source of truth for facts; the manifest is regenerated from the same
  analysis data**, so they never drift.
- **Heavy geometry (vertices, point clouds) lives on disk**, not in DB JSON.
- **Repository layer** isolates the ORM → swapping SQLite for PostgreSQL is a URL change.
- **Providers are isolated adapters** behind a single `ResourceProvider` interface.
- **Analysis never blocks web requests** — it always runs in the background worker.

---

## Prerequisites

- **Python 3.10+** (tested on 3.11)
- **Node.js 18+** (tested on Node 22) and npm
- (optional) PostgreSQL if you want to run beyond the default SQLite
- (optional) Blender for `.blend` analysis (not required for GLB/GLTF/OBJ/STL/PLY)

`trimesh`/`numpy`/`scipy` do the geometry work; **Blender and Open3D are optional**
and detected at runtime — formats we cannot genuinely analyse are reported as
*unsupported with a reason*, never faked.

---

## Quick start (Windows, PowerShell)

### 1. Backend

```powershell
cd ai-3d-asset-library
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt

# copy env template and adjust if needed
copy .env.example .env

# start API (http://localhost:8000 , docs at /docs)
uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

### 2. Frontend (new terminal)

```powershell
cd ai-3d-asset-library\frontend
npm install
npm run dev
# open http://localhost:3000
```

The frontend proxies `/api` and `/files` to `http://localhost:8000`
(configurable via `NEXT_PUBLIC_API_BASE`).

### Start / stop / restart

- **Start**: run the two commands above (backend + frontend).
- **Stop**: press `Ctrl+C` in each terminal.
- **Restart backend**: stop then re-run `uvicorn backend.main:app --reload`.
- **Database**: reset by deleting `data/database/app.db` (SQLite) — recreated on next start.

### macOS / Linux equivalent

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
uvicorn backend.main:app --reload --port 8000
# then in another shell
cd frontend && npm install && npm run dev
```

---

## Try it end-to-end (no network needed)

The app ships an **offline "sample" provider** backed by local test fixtures, so
you can exercise the full discovery → import → analysis → manifest flow without
touching the internet:

1. Open the app → **Discovery** → pick provider **Local Sample (offline)**.
2. Search for e.g. `building` or leave empty, then click **Import** on a result
   whose license badge is group **A** (green).
3. The task runs in the background; when it finishes the asset appears under
   **Assets** with a real 3D preview, components, geometry, spatial graph,
   reconstruction profile and a validated `manifest.json`.

With network available, **Poly Haven** and **ambientCG** providers are live
(real official APIs, CC0). Sketchfab is scaffolded but disabled by default
because it needs a token and per-asset download authorization — the platform
never downloads models whose license/download rights are unclear.

---

## Tests

```bash
pytest -q               # unit + integration + e2e (40 tests)
```

Covers: license classification (A–E), geometry metrics on known shapes,
topology (islands / boundaries / non-manifold), component + spatial analysis,
download safety (SSRF / zip-slip / scheme), manifest JSON-Schema validation,
hash dedup, the REST API, and the full ingestion→analysis→manifest pipeline.

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| `Backend not reachable` on the dashboard | Start the backend on `:8000`; check `NEXT_PUBLIC_API_BASE`. |
| `ModuleNotFoundError: backend` | Run commands from the project root (the dir containing `backend/`). |
| Uploads fail with 413 | File exceeds the 500 MB limit (`A3DL_MAX_DOWNLOAD_BYTES`). |
| A model shows "unsupported" | Its format needs Blender/FBX/USD engine — store it, but analysis is skipped with a reason. |
| Preview fails to load in browser | Ensure `/files` proxy works and the backend served `preview/preview.glb`. |
| Provider search errors | Provider API unreachable / rate-limited; try the offline sample provider. |
| Windows `Activate.ps1` blocked | `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` then retry. |

---

## Documentation

- `docs/ARCHITECTURE.md` — components, data flow, decisions
- `docs/LICENSE_POLICY.md` — A–E license groups & collection policy
- `docs/MANIFEST_SPEC.md` — manifest schema
- `docs/API_SPEC.md` — REST endpoints
- `docs/PROVIDER_INTEGRATION.md` — adding a provider
- `docs/ASSET_ANALYSIS.md` — what each analysis stage computes
- `docs/DEVELOPMENT_PLAN.md` — phased plan & status
- `docs/DEFERRED_ISSUES.md` — known limitations

## License note

License data shown by this platform is **informational only and is not legal
advice**. Always verify the original license for any commercial use.
