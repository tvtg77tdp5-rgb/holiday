# UACPY Web Map

An interactive web map for exploring underwater acoustic propagation with [UACPY](https://github.com/ErVuL/uacpy). The application combines a Leaflet and OpenStreetMap frontend with a FastAPI backend and returns model results as GeoJSON.

## Features

- Place and drag source and receiver markers on the map.
- Configure source and receiver depths, frequency, water depth, sound speed, and sample count.
- Run Bellhop through UACPY along a great-circle transect of up to 200 km.
- Display color-coded transmission-loss segments with range and loss tooltips.
- Check backend UACPY availability through `/api/health`.

## Model scope

The first version uses an idealized environment: a constant sound-speed water column over a half-space seabed. It does not fetch real-world bathymetry, sound-speed profiles, or other ocean data. Leaflet and OpenStreetMap tiles are loaded by the browser and require internet access.

UACPY is beta software. Validate its output for the environment and regime you care about before relying on the results.

## Requirements

- Python 3.11 or newer.
- UACPY with its Bellhop binary installed in the same Python environment. UACPY is installed from its GitHub repository rather than PyPI; follow its [installation guide](https://github.com/ErVuL/uacpy?tab=readme-ov-file#installation).
- Node.js only for the optional JavaScript syntax check.

## Setup

Create a virtual environment and install the application:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
```

Install UACPY into that same activated environment. For example, from this repository's root directory:

```bash
git clone --recurse-submodules https://github.com/ErVuL/uacpy.git ../uacpy
cd ../uacpy
pip install -e .
./install.sh
```

Return to this repository and start the loopback-only server:

```bash
uvicorn uacpy_web.app:app --host 127.0.0.1 --port 8000
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). The interface reports whether UACPY is available; model runs return a clear error when it is not installed.

## Verification

The test suite uses a fake UACPY adapter, so it does not need the native Bellhop binaries or network access:

```bash
pytest
node --check uacpy_web/static/app.js
```

## API

- `GET /api/health` reports application and UACPY availability.
- `POST /api/propagation` accepts the form fields shown in the interface and returns a GeoJSON `FeatureCollection`.
- `GET /docs` provides the interactive FastAPI API documentation.

## Project layout

- `uacpy_web/app.py` — FastAPI routes and frontend hosting.
- `uacpy_web/propagation.py` — UACPY adapter and GeoJSON conversion.
- `uacpy_web/geo.py` — great-circle distance and waypoint calculations.
- `uacpy_web/static/` — Leaflet frontend.
- `tests/` — backend, geometry, validation, and adapter tests.
