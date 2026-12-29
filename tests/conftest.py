import pytest


@pytest.fixture
def payload():
    return {
        "source": {"latitude": 36.0, "longitude": -5.0},
        "receiver": {"latitude": 36.1, "longitude": -4.9},
        "source_depth_m": 50.0,
        "receiver_depth_m": 80.0,
        "frequency_hz": 200.0,
        "water_depth_m": 200.0,
        "sound_speed_mps": 1500.0,
        "sample_count": 4,
    }
