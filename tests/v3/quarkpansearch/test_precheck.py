# -*- coding: utf-8 -*-
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PLUGIN = ROOT / "plugins.v3" / "quarkpansearch"
sys.path.insert(0, str(PLUGIN))

from core.storage import PluginStore  # noqa: E402
from drive.quark.precheck import classify_share_error, precheck_share  # noqa: E402


def _store() -> tuple[PluginStore, dict]:
    data: dict = {}
    store = PluginStore(lambda k: data.get(k), lambda k, v: data.__setitem__(k, v))
    return store, data


class ClassifyShareErrorTests(unittest.TestCase):
    def test_ok_when_flag_true(self):
        self.assertEqual(classify_share_error(True, "分享有效"), "ok")
        self.assertEqual(classify_share_error(True, "expired"), "ok")

    def test_expired_keywords(self):
        for msg in (
            "分享已失效",
            "链接过期了",
            "文件不存在",
            "分享已取消",
            "share deleted",
            "EXPIRED link",
        ):
            with self.subTest(msg=msg):
                self.assertEqual(classify_share_error(False, msg), "expired")

    def test_risk_keywords(self):
        for msg in ("HTTP 429", "操作过于频繁", "触发风控"):
            with self.subTest(msg=msg):
                self.assertEqual(classify_share_error(False, msg), "risk")

    def test_forbidden_keywords(self):
        for msg in ("禁止访问", "无权查看", "内容违规"):
            with self.subTest(msg=msg):
                self.assertEqual(classify_share_error(False, msg), "forbidden")

    def test_other_when_no_match(self):
        self.assertEqual(classify_share_error(False, "提取码错误"), "other")
        self.assertEqual(classify_share_error(False, ""), "other")

    def test_expired_wins_over_other_categories(self):
        self.assertEqual(classify_share_error(False, "失效且禁止"), "expired")


class PrecheckShareTests(unittest.TestCase):
    URL = "https://pan.quark.cn/s/abc"

    def test_blacklisted_short_circuit(self):
        store, _ = _store()
        store.blacklist(self.URL, reason="expired", ttl_seconds=86400)
        called = []

        def check_fn(url):
            called.append(url)
            return True, "ok", {"title": "x"}

        ok, msg, detail = precheck_share(store, check_fn, self.URL)
        self.assertFalse(ok)
        self.assertTrue(msg.startswith("分享已拉黑:"))
        self.assertIn("expired", msg)
        self.assertEqual(detail, {})
        self.assertEqual(called, [])

    def test_snapshot_hit_skips_check(self):
        store, _ = _store()
        snap = {"title": "cached", "file_count": 3}
        store.put_share_snapshot(self.URL, snap, ttl_seconds=3600)
        called = []

        def check_fn(url):
            called.append(url)
            return False, "should not run", {}

        ok, msg, detail = precheck_share(store, check_fn, self.URL)
        self.assertTrue(ok)
        self.assertEqual(msg, "snapshot")
        self.assertEqual(detail, snap)
        self.assertEqual(called, [])

    def test_expired_blacklists_and_fails(self):
        store, _ = _store()
        called = []

        def check_fn(url):
            called.append(url)
            return False, "分享地址已失效", {"body": {}}

        ok, msg, detail = precheck_share(
            store, check_fn, self.URL, blacklist_ttl=10
        )
        self.assertFalse(ok)
        self.assertEqual(msg, "分享地址已失效")
        self.assertEqual(detail, {})
        self.assertEqual(called, [self.URL])
        self.assertTrue(store.is_blacklisted(self.URL))

    def test_ok_writes_snapshot(self):
        store, _ = _store()

        def check_fn(url):
            return True, "分享有效", {"title": "三体", "file_count": 12, "body": {}}

        ok, msg, detail = precheck_share(
            store, check_fn, self.URL, snapshot_ttl=3600
        )
        self.assertTrue(ok)
        self.assertEqual(msg, "分享有效")
        self.assertEqual(detail.get("title"), "三体")
        self.assertEqual(detail.get("file_count"), 12)
        snap = store.get_share_snapshot(self.URL)
        self.assertEqual(snap, {"title": "三体", "file_count": 12})

    def test_ok_maps_count_to_file_count(self):
        store, _ = _store()

        def check_fn(url):
            return True, "ok", {"title": "t", "count": 5}

        ok, msg, detail = precheck_share(store, check_fn, self.URL)
        self.assertTrue(ok)
        self.assertEqual(detail["file_count"], 5)
        self.assertEqual(store.get_share_snapshot(self.URL)["file_count"], 5)

    def test_forbidden_does_not_blacklist(self):
        store, _ = _store()

        def check_fn(url):
            return False, "无权查看", {}

        ok, msg, detail = precheck_share(store, check_fn, self.URL)
        self.assertFalse(ok)
        self.assertEqual(msg, "无权查看")
        self.assertEqual(detail, {})
        self.assertFalse(store.is_blacklisted(self.URL))


if __name__ == "__main__":
    unittest.main()
