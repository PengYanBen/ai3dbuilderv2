# Architecture

## Layers

```
┌──────────────────────────────────────────────────────────────┐
│ Frontend (Next.js/React/TS/Tailwind, three.js viewer)         │
│   Dashboard · Asset Browser · Asset Detail(3D) · Discovery    │
└───────────────▲──────────────────────────────────────────────┘
                │ REST /api/*  (rewrites to backend), /files/*
┌───────────────┴──────────────────────────────────────────────┐
│ API (FastAPI routers)  →  Services  →  Repositories  →  ORM   │
│   assets · discovery · providers · licenses · tasks · system  │
├──────────────────────────────────────────────────────────────┤
│ Services      ingestion · analysis · manifest · discovery ·   │
│               statistics · preview · storage                  │
├──────────────────────────────────────────────────────────────┤
│ Analysis engine   model_io → geometry/topology/components/    │
│                   materials/spatial/connectors/classification/│
│                   reconstruction  (orchestrated by inspection)│
├──────────────────────────────────────────────────────────────┤
│ Providers     base(ResourceProvider) + registry + PolyHaven +  │
│               ambientCG + sample(offline)                     │
├──────────────────────────────────────────────────────────────┤
│ Tasks         DB queue + single background worker thread      │
└───────────────▲──────────────────────────────────────────────┘
                │
        SQLite/PostgreSQL           Local filesystem (data/)
```

## Data flow (import → analysis)

1. **Discovery** searches a provider and returns candidates with a
   classification (`A–E`) + a decision (`auto_import` / `manual_review` / `blocked`).
2. **Import** (auto) enqueues an `asset_import` task.
3. The **worker** downloads the asset (SSRF/size guarded), resolves a loadable
   model file, calls **IngestionService** (sha256 dedup + source stored under
   `data/assets/{id}/source/`, licence record written), then **AnalysisService**.
4. **AnalysisService** runs `inspect_model`, persists components/materials/
   spatial-relations/connectors, writes the heavy detail JSON, generates a
   preview GLB + thumbnail, builds & validates `manifest.json`, and updates the
   `Asset` row. Web requests never block on this.

## Key decisions

- **Manifest regenerated from the same analysis data as the DB** → no drift.
  The manifest is the portable artifact for future agents / MCP / procedural
  modelling.
- **Heavy geometry on disk, not in DB** (DB stores summaries + paths).
- **Repository abstraction** — business code depends only on repositories, so
  swapping SQLite→PostgreSQL is a `A3DL_DATABASE_URL` change.
- **Provider adapters isolated** behind `ResourceProvider`; new sources are
  added without touching analysis/services.
- **Honesty over false completeness**: unsupported formats and unavailable
  engines (Blender/FBX/USD) are reported as unsupported with a reason; semantic
  roles / reconstruction hints carry confidence + evidence, never presented as
  verified fact.

## Units & coordinates

- Source unit recorded per asset (default **metre**).
- Coordinate convention: **right-handed, Y-up (glTF)**. V1 normalises preview
  into this space; original file is never modified.
