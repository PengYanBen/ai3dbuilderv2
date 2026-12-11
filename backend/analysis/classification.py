"""Pluggable AI asset classification.

The business code depends only on the :class:`AssetClassifier` interface.
V1 ships a transparent, rule-based classifier as the default. A future AI
model can be dropped in by implementing the same interface and registering it
via :func:`register_classifier` — no business logic changes required.

Rules never masquerade as ground truth: every label carries confidence and
evidence, and ambiguous assets fall back to ``Other / Unknown``.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class ClassificationResult:
    main_category: str
    sub_category: str | None
    semantic_tags: list[str] = field(default_factory=list)
    component_roles: dict | None = None
    geometry_description: str | None = None
    structural_description: str | None = None
    reconstruction_suggestions: list[str] | None = None
    confidence: float = 0.0
    evidence: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "main_category": self.main_category,
            "sub_category": self.sub_category,
            "semantic_tags": self.semantic_tags,
            "component_roles": self.component_roles,
            "geometry_description": self.geometry_description,
            "structural_description": self.structural_description,
            "reconstruction_suggestions": self.reconstruction_suggestions,
            "confidence": round(self.confidence, 3),
            "evidence": self.evidence,
        }


class AssetClassifier(ABC):
    name: str = "base"

    @abstractmethod
    def classify(self, context: dict) -> ClassificationResult:
        """context keys: name, source_tags, object_names, geometry_metrics,
        shape_features, components, materials, spatial_graph."""


# keyword -> (main_category, sub_category)
_KEYWORDS = {
    "house": ("Architecture", "House"), "building": ("Architecture", "Building"),
    "tower": ("Architecture", "Building"), "wall": ("Architecture", "Wall"),
    "door": ("Architecture", "Door"), "window": ("Architecture", "Window"),
    "roof": ("Architecture", "Roof"), "floor": ("Architecture", "Floor"),
    "stair": ("Architecture", "Stair"), "column": ("Architecture", "Column"),
    "terrain": ("Environment", "Terrain"), "rock": ("Environment", "Rock"),
    "stone": ("Environment", "Rock"), "tree": ("Environment", "Tree"),
    "plant": ("Environment", "Tree"), "grass": ("Environment", "Grass"),
    "water": ("Environment", "Water"), "road": ("Environment", "Road"),
    "furniture": ("Prop", "Furniture"), "chair": ("Prop", "Furniture"),
    "table": ("Prop", "Furniture"), "lamp": ("Prop", "Light"),
    "light": ("Prop", "Light"), "barrel": ("Prop", "Container"),
    "crate": ("Prop", "Container"), "container": ("Prop", "Container"),
    "car": ("Vehicle", "Car"), "truck": ("Vehicle", "Truck"),
    "plane": ("Vehicle", "Aircraft"), "aircraft": ("Vehicle", "Aircraft"),
    "ship": ("Vehicle", "Ship"), "boat": ("Vehicle", "Ship"),
    "human": ("Character", "Human"), "character": ("Character", "Human"),
    "animal": ("Character", "Animal"), "creature": ("Character", "Creature"),
    "machine": ("Industrial", "Machine"), "engine": ("Industrial", "Machine"),
    "pipe": ("Industrial", "Pipe"), "gear": ("Industrial", "Mechanical Part"),
}


class RuleBasedClassifier(AssetClassifier):
    name = "rule-based-v1"

    def classify(self, context: dict) -> ClassificationResult:
        evidence: list[str] = []
        text_bits = []
        if context.get("name"):
            text_bits.append(context["name"].lower())
        for t in (context.get("source_tags") or []):
            text_bits.append(str(t).lower())
        for on in (context.get("object_names") or []):
            text_bits.append(str(on).lower())
        blob = " ".join(text_bits)

        main_cat, sub_cat, conf = "Other", "Unknown", 0.0
        for kw, (mc, sc) in _KEYWORDS.items():
            if kw in blob:
                main_cat, sub_cat, conf = mc, sc, 0.6
                evidence.append(f"keyword:{kw}")
                break

        tags: list[str] = []
        for kw in _KEYWORDS:
            if kw in blob and kw not in tags:
                tags.append(kw)

        gm = context.get("geometry_metrics") or {}
        tri = gm.get("triangle_count")
        dims = gm.get("dimensions")
        geo_desc = None
        if tri is not None:
            geo_desc = f"{tri} triangles"
            if dims:
                geo_desc += f", dimensions {['%.2f'%d for d in dims]} m"
        if tri is not None:
            if tri < 500:
                tags.append("low-poly")
            elif tri > 100000:
                tags.append("high-poly")

        comps = context.get("components") or []
        struct_desc = None
        if comps:
            roles = {}
            for c in comps:
                roles[c.get("semantic_role", "UNKNOWN")] = roles.get(c.get("semantic_role", "UNKNOWN"), 0) + 1
            struct_desc = f"{len(comps)} components: " + ", ".join(f"{k}x{v}" for k, v in roles.items())
            if any(c.get("semantic_role") in ("Wall", "Roof", "Floor", "Door", "Window") for c in comps):
                if main_cat == "Other":
                    main_cat, sub_cat, conf = "Architecture", "Building", 0.5
                    evidence.append("components:architecture_roles")

        suggestions = []
        if tri and tri > 2000:
            suggestions.append("Simplify to a low-poly budget for previews")
        if len(comps) > 1:
            suggestions.append("Model is already modular; components can be reused")

        return ClassificationResult(
            main_category=main_cat,
            sub_category=sub_cat,
            semantic_tags=sorted(set(tags)),
            component_roles={c.get("component_id"): c.get("semantic_role") for c in comps} or None,
            geometry_description=geo_desc,
            structural_description=struct_desc,
            reconstruction_suggestions=suggestions or None,
            confidence=round(conf, 3),
            evidence=evidence,
        )


_DEFAULT: AssetClassifier = RuleBasedClassifier()
_REGISTRY: dict[str, AssetClassifier] = {_DEFAULT.name: _DEFAULT}


def register_classifier(classifier: AssetClassifier) -> None:
    _REGISTRY[classifier.name] = classifier


def get_classifier(name: str | None = None) -> AssetClassifier:
    if name and name in _REGISTRY:
        return _REGISTRY[name]
    return _DEFAULT
