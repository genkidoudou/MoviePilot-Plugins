# -*- coding: utf-8 -*-
from __future__ import annotations

import unittest

import pluginpkg  # noqa: F401
from quarkpansearch.core.circuit import CircuitBreaker  # noqa: E402
from quarkpansearch.core.config import SearchSourceConfig, parse_search_config  # noqa: E402
from quarkpansearch.search.registry import SearchRegistry  # noqa: E402
from quarkpansearch.search.types import SearchCandidate  # noqa: E402


def _c(title: str, link: str, source: str = "") -> SearchCandidate:
    return SearchCandidate(title=title, link=link, source=source)


class FakeSource:
    def __init__(self, source_id: str, results=None, error=None) -> None:
        self.id = source_id
        self.results = list(results or [])
        self.error = error
        self.calls: list[dict] = []

    def search(self, keyword: str, *, timeout: int, refresh: bool = False):
        self.calls.append({"keyword": keyword, "timeout": timeout, "refresh": refresh})
        if self.error is not None:
            raise self.error
        return list(self.results)


class ParseSearchConfigTests(unittest.TestCase):
    def test_defaults_when_raw_none(self):
        cfg = parse_search_config(None)
        self.assertIsInstance(cfg, SearchSourceConfig)
        self.assertEqual(cfg.enabled_sources, ["pansou", "seedhub"])
        self.assertEqual(cfg.search_concurrency, 2)
        self.assertEqual(cfg.search_timeout, 20)
        self.assertEqual(cfg.search_retries, 1)
        self.assertEqual(cfg.circuit_threshold, 3)
        self.assertEqual(cfg.circuit_cooldown, 60)
        self.assertEqual(cfg.pansou_url, "http://pansou:8085")
        self.assertEqual(cfg.pansou_token, "")
        self.assertFalse(cfg.pansou_refresh)
        self.assertEqual(cfg.seedhub_base_url, "https://seedhub.cc")
        self.assertEqual(cfg.seedhub_movie_limit, 5)
        self.assertEqual(cfg.seedhub_link_limit, 10)
        self.assertEqual(cfg.blacklist_ttl, 86400)
        self.assertEqual(cfg.snapshot_ttl, 3600)
        self.assertTrue(cfg.drop_tv_titles_for_movie)

    def test_overrides_and_hours_to_seconds(self):
        cfg = parse_search_config(
            {
                "enabled_sources": ["seedhub"],
                "search_concurrency": "4",
                "search_timeout": 15,
                "search_retries": 2,
                "circuit_threshold": 5,
                "circuit_cooldown": 90,
                "pansou_url": "http://ps:1/",
                "pansou_token": "tok",
                "pansou_refresh": True,
                "seedhub_base_url": "https://example.test",
                "seedhub_movie_limit": 7,
                "seedhub_link_limit": 3,
                "blacklist_ttl_hours": 2,
                "snapshot_ttl": 10,
                "drop_tv_titles_for_movie": False,
            }
        )
        self.assertEqual(cfg.enabled_sources, ["seedhub"])
        self.assertEqual(cfg.search_concurrency, 4)
        self.assertEqual(cfg.search_timeout, 15)
        self.assertEqual(cfg.search_retries, 2)
        self.assertEqual(cfg.circuit_threshold, 5)
        self.assertEqual(cfg.circuit_cooldown, 90)
        self.assertEqual(cfg.pansou_url, "http://ps:1")
        self.assertEqual(cfg.pansou_token, "tok")
        self.assertTrue(cfg.pansou_refresh)
        self.assertEqual(cfg.seedhub_base_url, "https://example.test")
        self.assertEqual(cfg.seedhub_movie_limit, 7)
        self.assertEqual(cfg.seedhub_link_limit, 3)
        self.assertEqual(cfg.blacklist_ttl, 7200)
        self.assertEqual(cfg.snapshot_ttl, 10)
        self.assertFalse(cfg.drop_tv_titles_for_movie)


