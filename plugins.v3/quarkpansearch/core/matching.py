# -*- coding: utf-8 -*-
from __future__ import annotations

import re

from search.types import SearchCandidate

_STRIP_CHARS = str.maketrans("", "", " ./-_[]()第季集")
_SE_RE = re.compile(r"S(\d{1,2})E(\d{1,3})", re.I)
_EP_RE = re.compile(r"第\s*(\d{1,3})\s*集")
_SEASON_RE = re.compile(r"第\s*(\d{1,2})\s*季")
_MOVIE_SEASON_PACK_RE = re.compile(r"第.+季")
_MOVIE_SE_RE = re.compile(r"S\d+E\d+", re.I)


def parse_episode_hint(title: str) -> tuple[int | None, int | None]:
    m = _SE_RE.search(title or "")
    if m:
        return int(m.group(1)), int(m.group(2))
    season: int | None = None
    episode: int | None = None
    sm = _SEASON_RE.search(title or "")
    if sm:
        season = int(sm.group(1))
    em = _EP_RE.search(title or "")
    if em:
        episode = int(em.group(1))
    return season, episode


def _core(text: str) -> str:
    return (text or "").lower().translate(_STRIP_CHARS)


def titles_related(media_title: str, candidate_title: str) -> bool:
    media_core = _core(media_title)
    cand_core = _core(candidate_title)
    if len(media_core) < 2 or len(cand_core) < 2:
        return False
    return media_core in cand_core or cand_core in media_core


def _episode_conflicts(
    title: str,
    season: int | None,
    episode: int | None,
) -> bool:
    parsed_season, parsed_episode = parse_episode_hint(title)
    if season is not None and parsed_season is not None and parsed_season != season:
        return True
    if episode is not None and parsed_episode is not None and parsed_episode != episode:
        return True
    return False


def _is_tv_title_for_movie(title: str) -> bool:
    return bool(_MOVIE_SEASON_PACK_RE.search(title) or _MOVIE_SE_RE.search(title))


def filter_candidates(
    candidates: list[SearchCandidate],
    *,
    media_title: str = "",
    media_type: str = "",
    season: int | None = None,
    episode: int | None = None,
    drop_tv_titles_for_movie: bool = True,
) -> list[SearchCandidate]:
    if not media_title:
        return list(candidates)
    drop_movie_tv = drop_tv_titles_for_movie and media_type in {"movie", "电影"}
    out: list[SearchCandidate] = []
    for item in candidates:
        if not titles_related(media_title, item.title):
            continue
        if _episode_conflicts(item.title, season, episode):
            continue
        if drop_movie_tv and _is_tv_title_for_movie(item.title):
            continue
        out.append(item)
    return out
