# -*- coding: utf-8 -*-
from __future__ import annotations

import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PLUGIN = ROOT / "plugins.v3" / "quarkpansearch"
sys.path.insert(0, str(PLUGIN))

from core.circuit import CircuitBreaker, describe_source_status  # noqa: E402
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

    def test_list_blacklist_active_only(self):
        data: dict = {}
        store = PluginStore(lambda k: data.get(k), lambda k, v: data.__setitem__(k, v))
        now = time.time()
        store.blacklist("https://pan.quark.cn/s/dead", reason="old", ttl_seconds=10, now=now - 20)
        store.blacklist("https://pan.quark.cn/s/live", reason="hot", ttl_seconds=3600, now=now)
        rows = store.list_blacklist(limit=20)
        self.assertEqual(len(rows), 1)
        self.assertIn("live", rows[0]["url"])
        self.assertEqual(rows[0]["reason"], "hot")

    def test_circuit_snapshot(self):
        t = {"now": 1000.0}
        br = CircuitBreaker(threshold=2, cooldown_seconds=30, clock=lambda: t["now"])
        snap = br.snapshot("pansou")
        self.assertEqual(snap["failures"], 0)
        self.assertEqual(snap["open_until"], 0.0)
        self.assertFalse(snap["open"])
        br.record_failure("pansou")
        br.record_failure("pansou")
        snap = br.snapshot("pansou")
        self.assertEqual(snap["failures"], 2)
        self.assertEqual(snap["open_until"], 1030.0)
        self.assertTrue(snap["open"])

    def test_circuit_half_open_resets_failures(self):
        t = {"now": 1000.0}
        br = CircuitBreaker(threshold=2, cooldown_seconds=30, clock=lambda: t["now"])
        br.record_failure("pansou")
        br.record_failure("pansou")
        self.assertFalse(br.allow("pansou"))
        t["now"] = 1031.0
        self.assertTrue(br.allow("pansou"))
        snap = br.snapshot("pansou")
        self.assertEqual(snap["failures"], 0)
        self.assertFalse(snap["open"])
        br.record_failure("pansou")
        self.assertTrue(br.allow("pansou"))
        self.assertEqual(br.snapshot("pansou")["failures"], 1)

    def test_describe_source_status_allow_and_cooling(self):
        t = {"now": 1000.0}
        br = CircuitBreaker(threshold=1, cooldown_seconds=30, clock=lambda: t["now"])
        br.record_failure("seedhub")
        rows = describe_source_status(
            ["pansou", "seedhub"],
            enabled_sources=["pansou"],
            circuit=br,
        )
        by_id = {r["id"]: r for r in rows}
        self.assertTrue(by_id["pansou"]["enabled"])
        self.assertTrue(by_id["pansou"]["allow"])
        self.assertFalse(by_id["pansou"]["cooling"])
        self.assertFalse(by_id["seedhub"]["enabled"])
        self.assertFalse(by_id["seedhub"]["allow"])
        self.assertTrue(by_id["seedhub"]["cooling"])


if __name__ == "__main__":
    unittest.main()
