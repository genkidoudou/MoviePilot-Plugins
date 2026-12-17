# -*- coding: utf-8 -*-
"""把 quarkpansearch 注册成包，但不执行依赖 MoviePilot 的插件根 __init__.py。"""

from __future__ import annotations

import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PLUGIN_DIR = ROOT / "plugins.v3" / "quarkpansearch"
PLUGINS_V3 = ROOT / "plugins.v3"


def install() -> None:
    plugin = str(PLUGIN_DIR.resolve())
    while plugin in sys.path:
        sys.path.remove(plugin)

    v3 = str(PLUGINS_V3.resolve())
    if v3 not in sys.path:
        sys.path.insert(0, v3)

    existing = sys.modules.get("quarkpansearch")
    if existing is not None and getattr(existing, "__path__", None):
        if getattr(existing, "__file__", None) and "app.sdk" not in getattr(
            existing, "__dict__", {}
        ):
            return

    pkg = types.ModuleType("quarkpansearch")
    pkg.__path__ = [str(PLUGIN_DIR)]
    pkg.__file__ = str(PLUGIN_DIR / "__init__.py")
    pkg.__package__ = "quarkpansearch"
    sys.modules["quarkpansearch"] = pkg


install()
