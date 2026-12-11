"""Connector analysis (V1: basic rule-based interface detection).

Detects candidate *attachment interfaces* — flat-ish faces at the extremes of
a component along the up axis, which are the most likely places a modular
piece connects. These are LOW-confidence suggestions flagged
``detected_by="rule"`` and ``confirmed=False``; the UI lets a human confirm or
edit them. We deliberately do not claim precise connector geometry.
"""
from __future__ import annotations

import numpy as np

ALGO = "bbox-face-rule@analysis-engine-1.0.0"


def analyze_connectors(components: list[dict], *, up_axis: int = 1) -> list[dict]:
    out: list[dict] = []
    for c in components:
        bb = c.get("bounding_box")
        if not bb:
            continue
        amin = np.array(bb["min"], float); amax = np.array(bb["max"], float)
        dims = amax - amin
        center = (amin + amax) / 2
        # base interface (bottom) and top interface along up axis
        for label, normal_sign in (("base", -1.0), ("top", 1.0)):
            pos = center.copy()
            pos[up_axis] = amin[up_axis] if normal_sign < 0 else amax[up_axis]
            normal = [0.0, 0.0, 0.0]; normal[up_axis] = normal_sign
            width = float(dims[(up_axis + 1) % 3])
            height = float(dims[(up_axis + 2) % 3])
            shape = "rectangular" if width > 0 and height > 0 else "unknown"
            out.append({
                "component_id": c["component_id"],
                "connection_position": [round(float(x), 4) for x in pos],
                "connection_direction": normal,
                "connection_normal": normal,
                "connection_width": round(width, 4),
                "connection_height": round(height, 4),
                "connection_shape": shape,
                "connection_type": label,
                "compatible_component_types": None,
                "rotation_constraints": None,
                "tolerance": None,
                "detected_by": "rule",
                "confidence": 0.2,   # intentionally low: needs human confirmation
                "confirmed": False,
            })
    return out
