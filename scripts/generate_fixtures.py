"""Generate the fixture model dataset used by tests and the offline sample provider.

Run:  python scripts/generate_fixtures.py
Creates GLB/OBJ/STL files under tests/fixtures/models.
"""
from __future__ import annotations

import os

import numpy as np
import trimesh

OUT = os.path.join(os.path.dirname(__file__), "..", "tests", "fixtures", "models")


def main() -> None:
    os.makedirs(OUT, exist_ok=True)

    cube = trimesh.creation.box(extents=(2, 2, 2))
    cube.export(os.path.join(OUT, "cube.glb"))

    scene = trimesh.Scene()
    scene.add_geometry(trimesh.creation.box(extents=(6, 0.2, 6)), geom_name="Floor")
    for i, (x, z) in enumerate([(0, -3), (0, 3), (-3, 0), (3, 0)]):
        w = trimesh.creation.box(extents=(6, 3, 0.2))
        w.apply_translation([x, 1.6, z])
        scene.add_geometry(w, geom_name=f"Wall_{i}")
    roof = trimesh.creation.box(extents=(6.4, 0.2, 6.4))
    roof.apply_translation([0, 3.2, 0])
    scene.add_geometry(roof, geom_name="Roof")
    scene.export(os.path.join(OUT, "building_multi.glb"))

    a = trimesh.creation.box(extents=(1, 1, 1))
    b = trimesh.creation.box(extents=(1, 1, 1))
    b.apply_translation([5, 0, 0])
    trimesh.util.concatenate([a, b]).export(os.path.join(OUT, "multi_island.obj"))

    open_mesh = trimesh.creation.box(extents=(2, 2, 2))
    open_mesh.update_faces(np.arange(len(open_mesh.faces) - 2))
    open_mesh.export(os.path.join(OUT, "open_mesh.stl"))

    s2 = trimesh.Scene()
    s2.add_geometry(trimesh.creation.box(extents=(1, 1, 1)), geom_name="partA")
    bm = trimesh.creation.box(extents=(1, 1, 1))
    bm.apply_translation([2, 0, 0])
    s2.add_geometry(bm, geom_name="partB")
    s2.export(os.path.join(OUT, "multi_part.glb"))

    print("Fixtures written to", os.path.abspath(OUT))


if __name__ == "__main__":
    main()
