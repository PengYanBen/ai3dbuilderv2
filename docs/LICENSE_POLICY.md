# License Policy

Licenses are recorded **per asset** (never inferred from the site name) with
evidence + verification status. This platform organises license *facts*; it does
**not** provide legal advice.

## Groups

| Group | Meaning | Examples | Collection |
|------|---------|----------|------------|
| **A** | Commercial use allowed | CC0, CC-BY, MIT, Apache-2.0 | auto-import allowed |
| **B** | Non-commercial only | CC-BY-NC, CC-BY-NC-SA, CC-BY-NC-ND | stored, flagged `commercial_use=false` |
| **C** | Special conditions | CC-BY-SA, CC-BY-ND, GPL | **manual review** (share-alike / no-derivatives / copyleft) |
| **D** | Unknown / unverifiable | (empty) / unsupported string | metadata only, **no auto-download** |
| **E** | Forbidden / proprietary | "All Rights Reserved" | **blocked** |

Concrete obligations (attribution / modification / redistribution / share-alike)
are always retained — Group A licenses are **not** treated as identical.

## Policy gate (`backend/licenses/classifier.py`)

```
can_auto_download(definition, provider_allows_download):
  group D/E → False
  provider doesn't allow download → False
  group C → False (manual review)
  else → True   (A, and B if provider allows)
```

## Per-asset record fields

license_name, spdx_id, license_url, commercial_use, non_commercial_restriction,
attribution_required, modification_allowed, redistribution_allowed,
share_alike_required, source_url, author, provider, download_permission,
license_evidence, verification_status, verification_timestamp. Every manual
change is written to `license_history`.

## Verification status

- `verified` — provider supplies explicit license evidence.
- `unverified` — license known but no explicit evidence attached.
- `unknown` — group D/E.

## Hard rules enforced

- Never mark an unknown-license asset as commercial.
- Never bypass paywalls / logins / download limits / robots / ToS.
- Only auto-download when license **and** download permission are clear.
