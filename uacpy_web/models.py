from pydantic import BaseModel, Field, model_validator

from .geo import haversine_distance_m

MAX_TRANSECT_M = 200_000.0


class Coordinate(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class PropagationRequest(BaseModel):
    source: Coordinate
    receiver: Coordinate
    source_depth_m: float = Field(ge=0, le=11_000)
    receiver_depth_m: float = Field(ge=0, le=11_000)
    frequency_hz: float = Field(default=200, gt=0, le=100_000)
    water_depth_m: float = Field(default=200, gt=0, le=11_000)
    sound_speed_mps: float = Field(default=1500, ge=1400, le=1600)
    sample_count: int = Field(default=80, ge=2, le=200)

    @model_validator(mode="after")
    def validate_geometry(self):
        if self.source_depth_m >= self.water_depth_m:
            raise ValueError("Source depth must be shallower than the water depth")
        if self.receiver_depth_m >= self.water_depth_m:
            raise ValueError("Receiver depth must be shallower than the water depth")
        distance_m = self.distance_m()
        if distance_m < 1:
            raise ValueError("Source and receiver must be at least 1 metre apart")
        if distance_m > MAX_TRANSECT_M:
            raise ValueError("Transect length must not exceed 200 kilometres")
        return self

    def distance_m(self) -> float:
        return haversine_distance_m(
            (self.source.latitude, self.source.longitude),
            (self.receiver.latitude, self.receiver.longitude),
        )
