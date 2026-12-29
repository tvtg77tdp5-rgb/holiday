from fastapi.testclient import TestClient

import uacpy_web.app as app_module
from uacpy_web.propagation import UACPYNotInstalledError

client = TestClient(app_module.app)


def test_health_reports_uacpy_availability(monkeypatch):
    monkeypatch.setattr(app_module, "_uacpy_available", lambda: True)
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "uacpy_available": True}


def test_frontend_is_served():
    response = client.get("/")
    assert response.status_code == 200
    assert "UACPY Web Map" in response.text
    assert "leaflet" in response.text.lower()


def test_invalid_depths_are_rejected(payload):
    payload["source_depth_m"] = payload["water_depth_m"]
    response = client.post("/api/propagation", json=payload)
    assert response.status_code == 422


def test_propagation_endpoint_returns_geojson(monkeypatch, payload):
    expected = {"type": "FeatureCollection", "features": [], "properties": {}}
    monkeypatch.setattr(app_module, "run_propagation", lambda request: expected)
    response = client.post("/api/propagation", json=payload)
    assert response.status_code == 200
    assert response.json() == expected


def test_missing_uacpy_returns_service_unavailable(monkeypatch, payload):
    def unavailable(request):
        raise UACPYNotInstalledError("Install UACPY with Bellhop")

    monkeypatch.setattr(app_module, "run_propagation", unavailable)
    response = client.post("/api/propagation", json=payload)
    assert response.status_code == 503
    assert response.json()["detail"] == "Install UACPY with Bellhop"
