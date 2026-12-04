"""Cok IHA tekillestirme: sinif bazli Hungarian eslestirme + sabit hizli Kalman filtresi.
Girdi: yerel metre koordinatinda tespitler (piksel -> GPS sonrasi). Ayni hayvan/hasar birden fazla
karede veya IHA'da gorulse tek kayit tutulur."""
from __future__ import annotations
from dataclasses import dataclass, field

import numpy as np
from scipy.optimize import linear_sum_assignment


@dataclass
class Detection:
    x: float
    y: float
    cls: str
    conf: float = 1.0
    t: float = 0.0
    source: str = ""


@dataclass
class Track:
    id: int
    cls: str
    x: np.ndarray          # [x, y, vx, vy]
    P: np.ndarray
    last_t: float
    hits: int = 1
    sources: set = field(default_factory=set)

    @property
    def position(self) -> tuple[float, float]:
        return float(self.x[0]), float(self.x[1])


class MultiTargetTracker:
    def __init__(self, gate_m: float = 3.0, meas_sigma_m: float = 1.5, accel_sigma: float = 0.05,
                 min_hits: int = 1):
        self.gate, self.R, self.q, self.min_hits = gate_m, meas_sigma_m ** 2, accel_sigma ** 2, min_hits
        self.tracks: list[Track] = []
        self._next = 1

    def _predict(self, tr: Track, t: float) -> None:
        dt = max(t - tr.last_t, 0.0)
        F = np.eye(4); F[0, 2] = F[1, 3] = dt
        G = np.array([[dt * dt / 2, 0], [0, dt * dt / 2], [dt, 0], [0, dt]])
        tr.x = F @ tr.x
        tr.P = F @ tr.P @ F.T + G @ G.T * self.q
        tr.last_t = t

    def _update(self, tr: Track, d: Detection) -> None:
        H = np.array([[1, 0, 0, 0], [0, 1, 0, 0]], float)
        S = H @ tr.P @ H.T + np.eye(2) * self.R
        K = tr.P @ H.T @ np.linalg.inv(S)
        tr.x = tr.x + K @ (np.array([d.x, d.y]) - H @ tr.x)
        tr.P = (np.eye(4) - K @ H) @ tr.P
        tr.hits += 1
        if d.source:
            tr.sources.add(d.source)

    def update(self, dets: list[Detection]) -> list[Track]:
        """Ayni zaman damgali/yakin bir tespit grubunu isler."""
        if not dets:
            return self.tracks
        t = max(d.t for d in dets)
        for tr in self.tracks:
            self._predict(tr, t)
        for cls in {d.cls for d in dets}:
            ds = [d for d in dets if d.cls == cls]
            trs = [tr for tr in self.tracks if tr.cls == cls]
            matched_d: set[int] = set()
            if trs:
                cost = np.array([[np.hypot(tr.x[0] - d.x, tr.x[1] - d.y) for d in ds] for tr in trs])
                big = 1e6
                cost_g = np.where(cost > self.gate, big, cost)
                for i, j in zip(*linear_sum_assignment(cost_g)):
                    if cost_g[i, j] < big:
                        self._update(trs[i], ds[j])
                        matched_d.add(j)
            for j, d in enumerate(ds):
                if j not in matched_d:
                    P = np.diag([self.R, self.R, 4.0, 4.0])
                    self.tracks.append(Track(self._next, cls, np.array([d.x, d.y, 0.0, 0.0]), P, d.t,
                                             sources={d.source} if d.source else set()))
                    self._next += 1
        return self.tracks

    def confirmed(self) -> list[Track]:
        return [t for t in self.tracks if t.hits >= self.min_hits]

    def counts(self) -> dict[str, int]:
        out: dict[str, int] = {}
        for t in self.confirmed():
            out[t.cls] = out.get(t.cls, 0) + 1
        return out
