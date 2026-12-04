"""MAVSDK ile gorevi ucus kontrolcusune (veya SITL'e) yukler. mavsdk istege bagli bagimliliktir.
NOT: SITL ortami kurulmadigi icin bu modul henuz CALISTIRILARAK TEST EDILMEDI."""
from __future__ import annotations
import math


async def upload_and_start(waypoints: list[tuple[float, float]], alt_m: float, speed_mps: float,
                           trigger_distance_m: float | None = None, rtl_after: bool = True,
                           system_address: str = "udp://:14540", start: bool = False) -> None:
    from mavsdk import System
    from mavsdk.mission import MissionItem, MissionPlan

    nan = float("nan")
    cam = MissionItem.CameraAction.NONE
    items = [
        MissionItem(lat, lon, alt_m, speed_mps, True, nan, nan, cam, nan, nan, nan, nan,
                    trigger_distance_m if trigger_distance_m else nan, MissionItem.VehicleAction.NONE)
        for lat, lon in waypoints
    ]
    drone = System()
    await drone.connect(system_address=system_address)
    async for state in drone.core.connection_state():
        if state.is_connected:
            break
    await drone.mission.set_return_to_launch_after_mission(rtl_after)
    await drone.mission.upload_mission(MissionPlan(items))   # ucus kontrolcusunde saklanir: baglanti kopsa da surer
    if start:
        await drone.action.arm()
        await drone.mission.start_mission()
