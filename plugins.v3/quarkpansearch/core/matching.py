# -*- coding: utf-8 -*-
from __future__ import annotations

import re
from typing import Any

from ..search.types import SearchCandidate

_STRIP_CHARS = str.maketrans("", "", " ./-_[]()第季集")
_SE_RE = re.compile(r"S(\d{1,2})E(\d{1,3})", re.I)
_EP_RE = re.compile(r"第\s*(\d{1,3})\s*集")
_SEASON_RE = re.compile(r"第\s*(\d{1,2})\s*季")
_MOVIE_SEASON_PACK_RE = re.compile(r"第.+季")
_MOVIE_SE_RE = re.compile(r"S\d+E\d+", re.I)
_MEDIA_TYPE_ENUM_NAMES = {"TV", "MOVIE", "UNKNOWN"}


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


def looks_like_media_type_enum(obj: Any) -> bool:
    """宿主 search_torrents 传入的是 MediaType 枚举，不是 MediaInfo。"""
    if obj is None or isinstance(obj, (str, bytes, int, float, bool, dict)):
        return False
    if getattr(obj, "title", None):
        return False
    name = getattr(obj, "name", None)
    return isinstance(name, str) and name.upper() in _MEDIA_TYPE_ENUM_NAMES


def _normalize_media_type_text(text: Any) -> str:
    name = str(getattr(text, "name", "") or "")
    value = getattr(text, "value", text)
    raw = str(value if value is not None else "")
    upper = (name or raw).upper()
    if upper == "MOVIE" or raw in {"电影", "Movie", "movie", "MOVIE"}:
        return "movie"
    if upper == "TV" or raw in {"电视剧", "TV", "tv", "动漫", "动画", "综艺"}:
        return "tv"
    if "电影" in raw:
        return "movie"
    lower = raw.lower()
    if lower in {"movie", "tv"}:
        return lower
    return lower or name.lower()


def map_media_type(obj: Any) -> str:
    if obj is None or obj == "":
        return ""
    if isinstance(obj, str):
        return _normalize_media_type_text(obj)
    if looks_like_media_type_enum(obj):
        return _normalize_media_type_text(obj)
    nested = obj.get("type") if isinstance(obj, dict) else getattr(obj, "type", None)
    if nested is not None and nested is not obj:
        mapped = map_media_type(nested)
        if mapped:
            return mapped
    return ""


def _as_optional_int(value: Any) -> int | None:
    if value is None or value == "":
        return None
    if isinstance(value, (list, tuple)) and value:
        value = value[0]
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _attr(obj: Any, *names: str) -> Any:
    if obj is None:
        return None
    for name in names:
        if isinstance(obj, dict) and name in obj:
            value = obj.get(name)
            if value is not None:
                return value
        if hasattr(obj, name):
            value = getattr(obj, name)
            if value is not None:
                return value
    return None


def resolve_media_hint(
    keyword: str, mediainfo: Any = None
) -> tuple[str, str, int | None, int | None]:
    """从宿主 mtype / MediaInfo 解析策略 B 入参。

    MediaType 枚举的 name（TV/MOVIE）不能当作品名；此时用 keyword。
    没有真实标题时返回空 title，调用方应跳过标题过滤。
    """
    keyword = (keyword or "").strip()
    if mediainfo is None:
        return "", "", None, None
    media_type = map_media_type(mediainfo)
    if looks_like_media_type_enum(mediainfo):
        return keyword, media_type, None, None
    title = str(_attr(mediainfo, "title") or "").strip()
    if not title:
        name = _attr(mediainfo, "name")
        if name and str(name).upper() not in _MEDIA_TYPE_ENUM_NAMES:
            title = str(name).strip()
    if not title:
        title = keyword
    season = _as_optional_int(_attr(mediainfo, "season"))
    episode = _as_optional_int(_attr(mediainfo, "episode"))
    return title, media_type, season, episode


def filter_candidates(
    candidates: list[SearchCandidate],
    *,
    media_title: str = "",
    media_type: str = "",
    season: int | None = None,
    episode: int | None = None,
    drop_tv_titles_for_movie: bool = True,
) -> list[SearchCandidate]:
    drop_movie_tv = drop_tv_titles_for_movie and media_type in {"movie", "电影"}
    out: list[SearchCandidate] = []
    for item in candidates:
        if media_title and not titles_related(media_title, item.title):
            continue
        if _episode_conflicts(item.title, season, episode):
            continue
        if drop_movie_tv and _is_tv_title_for_movie(item.title):
            continue
        out.append(item)
    return out
