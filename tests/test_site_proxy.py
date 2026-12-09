import importlib.util
from pathlib import Path

import pytest


def _module():
    path = Path("site/serve.py")
    spec = importlib.util.spec_from_file_location("sirus_site_serve", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader
    spec.loader.exec_module(module)
    return module


def test_proxy_defaults_to_approved_v1_loopback_backend():
    module = _module()
    assert module.backend_configuration("v1") == {
        "url": "http://127.0.0.1:8000",
        "label": "V1 stable",
        "experimental": False,
        "name": "v1",
    }


@pytest.mark.parametrize("name, port", [("v2-baseline", "8002"), ("v2-optimized", "8001")])
def test_proxy_allows_only_approved_v2_preview_backends(name, port):
    configuration = _module().backend_configuration(name)
    assert configuration["url"] == f"http://127.0.0.1:{port}"
    assert configuration["experimental"] is True


def test_proxy_rejects_invalid_backend_target():
    with pytest.raises(ValueError, match="Unsupported backend"):
        _module().backend_configuration("http://example.invalid")
