"""Download-safety (SSRF / scheme / allow-list) tests."""
import pytest

from backend.providers.base import ProviderError, safe_download


def test_reject_file_scheme(tmp_path):
    with pytest.raises(ProviderError):
        safe_download("file:///etc/passwd", str(tmp_path / "x.bin"))


def test_reject_private_ip(tmp_path):
    with pytest.raises(ProviderError):
        safe_download("http://127.0.0.1:8080/secret", str(tmp_path / "x.bin"))


def test_reject_private_ipv6(tmp_path):
    with pytest.raises(ProviderError):
        safe_download("http://[::1]:8080/secret", str(tmp_path / "x.bin"))


def test_reject_non_allowlisted_host(tmp_path):
    with pytest.raises(ProviderError):
        safe_download("https://example.com/a", str(tmp_path / "x.bin"),
                      allowed_hosts={"api.polyhaven.com"})


def test_reject_bad_scheme(tmp_path):
    with pytest.raises(ProviderError):
        safe_download("ftp://example.com/a", str(tmp_path / "x.bin"))


def test_zip_slip_protection(tmp_path):
    import io
    import zipfile

    from backend.services.ingestion_service import IngestionError, resolve_model_file

    zpath = str(tmp_path / "evil.zip")
    with zipfile.ZipFile(zpath, "w") as zf:
        zf.writestr("../../evil.glb", b"x")
    with pytest.raises(IngestionError):
        resolve_model_file(zpath)
