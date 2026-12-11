"""Request bodies (Pydantic). Ranges are checked in ``validation.py`` so that the
messages can be returned in Arabic or English."""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

Position = tuple[int, int]
SideName = Literal["North", "East", "South", "West"]


class NewCity(BaseModel):
    width: int = 3
    height: int = 3
    travelTime: Optional[int] = None
    streetCapacity: Optional[int] = None
    flow: Optional[int] = None
    queueCapacity: Optional[int] = None


class AddVehicle(BaseModel):
    name: str = Field(..., max_length=200)
    start: Position
    destination: Position
    priority: bool = False


class Tick(BaseModel):
    minutes: int = 1


class Run(BaseModel):
    limit: Optional[int] = None


class Roadworks(BaseModel):
    a: Position
    b: Position
    closed: bool


class StreetSettings(BaseModel):
    a: Position
    b: Position
    travelTime: int
    capacity: Optional[int] = None


class LightSettings(BaseModel):
    position: Position
    side: SideName
    flow: int
    queueCapacity: Optional[int] = None


class ConsoleLine(BaseModel):
    line: str = Field(..., max_length=500)


class StartScenario(BaseModel):
    name: Literal["directions", "ambulance", "rush_hour", "road_closure", "emergency", "city_rush"]


class Spawn(BaseModel):
    count: int = Field(4, ge=1, le=40)
    priorityShare: float = Field(0.06, ge=0, le=1)
