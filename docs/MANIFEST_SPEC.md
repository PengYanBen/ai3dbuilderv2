# Asset Manifest Spec (v1)

Schema: `schemas/asset_manifest_v1.json` (JSON Schema draft 2020-12).
Every successfully analysed asset has `data/assets/{id}/manifest.json` that
validates against it (`backend/services/manifest.py::validate_manifest`).

## Required top-level sections

`schema_version`, `asset_id`, `source`, `license`, `metadata`, `file_info`,
`geometry_metrics`, `shape_features`, `topology`, `components`, `materials`,
`spatial_graph`, `connectors`, `semantic_classification`,
`reconstruction_profile`, `preview`, `processing_status`, `analysis_provenance`.

## Conventions

- **Units**: metres (length), m³ (volume), m² (area). The source unit is in
  `metadata.unit`.
- **Coordinates**: `metadata.coordinate_system` = `right-handed, Y-up (glTF)`.
- **Numbers**: bounding boxes are `{min:[x,y,z], max:[x,y,z]}`; dimensions are
  `[x,y,z]`.
- **Provenance**: every section that is heuristic carries `confidence` (0..1)
  and/or `algorithm`; `analysis_provenance.algorithms` lists engine versions.
- **Extensibility**: object sections use `additionalProperties:true` where new
  fields may appear across minor versions; `schema_version` gates migrations.
- **Heavy data**: vertices/point clouds are **not** embedded — only summaries +
  on-disk paths. This keeps the manifest portable.

## Example

A real example is generated per asset at `data/assets/{id}/manifest.json` after
import. `GET /api/assets/{id}/manifest` returns it.
