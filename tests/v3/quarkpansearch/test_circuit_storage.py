# -*- coding: utf-8 -*-
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PLUGIN = ROOT / "plugins.v3" / "quarkpansearch"
sys.path.insert(0, str(PLUGIN))

from core.circuit import CircuitBreaker  # noqa: E402
from core.storage import PluginStore  # noqa: E402
from search.types import SearchCandidate  # noqa: E402


class CircuitStorageTests(unittest.TestCase):
    def test_candidate_fields(self):
        c = SearchCandidate(title="t", link="https://pan.quark.cn/s/abc")
        self.assertEqual(c.source, "")

    def test_circuit_opens_after_threshold(self):
        t = {"now": 1000.0}
        br = CircuitBreaker(threshold=2, cooldown_seconds=30, clock=lambda: t["now"])
        self.assertTrue(br.allow("pansou"))
        br.record_failure("pansou")
        self.assertTrue(br.allow("pansou"))
        br.record_failure("pansou")
        self.assertFalse(br.allow("pansou"))
        t["now"] = 1031.0
        self.assertTrue(br.allow("pansou"))

    def test_circuit_success_resets(self):
        br = CircuitBreaker(threshold=2, cooldown_seconds=30, clock=lambda: 0.0)
        br.record_failure("pansou")
        br.record_success("pansou")
        br.record_failure("pansou")
        self.assertTrue(br.allow("pansou"))

    def test_blacklist_ttl(self):
        data: dict = {}
        store = PluginStore(lambda k: data.get(k), lambda k, v: data.__setitem__(k, v))
        url = "https://pan.quark.cn/s/abc"
        self.assertFalse(store.is_blacklisted(url, now=1000))
        store.blacklist(url, reason="expired", ttl_seconds=10, now=1000)
        self.assertTrue(store.is_blacklisted(url, now=1005))
        self.assertFalse(store.is_blacklisted(url, now=1011))

    def test_snapshot_ttl(self):
        data: dict = {}
        store = PluginStore(lambda k: data.get(k), lambda k, v: data.__setitem__(k, v))
        url = "https://pan.quark.cn/s/abc"
        store.put_share_snapshot(url, {"file_count": 3, "title": "x"}, ttl_seconds=5, now=100)
        self.assertEqual(store.get_share_snapshot(url, now=102)["file_count"], 3)
        self.assertIsNone(store.get_share_snapshot(url, now=106))


if __name__ == "__main__":
    unittest.main()
