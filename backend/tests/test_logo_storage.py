from io import BytesIO
from unittest.mock import Mock

import pytest

from app.storage import logos


def test_remote_logo_lifecycle(monkeypatch, tmp_path):
    body = BytesIO(b"normalized image")
    request = Mock(side_effect=[{}, {"Body": body}, {}])
    monkeypatch.setattr(logos.settings, "LOGO_STORAGE", "s3")
    monkeypatch.setattr(logos.settings, "LOGO_DIR", tmp_path)
    monkeypatch.setattr(logos, "object_request", request)

    name = logos.store_logo(b"normalized image")
    request.assert_called_with("put_object", name, Body=b"normalized image", ContentType="image/png")
    assert logos.read_logo_bytes(name) == b"normalized image"
    assert body.closed
    logos.discard_logo(name)
    request.assert_called_with("delete_object", name)
    assert list(tmp_path.iterdir()) == []


def test_unmanaged_logo_skips_storage(monkeypatch):
    request = Mock()
    monkeypatch.setattr(logos.settings, "LOGO_STORAGE", "s3")
    monkeypatch.setattr(logos, "object_request", request)
    with pytest.raises(FileNotFoundError):
        logos.read_logo_bytes("../otra-carpeta/logo.png")
    logos.discard_logo(None)
    request.assert_not_called()
