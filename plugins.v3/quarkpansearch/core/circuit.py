# -*- coding: utf-8 -*-
from __future__ import annotations

import time
from typing import Callable


class CircuitBreaker:
    def __init__(
        self,
        threshold: int = 3,
        cooldown_seconds: int = 60,
        clock: Callable[[], float] | None = None,
    ) -> None:
        self._threshold = max(1, int(threshold or 3))
        self._cooldown = max(0, int(cooldown_seconds or 0))
        self._clock = clock or time.time
        self._states: dict[str, dict] = {}

    def _state(self, source_id: str) -> dict:
        sid = source_id or ""
        if sid not in self._states:
            self._states[sid] = {"failures": 0, "open_until": 0.0}
        return self._states[sid]

    def allow(self, source_id: str) -> bool:
        now = float(self._clock())
        st = self._state(source_id)
        open_until = float(st.get("open_until") or 0.0)
        if now < open_until:
            return False
        if open_until > 0:
            st["failures"] = 0
            st["open_until"] = 0.0
        return True

    def record_success(self, source_id: str) -> None:
        st = self._state(source_id)
        st["failures"] = 0
        st["open_until"] = 0.0

    def record_failure(self, source_id: str) -> None:
        now = float(self._clock())
        st = self._state(source_id)
        st["failures"] = int(st.get("failures") or 0) + 1
        if st["failures"] >= self._threshold:
            st["open_until"] = now + self._cooldown

    def snapshot(self, source_id: str) -> dict:
        st = self._state(source_id)
        open_until = float(st.get("open_until") or 0.0)
        now = float(self._clock())
        return {
            "failures": int(st.get("failures") or 0),
            "open_until": open_until,
            "open": now < open_until,
        }


def describe_source_status(
    source_ids: list[str],
    enabled_sources: list[str] | None,
    circuit: CircuitBreaker | None,
) -> list[dict]:
    """数据页用：源 id + 启用 + 允许/冷却。"""
    enabled = set(enabled_sources or [])
    rows: list[dict] = []
    for sid in source_ids:
        snap = (
            circuit.snapshot(sid)
            if circuit is not None
            else {"open": False, "failures": 0, "open_until": 0.0}
        )
        open_ = bool(snap.get("open"))
        rows.append(
            {
                "id": sid,
                "enabled": sid in enabled,
                "allow": not open_,
                "cooling": open_,
                "failures": int(snap.get("failures") or 0),
                "open_until": float(snap.get("open_until") or 0.0),
            }
        )
    return rows
