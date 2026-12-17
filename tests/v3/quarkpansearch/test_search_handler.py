# -*- coding: utf-8 -*-
from __future__ import annotations

import unittest
from enum import Enum
from types import SimpleNamespace

import pluginpkg  # noqa: F401
from quarkpansearch.core.circuit import CircuitBreaker  # noqa: E402
from quarkpansearch.core.config import parse_search_config  # noqa: E402
from quarkpansearch.core.storage import PluginStore  # noqa: E402
from quarkpansearch.handlers.search import SearchHandler  # noqa: E402
from quarkpansearch.search.types import SearchCandidate  # noqa: E402


BLACK = "https://pan.quark.cn/s/blacklisted"
WRONG = "https://pan.quark.cn/s/wrong-ep"
GOOD = "https://pan.quark.cn/s/good"


def _store() -> PluginStore:
    data: dict = {}
    return PluginStore(lambda k: data.get(k), lambda k, v: data.__setitem__(k, v))


def _c(title: str, link: str) -> SearchCandidate:
    return SearchCandidate(title=title, link=link, source="fake")


class FakeRegistry:
    def __init__(self, results: list[SearchCandidate]) -> None:
        self.results = list(results)
        self.calls: list[dict] = []

    def run(self, keyword: str, *, config, circuit):
        self.calls.append({"keyword": keyword, "config": config, "circuit": circuit})
        return list(self.results)


def _handler(
    registry: FakeRegistry,
    store: PluginStore | None = None,
    *,
    site_id: int | None = 12,
    enabled: bool = True,
    site_name: str = "夸克盘搜",
    built: list | None = None,
) -> SearchHandler:
    store = store or _store()
    cfg = parse_search_config(None)
    circuit = CircuitBreaker()
    built = built if built is not None else []

    def torrent_builder(candidate, mediainfo):
        item = SimpleNamespace(
            title=candidate.title,
            link=candidate.link,
            site=site_id,
            mediainfo=mediainfo,
        )
        built.append(item)
        return item

    return SearchHandler(
        registry=registry,
        circuit=circuit,
        store=store,
        config=cfg,
        site_id_provider=lambda: site_id,
        torrent_builder=torrent_builder,
        enabled_provider=lambda: enabled,
        site_name=site_name,
    )


class SearchHandlerTests(unittest.TestCase):
    def test_drops_blacklisted_and_wrong_episode_keeps_good(self):
        registry = FakeRegistry(
            [
                _c("三体 S01E02", BLACK),
                _c("三体 S01E05 4K", WRONG),
                _c("三体 S01E02", GOOD),
            ]
        )
        store = _store()
        store.blacklist(BLACK, reason="expired", ttl_seconds=86400)
        built: list = []
        handler = _handler(registry, store, built=built)
        mediainfo = SimpleNamespace(
            title="三体",
            name="三体",
            season=1,
            episode=2,
            type="tv",
        )

        out = handler.search(
            "三体",
            site={},
            mediainfo=mediainfo,
            selected_site_ids=[],
        )

        self.assertEqual(len(registry.calls), 1)
        self.assertEqual(registry.calls[0]["keyword"], "三体")
        self.assertEqual([x.link for x in out], [GOOD])
        self.assertEqual([x.link for x in built], [GOOD])
        self.assertIs(out[0].mediainfo, mediainfo)
        self.assertEqual(out[0].site, 12)

    def test_site_filter_skips_registry(self):
        registry = FakeRegistry([_c("三体 S01E02", GOOD)])
        handler = _handler(registry, enabled=False)
        out = handler.search("三体", site={}, mediainfo=None, selected_site_ids=[])
        self.assertEqual(out, [])
        self.assertEqual(registry.calls, [])

    def test_unexpected_exception_is_logged_and_returns_empty(self):
        class BoomRegistry:
            def run(self, keyword: str, *, config, circuit):
                raise RuntimeError("boom")

        handler = _handler(BoomRegistry())  # type: ignore[arg-type]
        with self.assertLogs("quarkpansearch.handlers.search", level="ERROR") as cm:
            out = handler.search("三体", site={}, mediainfo=None, selected_site_ids=[])
        self.assertEqual(out, [])
        self.assertTrue(any("quarkpansearch search failed" in line for line in cm.output))

    def test_host_mtype_enum_uses_keyword_not_enum_name(self):
        class MediaType(Enum):
            TV = "电视剧"
            MOVIE = "电影"

        tv_show = "https://pan.quark.cn/s/tvshow"
        registry = FakeRegistry(
            [
                _c("三体 S01E02", GOOD),
                _c("TV 晚会合集", tv_show),
            ]
        )
        built: list = []
        handler = _handler(registry, built=built)
        out = handler.search(
            "三体",
            site={},
            mediainfo=MediaType.TV,
            selected_site_ids=[],
        )
        self.assertEqual([x.link for x in out], [GOOD])
        self.assertNotEqual(MediaType.TV.name, "三体")


if __name__ == "__main__":
    unittest.main()
