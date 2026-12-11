# Asset Analysis

The pipeline (`backend/analysis/inspection.py::inspect_model`) runs these stages.
Every heuristic records confidence / algorithm; unavailable metrics are `null`.

## Model loading (`model_io.py`)
Formats: **GLB, GLTF, OBJ, STL** (primary), PLY/OFF/3MF/DAE (secondary).
BLEND/FBX/USD need Blender/assimp/usd → reported **unsupported** with a reason.

## Geometry (`geometry.py`)
vertex/edge/face/triangle counts, mesh/object count, bounding box, dimensions,
center of mass, volume, surface area, watertight, manifold, degenerate faces,
non-manifold edges, open boundaries.
Shape features: PCA axes/eigenvalues, OBB, aspect ratio, convex hull + convexity,
reflection symmetry (KD-tree estimate), curvature proxy (dihedral), sharp edges,
primitive candidates (box/sphere/cylinder/plane via volume-ratio heuristics).

## Topology (`topology.py`)
connected components / mesh islands (`mesh.split`), boundary edges,
non-manifold edges, Euler number, hole/genus estimate, winding consistency.

## Components (`components.py`)
One component per geometry node; per-component world bbox, transform (position/
rotation/scale), dimensions, counts, material ids, island ids, parent/child.
Semantic role via rules (name keywords + geometry heuristics) → confidence.

Note: distinguishes multiple mesh islands within one object (island count) vs.
multiple objects forming a structure (component count).

## Materials (`materials.py`)
per-material name, base colour, metallic, roughness, alpha mode, texture maps,
UV layers, UV-island estimate.

## Spatial graph (`spatial.py`)
relationships between components (ABOVE/BELOW/CONTAINS/EMBEDDED_IN/INTERSECTS/
ATTACHED_TO/ADJACENT_TO/ALIGNED_WITH) from bbox geometry, as a NetworkX graph,
each edge with evidence + confidence.

## Connectors (`connectors.py`)
V1 detects candidate attachment interfaces (flat faces at bbox extremes) with
**low confidence**, `detected_by="rule"`, `confirmed=false` → human confirms.

## Classification (`classification.py`)
Pluggable `AssetClassifier`; default is a transparent rule-based classifier
(name/tags/components → category). AI models can be registered without touching
business code.
