"""Piksel -> GPS: piksel isini zemin duzlemiyle keser.
Eksenler: govde FRD (ileri, sag, asagi), NED dunya. Yonelim: yaw (kuzeyden saat yonu), pitch (+burun yukari),
roll (+sag kanat asagi). Kamera: optik eksen govdede [sin(tilt), 0, cos(tilt)]; tilt=0 -> nadir.
Goruntu ustu ileri bakar. Zemin duz varsayilir (yukseklik modeli duzeltmesi ileri asama)."""
from __future__ import annotations
import math
import numpy as np

from .local import to_latlon


def _rot_ned_from_body(yaw: float, pitch: float, roll: float) -> np.ndarray:
    cy, sy, cp, sp, cr, sr = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch), math.cos(roll), math.sin(roll)
    Rz = np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]])
    Ry = np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]])
    Rx = np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]])
    return Rz @ Ry @ Rx


def pixel_to_ned_offset(px: float, py: float, img_w: int, img_h: int, hfov_deg: float,
                        alt_agl: float, yaw_deg: float = 0.0, pitch_deg: float = 0.0,
                        roll_deg: float = 0.0, cam_tilt_deg: float = 0.0,
                        vfov_deg: float | None = None) -> tuple[float, float] | None:
    """(kuzey, dogu) metre ofseti; isin zemine inmiyorsa None."""
    fx = (img_w / 2) / math.tan(math.radians(hfov_deg / 2))
    fy = (img_h / 2) / math.tan(math.radians(vfov_deg / 2)) if vfov_deg else fx   # kare piksel varsayimi
    rx, ry = (px - img_w / 2) / fx, (py - img_h / 2) / fy
    t = math.radians(cam_tilt_deg)
    z_c = np.array([math.sin(t), 0.0, math.cos(t)])
    x_c = np.array([0.0, 1.0, 0.0])
    y_c = np.cross(z_c, x_c)
    ray_body = rx * x_c + ry * y_c + z_c
    ray = _rot_ned_from_body(*map(math.radians, (yaw_deg, pitch_deg, roll_deg))) @ ray_body
    if ray[2] <= 1e-6:
        return None
    s = alt_agl / ray[2]
    return float(s * ray[0]), float(s * ray[1])


def pixel_to_gps(px: float, py: float, img_w: int, img_h: int, hfov_deg: float,
                 uav_lat: float, uav_lon: float, alt_agl: float, yaw_deg: float = 0.0,
                 pitch_deg: float = 0.0, roll_deg: float = 0.0, cam_tilt_deg: float = 0.0,
                 vfov_deg: float | None = None) -> tuple[float, float] | None:
    off = pixel_to_ned_offset(px, py, img_w, img_h, hfov_deg, alt_agl, yaw_deg, pitch_deg, roll_deg,
                              cam_tilt_deg, vfov_deg)
    if off is None:
        return None
    north, east = off
    return to_latlon(east, north, uav_lat, uav_lon)
