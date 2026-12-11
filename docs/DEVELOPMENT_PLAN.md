# Development Plan & Status (V1)

| Phase | Scope | Status |
|---|---|---|
| 0 Foundation | project scaffold, DB, storage, base API, UI shell, tests env, docs | ✅ done |
| 1 Asset Management | repository, manifest schema, import, hashing/dedup, tags, browser, detail, viewer | ✅ done |
| 2 Resource Discovery | Poly Haven + ambientCG + sample providers, search, license parse, download queue, auto/manual import, tasks | ✅ done |
| 3 Geometry Intelligence | geometry metrics, PCA/OBB, connected components, primitive fitting, topology, materials/UV, shape features | ✅ done |
| 4 Structural Intelligence | component analysis, spatial graph, semantic classification, connectors, reconstruction profile | ✅ done |
| 5 Advanced Web Viewer | component selection/highlight, wireframe, grid/axes, auto-rotate, material + reconstruction + license panels | ✅ core done |
| 6 Integration & Acceptance | full pipeline, multi-provider, real-model validation, error handling, docs | ✅ done |

## Verification

- `pytest -q` → **40 passed** (unit / integration / e2e).
- End-to-end with the offline sample provider produces a valid manifest, real
  preview GLB + thumbnail, components, geometry, spatial graph, reconstruction
  profile.
- Poly Haven / ambientCG adapters call the real official APIs.

## Roadmap beyond V1
- Blender engine for `.blend`/FBX deep analysis (object/material/UV from native).
- Open3D point-cloud / FPFH / registration features.
- AI-model-backed classifier shipped as a registered `AssetClassifier`.
- Richer connector detection + manual connector editor UI.
- PostgreSQL migrations via Alembic (schema is repository-abstracted already).
- Virtualized asset grid for very large libraries.
