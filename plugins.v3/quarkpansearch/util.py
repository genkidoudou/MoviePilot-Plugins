# -*- coding: utf-8 -*-
"""无宿主依赖的小工具，便于单测。"""

from __future__ import annotations

from typing import Any


def as_bool(value: Any, default: bool = False) -> bool:
    """配置页开关/字符串统一转 bool。显式 false/0/off/no/空串为 False。"""
    if value is None:
        return default
    if isinstance(value, str):
        return value.strip().lower() not in {"0", "false", "off", "no", ""}
    if value is False or value == 0:
        return False
    return bool(value)
