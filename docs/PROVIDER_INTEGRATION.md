# Provider Integration

Providers implement `backend/providers/base.py::ResourceProvider`:

```python
provider_name() -> str
health_check() -> dict
search_assets(query, filters) -> list[AssetMetadata]
get_asset_metadata(external_id) -> AssetMetadata
get_license(external_id) -> LicenseInfo
get_download_options(external_id) -> list[DownloadOption]
download_asset(external_id, destination) -> str  # path to a loadable model file
normalize_metadata(metadata) -> dict
```

## Adding a provider

1. Create `backend/providers/myprovider.py` implementing the interface.
2. Register it in `backend/providers/registry.py::_bootstrap()`.
3. Add a toggle + settings in `backend/config.py`.
4. Add unit tests with mocked HTTP.

## Built-in providers

- **Poly Haven** (`polyhaven`) — official API `api.polyhaven.com`:
  `/assets?t=models`, `/info/{id}`, `/files/{id}` (gltf/fbx sets). CC0.
- **ambientCG** (`ambientcg`) — `ambientcg.com/api/v2/full_json` with
  `include=downloadData`; downloads are zip archives. CC0.
- **Sample** (`sample`) — offline fixture source used for demos/tests.

## Security rules for downloads (`base.safe_download`)

- scheme must be http/https
- host must resolve to a **public** IP (private/loopback/link-local blocked → SSRF)
- optional host allow-list
- `Content-Length` + streaming size cap (`A3DL_MAX_DOWNLOAD_BYTES`)
- request timeout (`A3DL_DOWNLOAD_TIMEOUT`)
- zip extraction uses **zip-slip** protection

## Notes / limitations

- Poly Haven provides glTF sets (not single GLB); the adapter downloads the
  `.gltf` + its include files so `trimesh` can load it.
- ambientCG downloads are `.zip`; `resolve_model_file()` extracts safely and
  picks a loadable model.
- Sketchfab is scaffolded but disabled: it requires a token and per-asset
  download authorization — never auto-download unclear assets.
