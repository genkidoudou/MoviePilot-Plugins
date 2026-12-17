# -*- coding: utf-8 -*-
from __future__ import annotations
import sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "plugins.v3" / "quarkpansearch"))
from core.matching import filter_candidates, parse_episode_hint  # noqa: E402
from search.types import SearchCandidate  # noqa: E402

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

if __name__ == "__main__":
    unittest.main()
