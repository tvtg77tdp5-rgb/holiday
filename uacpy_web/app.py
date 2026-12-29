import importlib.util
import logging
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

from .models import PropagationRequest
from .propagation import (
    PropagationRunError,
    UACPYNotInstalledError,
    run_propagation,
)

logger = logging.getLogger(__name__)
app = FastAPI(title="UACPY Web Map", version="0.1.0")


def _uacpy_available() -> bool:
    return importlib.util.find_spec("uacpy") is not None


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "uacpy_available": _uacpy_available()}


@app.post("/api/propagation")
def propagate(request: PropagationRequest) -> dict:
    try:
        return run_propagation(request)
    except UACPYNotInstalledError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except PropagationRunError as exc:
        logger.exception("UACPY propagation run failed")
        raise HTTPException(status_code=422, detail=str(exc)) from exc


app.mount(
    "/",
    StaticFiles(
        directory=str(Path(__file__).parent / "static"),
        html=True,
    ),
    name="frontend",
)
