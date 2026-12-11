"""Known-license catalog.

Each entry captures the *facts* of a license (not an opinion about legal
compatibility). The values are drawn from the canonical license texts /
SPDX. This catalog is the single source of truth the classifier uses; adding
a license here makes it available everywhere.

Grouping (project policy, see docs/LICENSE_POLICY.md):
  A - commercial use allowed (CC0, CC-BY, MIT, Apache-2.0 ...)
  B - non-commercial only (CC-BY-NC, CC-BY-NC-SA ...)
  C - special conditions (share-alike / copyleft / no-derivatives / GPL ...)
  D - unknown or unverifiable
  E - explicitly forbidden / proprietary
"""
from __future__ import annotations

from dataclasses import dataclass, asdict


@dataclass(frozen=True)
class LicenseDefinition:
    spdx_id: str | None
    name: str
    url: str | None
    group: str  # A..E
    commercial_use: bool | None
    non_commercial_restriction: bool
    attribution_required: bool
    modification_allowed: bool | None
    redistribution_allowed: bool | None
    share_alike_required: bool
    # a short human note on obligations, shown in the UI
    obligations: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


# --- canonical definitions -------------------------------------------------
_LICENSES: dict[str, LicenseDefinition] = {}


def _add(key: str, d: LicenseDefinition) -> None:
    _LICENSES[key] = d


