import importlib

import numpy as np

from .geo import great_circle_points
from .models import PropagationRequest


class UACPYNotInstalledError(RuntimeError):
    pass


class PropagationRunError(RuntimeError):
    pass


def _load_uacpy():
    try:
        return importlib.import_module("uacpy")
    except ImportError as exc:
        raise UACPYNotInstalledError(
            "UACPY or one of its dependencies is unavailable. Install UACPY "
            "with Bellhop in the same Python environment as this application."
        ) from exc


def build_geojson(
    request: PropagationRequest, ranges_m, transmission_loss_db
) -> dict:
    ranges = np.asarray(ranges_m, dtype=float).reshape(-1)
    values = np.asarray(transmission_loss_db, dtype=float).reshape(-1)
    if ranges.size != values.size:
        raise ValueError("Transmission-loss values must match the receiver ranges")

    points = great_circle_points(
        (request.source.latitude, request.source.longitude),
        (request.receiver.latitude, request.receiver.longitude),
        ranges,
    )
    features = [
        {
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [
                    request.source.longitude,
                    request.source.latitude,
                ],
            },
            "properties": {
                "role": "source",
                "depth_m": request.source_depth_m,
            },
        },
        {
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [
                    request.receiver.longitude,
                    request.receiver.latitude,
                ],
            },
            "properties": {
                "role": "receiver",
                "depth_m": request.receiver_depth_m,
            },
        },
    ]

    for index in range(ranges.size - 1):
        pair = values[index : index + 2]
        value = float(np.mean(pair)) if np.all(np.isfinite(pair)) else None
        start = points[index]
        end = points[index + 1]
        features.append(
            {
                "type": "Feature",
                "geometry": {
                    "type": "LineString",
                    "coordinates": [
                        [start[1], start[0]],
                        [end[1], end[0]],
                    ],
                },
                "properties": {
                    "role": "transmission_loss",
                    "transmission_loss_db": value,
                    "range_start_m": float(ranges[index]),
                    "range_end_m": float(ranges[index + 1]),
                },
            }
        )

    finite_values = [float(value) for value in values if np.isfinite(value)]
    return {
        "type": "FeatureCollection",
        "features": features,
        "properties": {
            "model": "Bellhop",
            "frequency_hz": request.frequency_hz,
            "distance_m": request.distance_m(),
            "source_depth_m": request.source_depth_m,
            "receiver_depth_m": request.receiver_depth_m,
            "water_depth_m": request.water_depth_m,
            "sound_speed_mps": request.sound_speed_mps,
            "sample_count": int(ranges.size),
            "minimum_loss_db": min(finite_values) if finite_values else None,
            "maximum_loss_db": max(finite_values) if finite_values else None,
            "notice": (
                "Idealized constant sound-speed water column with a half-space "
                "seabed; not real-world bathymetry."
            ),
        },
    }


def run_propagation(request: PropagationRequest) -> dict:
    uacpy = _load_uacpy()
    distance_m = request.distance_m()
    ranges = np.linspace(
        distance_m / request.sample_count,
        distance_m,
        request.sample_count,
    )

    try:
        environment = uacpy.Environment(
            name="UACPY web map transect",
            bathymetry=request.water_depth_m,
            ssp=[
                (0.0, request.sound_speed_mps),
                (request.water_depth_m, request.sound_speed_mps),
            ],
            bottom=uacpy.BoundaryProperties(
                acoustic_type="half-space",
                sound_speed=1650.0,
                density=1.8,
                attenuation=0.6,
            ),
        )
        source = uacpy.Source(
            depths=request.source_depth_m,
            frequencies=request.frequency_hz,
        )
        receiver = uacpy.Receiver(
            depths=request.receiver_depth_m,
            ranges=ranges,
        )
        field = uacpy.Bellhop().run(environment, source, receiver)
        loss = field.to_dB()
        values = np.asarray(loss.data, dtype=float).reshape(-1)
    except Exception as exc:
        raise PropagationRunError(
            "UACPY could not complete the Bellhop run. Check the model "
            "installation and server logs."
        ) from exc

    if values.size != ranges.size:
        raise PropagationRunError(
            "UACPY returned an unexpected result shape for the requested transect."
        )
    return build_geojson(request, ranges, values)
