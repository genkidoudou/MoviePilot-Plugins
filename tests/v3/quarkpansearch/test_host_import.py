# -*- coding: utf-8 -*-
"""宿主式导入：只把 plugins.v3 加入 path，禁止插入插件目录本身。"""

from __future__ import annotations

import importlib
import sys
import unittest
from pathlib import Path

import pluginpkg  # noqa: F401

PLUGIN_DIR = pluginpkg.PLUGIN_DIR.resolve()
PLUGINS_V3 = pluginpkg.PLUGINS_V3.resolve()


def _resolved_sys_path() -> list[Path]:
    out: list[Path] = []
    for item in sys.path:
        try:
            out.append(Path(item).resolve())
        except OSError:
            continue
    return out


class HostStyleImportTests(unittest.TestCase):
    def test_plugin_dir_not_on_sys_path(self):
        self.assertNotIn(PLUGIN_DIR, _resolved_sys_path())
        self.assertIn(PLUGINS_V3, _resolved_sys_path())

    def test_import_search_pansou_as_package(self):
        mod = importlib.import_module("quarkpansearch.search.pansou")
        self.assertTrue(hasattr(mod, "PanSouSource"))
        self.assertTrue(mod.__name__.startswith("quarkpansearch."))

    def test_importlib_handlers_search_as_submodule(self):
        mod = importlib.import_module("quarkpansearch.handlers.search")
        self.assertEqual(mod.__name__, "quarkpansearch.handlers.search")
        self.assertTrue(hasattr(mod, "SearchHandler"))


if __name__ == "__main__":
    unittest.main()