class SearchRegistryTests(unittest.TestCase):
    def test_merge_dedupe_and_circuit_skips_raiser(self):
        fail = FakeSource("boom", error=RuntimeError("down"))
        ok = FakeSource(
            "ok",
            results=[
                _c("first", "https://pan.quark.cn/s/dup", "ok"),
                _c("unique-ok", "https://pan.quark.cn/s/okonly", "ok"),
            ],
        )
        also = FakeSource(
            "also",
            results=[
                _c("dup-from-also", "https://pan.quark.cn/s/dup", "also"),
                _c("unique-also", "https://pan.quark.cn/s/alsoonly", "also"),
            ],
        )
        registry = SearchRegistry()
        registry.register(fail)
        registry.register(ok)
        registry.register(also)

        cfg = parse_search_config(
            {
                "enabled_sources": ["boom", "ok", "also"],
                "search_concurrency": 2,
                "search_timeout": 9,
                "circuit_threshold": 2,
                "circuit_cooldown": 60,
                "pansou_refresh": True,
            }
        )
        clock = {"now": 1000.0}
        circuit = CircuitBreaker(threshold=2, cooldown_seconds=60, clock=lambda: clock["now"])

        first = registry.run("keyword", config=cfg, circuit=circuit)
        links = [c.link for c in first]
        self.assertEqual(
            links,
            [
                "https://pan.quark.cn/s/dup",
                "https://pan.quark.cn/s/okonly",
                "https://pan.quark.cn/s/alsoonly",
            ],
        )
        self.assertEqual(first[0].title, "first")
        self.assertEqual(len(fail.calls), 1)
        self.assertEqual(fail.calls[0], {"keyword": "keyword", "timeout": 9, "refresh": True})
        self.assertTrue(circuit.allow("boom"))

        registry.run("keyword", config=cfg, circuit=circuit)
        self.assertEqual(len(fail.calls), 2)
        self.assertFalse(circuit.allow("boom"))

        third = registry.run("keyword", config=cfg, circuit=circuit)
        self.assertEqual(len(fail.calls), 2)
        self.assertEqual(len({c.link for c in third}), 3)
        self.assertTrue(circuit.allow("ok"))
        self.assertTrue(circuit.allow("also"))

    def test_skips_disabled_and_empty_is_success(self):
        empty = FakeSource("empty", results=[])
        disabled = FakeSource(
            "off",
            results=[_c("hidden", "https://pan.quark.cn/s/hidden", "off")],
        )
        registry = SearchRegistry()
        registry.register(empty)
        registry.register(disabled)
        cfg = parse_search_config({"enabled_sources": ["empty"], "circuit_threshold": 1})
        circuit = CircuitBreaker(threshold=1, cooldown_seconds=60, clock=lambda: 0.0)

        out = registry.run("kw", config=cfg, circuit=circuit)
        self.assertEqual(out, [])
        self.assertEqual(len(empty.calls), 1)
        self.assertEqual(len(disabled.calls), 0)
        self.assertTrue(circuit.allow("empty"))

    def test_future_timeout_records_failure(self):
        import time as time_mod

        class SlowSource:
            id = "slow"

            def search(self, keyword, *, timeout, refresh=False):
                time_mod.sleep(0.8)
                return [_c("late", "https://pan.quark.cn/s/late", "slow")]

        registry = SearchRegistry()
        registry.register(SlowSource())
        cfg = parse_search_config(
            {
                "enabled_sources": ["slow"],
                "search_timeout": 1,
                "circuit_threshold": 1,
                "circuit_cooldown": 60,
            }
        )
        cfg.search_timeout = 0.2
        circuit = CircuitBreaker(threshold=1, cooldown_seconds=60, clock=lambda: 0.0)
        out = registry.run("kw", config=cfg, circuit=circuit)
        self.assertEqual(out, [])
        self.assertFalse(circuit.allow("slow"))


if __name__ == "__main__":
    unittest.main()
