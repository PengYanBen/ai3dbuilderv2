"""Poly Pizza provider parsing tests (mocked, no network)."""
from backend.licenses.classifier import classify
from backend.providers.polypizza import PolyPizzaProvider


def test_search_parses_items_and_license(monkeypatch):
    p = PolyPizzaProvider()
    fake = {"results": [
        {"title": "Chair", "publicID": "abc123", "licence": "CC0 1.0",
         "previewUrl": "https://static.poly.pizza/x.webp",
         "creator": {"username": "Quaternius"}, "url": "/m/abc123"},
        {"title": "Tree", "publicID": "def456", "licence": "CC-BY 3.0",
         "previewUrl": None, "creator": {"username": "Don"}, "url": "/m/def456"},
    ]}
    monkeypatch.setattr(p, "_get_json", lambda path: fake)
    res = p.search_assets("chair")
    assert [m.external_id for m in res] == ["abc123", "def456"]
    assert classify(res[0].license.name).group == "A" and res[0].license.commercial_use is True
    assert res[0].author == "Quaternius"
    # CC-BY must require attribution
    assert classify(res[1].license.name).attribution_required is True


def test_parse_page_and_download_option(monkeypatch):
    p = PolyPizzaProvider()
    html = ('<meta property="og:title" content="Arm Chair"> "Username":"Quaternius" '
            '<img src="https://static.poly.pizza/aaaa-1111-2222.glb"> CC0 1.0')
    monkeypatch.setattr(p, "_get", lambda url: html)
    opts = p.get_download_options("abc123")
    assert opts[0].format == "glb" and opts[0].url.endswith(".glb")
    md = p.get_asset_metadata("abc123")
    assert md.name == "Arm Chair"
    assert classify(md.license.name).group == "A"


def test_unknown_license_is_group_d(monkeypatch):
    p = PolyPizzaProvider()
    fake = {"results": [{"title": "X", "publicID": "z", "licence": "Weird License",
                         "creator": {}, "url": "/m/z"}]}
    monkeypatch.setattr(p, "_get_json", lambda path: fake)
    res = p.search_assets("x")
    assert classify(res[0].license.name).group == "D"
