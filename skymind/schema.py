"""Gorev JSON semasi. LLM ciktisi bu semaya uymak zorundadir; uymazsa reddedilir."""
from __future__ import annotations
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field, model_validator


class TaskType(str, Enum):
    harita_cikar = "harita_cikar"
    canli_ara = "canli_ara"
    yapi_denetle = "yapi_denetle"
    yol_kontrol = "yol_kontrol"
    noktayi_incele = "noktayi_incele"


class EndBehavior(str, Enum):
    rtl = "rtl"
    hover = "hover"
    land = "land"


class LatLon(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)


class Area(BaseModel):
    """Alan: cokgen VEYA merkez + yaricap."""
    polygon: Optional[list[LatLon]] = None
    center: Optional[LatLon] = None
    radius_m: Optional[float] = Field(default=None, gt=0)

    @model_validator(mode="after")
    def _one_form(self):
        has_poly = self.polygon is not None and len(self.polygon) >= 3
        has_circle = self.center is not None and self.radius_m is not None
        if has_poly == has_circle:
            raise ValueError("Alan ya cokgen (>=3 nokta) ya da merkez+yaricap olmali")
        return self


class MissionPlan(BaseModel):
    task_type: TaskType
    area: Optional[Area] = None
    altitude_m: Optional[float] = Field(default=None, gt=0)
    overlap_front: Optional[float] = Field(default=None, ge=0, lt=1)
    overlap_side: Optional[float] = Field(default=None, ge=0, lt=1)
    speed_mps: Optional[float] = Field(default=None, gt=0)
    end_behavior: Optional[EndBehavior] = None
    target: Optional[LatLon] = None  # noktayi_incele icin


# Gorev tipine gore ZORUNLU alanlar. Eksikse varsayim yapilmaz, soru sorulur.
REQUIRED_FIELDS: dict[TaskType, list[str]] = {
    TaskType.harita_cikar: ["area", "altitude_m", "overlap_front", "overlap_side", "speed_mps", "end_behavior"],
    TaskType.canli_ara: ["area", "altitude_m", "speed_mps", "end_behavior"],
    TaskType.yapi_denetle: ["area", "altitude_m", "overlap_front", "overlap_side", "speed_mps", "end_behavior"],
    TaskType.yol_kontrol: ["area", "altitude_m", "speed_mps", "end_behavior"],
    TaskType.noktayi_incele: ["target", "altitude_m", "end_behavior"],
}

QUESTIONS_TR = {
    "area": "Hangi alanda calisayim? (cokgen koordinatlari veya merkez + yaricap)",
    "altitude_m": "Hangi irtifada ucayim (metre)?",
    "overlap_front": "On ortusme orani ne olsun? (haritalama icin onerilen %75-80)",
    "overlap_side": "Yan ortusme orani ne olsun? (onerilen %65-75)",
    "speed_mps": "Ucus hizi ne olsun (m/s)?",
    "end_behavior": "Gorev bitince ne yapayim? (rtl / hover / land)",
    "target": "Incelenecek hedef koordinati nedir?",
}


def missing_fields(plan: MissionPlan) -> list[str]:
    return [f for f in REQUIRED_FIELDS[plan.task_type] if getattr(plan, f) is None]