_add(
    "cc0-1.0",
    LicenseDefinition(
        spdx_id="CC0-1.0",
        name="Creative Commons Zero v1.0 Universal",
        url="https://creativecommons.org/publicdomain/zero/1.0/",
        group="A",
        commercial_use=True,
        non_commercial_restriction=False,
        attribution_required=False,
        modification_allowed=True,
        redistribution_allowed=True,
        share_alike_required=False,
        obligations="Public domain dedication. No attribution required.",
    ),
)
_add(
    "cc-by-4.0",
    LicenseDefinition(
        spdx_id="CC-BY-4.0",
        name="Creative Commons Attribution 4.0",
        url="https://creativecommons.org/licenses/by/4.0/",
        group="A",
        commercial_use=True,
        non_commercial_restriction=False,
        attribution_required=True,
        modification_allowed=True,
        redistribution_allowed=True,
        share_alike_required=False,
        obligations="Attribution to the author is required.",
    ),
)
_add(
    "cc-by-3.0",
    LicenseDefinition(
        spdx_id="CC-BY-3.0",
        name="Creative Commons Attribution 3.0",
        url="https://creativecommons.org/licenses/by/3.0/",
        group="A",
        commercial_use=True,
        non_commercial_restriction=False,
        attribution_required=True,
        modification_allowed=True,
        redistribution_allowed=True,
        share_alike_required=False,
        obligations="Attribution to the author is required.",
    ),
)
_add(
    "cc-by-sa-4.0",
    LicenseDefinition(
        spdx_id="CC-BY-SA-4.0",
        name="Creative Commons Attribution-ShareAlike 4.0",
        url="https://creativecommons.org/licenses/by-sa/4.0/",
        group="C",
        commercial_use=True,
        non_commercial_restriction=False,
        attribution_required=True,
        modification_allowed=True,
        redistribution_allowed=True,
        share_alike_required=True,
        obligations="Attribution required; derivative works must be shared under the same license (copyleft).",
    ),
)
_add(
    "cc-by-nd-4.0",
    LicenseDefinition(
        spdx_id="CC-BY-ND-4.0",
        name="Creative Commons Attribution-NoDerivatives 4.0",
        url="https://creativecommons.org/licenses/by-nd/4.0/",
        group="C",
        commercial_use=True,
        non_commercial_restriction=False,
        attribution_required=True,
        modification_allowed=False,
        redistribution_allowed=True,
        share_alike_required=False,
        obligations="Attribution required; derivative works are not allowed.",
    ),
)
_add(
    "cc-by-nc-4.0",
    LicenseDefinition(
        spdx_id="CC-BY-NC-4.0",
        name="Creative Commons Attribution-NonCommercial 4.0",
        url="https://creativecommons.org/licenses/by-nc/4.0/",
        group="B",
        commercial_use=False,
        non_commercial_restriction=True,
        attribution_required=True,
        modification_allowed=True,
        redistribution_allowed=True,
        share_alike_required=False,
        obligations="Non-commercial use only. Attribution required.",
    ),
)
_add(
    "cc-by-nc-sa-4.0",
    LicenseDefinition(
        spdx_id="CC-BY-NC-SA-4.0",
        name="Creative Commons Attribution-NonCommercial-ShareAlike 4.0",
        url="https://creativecommons.org/licenses/by-nc-sa/4.0/",
        group="B",
        commercial_use=False,
        non_commercial_restriction=True,
        attribution_required=True,
        modification_allowed=True,
        redistribution_allowed=True,
        share_alike_required=True,
        obligations="Non-commercial only; attribution + share-alike required.",
    ),
)
_add(
    "cc-by-nc-nd-4.0",
    LicenseDefinition(
        spdx_id="CC-BY-NC-ND-4.0",
        name="Creative Commons Attribution-NonCommercial-NoDerivatives 4.0",
        url="https://creativecommons.org/licenses/by-nc-nd/4.0/",
        group="B",
        commercial_use=False,
        non_commercial_restriction=True,
        attribution_required=True,
        modification_allowed=False,
        redistribution_allowed=True,
        share_alike_required=False,
        obligations="Non-commercial only; no derivatives; attribution required.",
    ),
)
_add(
    "mit",
    LicenseDefinition(
        spdx_id="MIT",
        name="MIT License",
        url="https://opensource.org/licenses/MIT",
        group="A",
        commercial_use=True,
        non_commercial_restriction=False,
        attribution_required=True,
        modification_allowed=True,
        redistribution_allowed=True,
        share_alike_required=False,
        obligations="Include copyright + license notice.",
    ),
)
_add(
    "apache-2.0",
    LicenseDefinition(
        spdx_id="Apache-2.0",
        name="Apache License 2.0",
        url="https://www.apache.org/licenses/LICENSE-2.0",
        group="A",
        commercial_use=True,
        non_commercial_restriction=False,
        attribution_required=True,
        modification_allowed=True,
        redistribution_allowed=True,
        share_alike_required=False,
        obligations="Include NOTICE / attribution; state changes.",
    ),
)
_add(
    "gpl-3.0",
    LicenseDefinition(
        spdx_id="GPL-3.0",
        name="GNU General Public License v3.0",
        url="https://www.gnu.org/licenses/gpl-3.0.html",
        group="C",
        commercial_use=True,
        non_commercial_restriction=False,
        attribution_required=True,
        modification_allowed=True,
        redistribution_allowed=True,
        share_alike_required=True,
        obligations="Strong copyleft; derivative works must be GPL-licensed.",
    ),
)
_add(
    "gpl-2.0",
    LicenseDefinition(
        spdx_id="GPL-2.0",
        name="GNU General Public License v2.0",
        url="https://www.gnu.org/licenses/old-licenses/gpl-2.0.html",
        group="C",
        commercial_use=True,
        non_commercial_restriction=False,
        attribution_required=True,
        modification_allowed=True,
        redistribution_allowed=True,
        share_alike_required=True,
        obligations="Strong copyleft; derivative works must be GPL-licensed.",
    ),
)

# --- synthetic buckets -----------------------------------------------------
UNKNOWN = LicenseDefinition(
    spdx_id=None,
    name="Unknown",
    url=None,
    group="D",
    commercial_use=None,
    non_commercial_restriction=False,
    attribution_required=False,
    modification_allowed=None,
    redistribution_allowed=None,
    share_alike_required=False,
    obligations="License could not be verified. Do NOT assume commercial use.",
)

FORBIDDEN = LicenseDefinition(
    spdx_id=None,
    name="Proprietary / All Rights Reserved",
    url=None,
    group="E",
    commercial_use=False,
    non_commercial_restriction=True,
    attribution_required=True,
    modification_allowed=False,
    redistribution_allowed=False,
    share_alike_required=False,
    obligations="Collection/download not permitted.",
)


def get(key: str) -> LicenseDefinition | None:
    return _LICENSES.get(key.lower())


def all_licenses() -> list[LicenseDefinition]:
    return list(_LICENSES.values())
