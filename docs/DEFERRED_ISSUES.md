# Deferred Issues / Known Limitations

Honest account of what V1 does **not** fully do.

1. **Blender / Open3D not bundled.** `.blend`, FBX, USD require external engines;
   they are stored but analysis is marked unsupported with a reason. Open3D
   (point clouds, FPFH, registration) is not wired in V1 — `trimesh` covers the
   core geometry.
2. **Connector detection is basic.** V1 flags candidate interfaces (low
   confidence, human confirmation required). No precise mating-geometry fitting.
3. **Semantic roles & reconstruction hints are heuristic.** They carry
   confidence + evidence and must be treated as suggestions, not facts.
4. **Sketchfab disabled.** Needs a token + per-asset download rights; not enabled
   to avoid downloading unclear assets.
5. **No Alembic migrations yet.** Tables are created via `Base.metadata.create_all`.
   Data access is repository-abstracted so adding Alembic is straightforward.
6. **SQLite default.** Fine for local/single-user; PostgreSQL is supported by URL
   but not provisioned by default.
7. **Large-mesh performance.** Connected-component split is skipped above 2M
   triangles; curvature is a dihedral proxy, not full discrete curvature.
8. **Thumbnails are geometric projections** (PCA wireframe via PIL), not
   photoreal renders — GPU/OSMesa rendering is not assumed headless.
9. **Poly Haven** exposes glTF *sets* (not single GLB); downloads include the
   `.gltf` + textures, which is heavier than a single GLB.
10. **`/files` static mount exposes the local `data/` dir** for previews — acceptable
    for local dev; put behind auth for any shared deployment.
