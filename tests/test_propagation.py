from types import SimpleNamespace

import numpy as np
import pytest

from uacpy_web.models import PropagationRequest
from uacpy_web.propagation import (
    UACPYNotInstalledError,
    _load_uacpy,
    build_geojson,
    run_propagation,
)


class FakeCarrier:
    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)


class FakeField:
    def __init__(self, ranges):
        self.ranges = ranges

    def to_dB(self):
        values = np.linspace(60.0, 90.0, len(self.ranges))
        return SimpleNamespace(data=np.array([values]))


def test_run_propagation_builds_a_georeferenced_result(monkeypatch, payload):
    captured = {}

    class FakeBellhop:
        def run(self, environment, source, receiver):
            captured["environment"] = environment
            captured["source"] = source
            captured["receiver"] = receiver
            return FakeField(receiver.ranges)

    fake_uacpy = SimpleNamespace(
        Environment=FakeCarrier,
        BoundaryProperties=FakeCarrier,
        Source=FakeCarrier,
        Receiver=FakeCarrier,
        Bellhop=FakeBellhop,
    )
    monkeypatch.setattr("uacpy_web.propagation._load_uacpy", lambda: fake_uacpy)
    request = PropagationRequest(**payload)

    result = run_propagation(request)

    assert captured["environment"].bathymetry == request.water_depth_m
    assert captured["source"].depths == request.source_depth_m
    assert captured["receiver"].depths == request.receiver_depth_m
    assert captured["receiver"].ranges[0] > 0
    assert captured["receiver"].ranges[-1] == pytest.approx(request.distance_m())
    assert result["type"] == "FeatureCollection"
    assert result["properties"]["model"] == "Bellhop"
    assert result["properties"]["sample_count"] == request.sample_count
    assert result["features"][0]["properties"]["role"] == "source"
    assert result["features"][1]["properties"]["role"] == "receiver"
    assert len(result["features"]) == request.sample_count + 1

    segment = result["features"][2]
    assert segment["geometry"]["type"] == "LineString"
    assert len(segment["geometry"]["coordinates"]) == 2
    assert segment["properties"]["transmission_loss_db"] == pytest.approx(65.0)


def test_non_finite_losses_become_null_and_leave_the_summary(payload):
    request = PropagationRequest(**payload)
    result = build_geojson(
        request,
        np.array([100.0, 200.0, 300.0, 400.0]),
        np.array([60.0, np.nan, 80.0, 100.0]),
    )

    segments = result["features"][2:]
    assert segments[0]["properties"]["transmission_loss_db"] is None
    assert segments[1]["properties"]["transmission_loss_db"] is None
    assert segments[2]["properties"]["transmission_loss_db"] == pytest.approx(90.0)
    assert result["properties"]["minimum_loss_db"] == 60.0
    assert result["properties"]["maximum_loss_db"] == 100.0


def test_missing_uacpy_has_an_actionable_error(monkeypatch):
    def missing_module(name):
        raise ImportError(name)

    monkeypatch.setattr("uacpy_web.propagation.importlib.import_module", missing_module)
    with pytest.raises(UACPYNotInstalledError, match="Install UACPY"):
        _load_uacpy()
