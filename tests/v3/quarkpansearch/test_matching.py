# -*- coding: utf-8 -*-
from __future__ import annotations

import unittest
from enum import Enum

import pluginpkg  # noqa: F401
from quarkpansearch.core.matching import (  # noqa: E402
    filter_candidates,
    parse_episode_hint,
    resolve_media_hint,
)
from quarkpansearch.search.types import SearchCandidate  # noqa: E402

def _c(title: str) -> SearchCandidate:
    return SearchCandidate(title=title, link="https://pan.quark.cn/s/x", source="t")

class MatchingTests(unittest.TestCase):
    def test_parse_se(self):
        self.assertEqual(parse_episode_hint("Foo S01E02"), (1, 2))
        self.assertEqual(parse_episode_hint("第3集"), (None, 3))

    def test_keep_when_no_media(self):
        items = [_c("无关")]
        self.assertEqual(filter_candidates(items), items)

    def test_drop_unrelated(self):
        out = filter_candidates([_c("完全无关合集")], media_title="三体")
        self.assertEqual(out, [])

    def test_drop_wrong_episode(self):
        out = filter_candidates(
            [_c("三体 S01E02"), _c("三体 S01E05 4K")],
            media_title="三体", season=1, episode=2,
        )
        self.assertEqual([x.title for x in out], ["三体 S01E02"])

    def test_keep_unparsed_episode(self):
        out = filter_candidates([_c("三体 全集")], media_title="三体", season=1, episode=2)
        self.assertEqual(len(out), 1)

    def test_movie_drops_season_pack(self):
        out = filter_candidates(
            [_c("某某 第2季"), _c("某某 2020")],
            media_title="某某", media_type="movie",
        )
        self.assertEqual([x.title for x in out], ["某某 2020"])

    def test_empty_title_skips_title_filter_keeps_type_filter(self):
        out = filter_candidates(
            [_c("某某 第2季"), _c("某某 2020")],
            media_title="",
            media_type="movie",
        )
        self.assertEqual([x.title for x in out], ["某某 2020"])

    def test_media_type_enum_is_not_used_as_title(self):
        class MediaType(Enum):
            TV = "电视剧"
            MOVIE = "电影"

        title, media_type, season, episode = resolve_media_hint("三体", MediaType.TV)
        self.assertEqual(title, "三体")
        self.assertEqual(media_type, "tv")
        self.assertIsNone(season)
        self.assertIsNone(episode)
        self.assertNotEqual(title, "TV")
        self.assertNotEqual(title, MediaType.TV.name)

        items = [_c("三体 S01E02"), _c("TV 晚会合集")]
        out = filter_candidates(items, media_title=title, media_type=media_type)
        self.assertEqual([x.title for x in out], ["三体 S01E02"])

        movie_title, movie_type, _, _ = resolve_media_hint("某某", MediaType.MOVIE)
        self.assertEqual(movie_title, "某某")
        self.assertEqual(movie_type, "movie")

    def test_media_type_enum_without_keyword_skips_title_filter(self):
        class MediaType(Enum):
            TV = "电视剧"

        title, media_type, _, _ = resolve_media_hint("", MediaType.TV)
        self.assertEqual(title, "")
        self.assertEqual(media_type, "tv")
        items = [_c("完全无关合集"), _c("TV 晚会")]
        out = filter_candidates(items, media_title=title, media_type=media_type)
        self.assertEqual(len(out), 2)


if __name__ == "__main__":
    unittest.main()
