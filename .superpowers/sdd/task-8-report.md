# Task 8 Report: handlers/search + wire search_torrents

**Status:** DONE_WITH_CONCERNS  
**Branch:** `feat/quarkpansearch-1.4.0`  
**Commit:** `1d1a27d` `feat(quarkpansearch): wire multi-source search handler`

## What shipped

- `handlers/search.py` `SearchHandler` (explicit deps, no MP host):
  - `__init__(registry, circuit, store, config, site_id_provider, torrent_builder, enabled_provider, site_name)`
  - `search(keyword, *, site, mediainfo=None, selected_site_ids=None)`
  - Flow: `should_participate_search` → `registry.run` → drop blacklisted links → if `mediainfo` present `filter_candidates` (title/name, type, season, episode via `_pick`) → `torrent_builder(candidate, mediainfo)` (skip None)
- `__init__.py` (surgical):
  - `init_plugin` calls `_ensure_search_stack(config)`: `parse_search_config` + `CircuitBreaker` + `PluginStore(get_data, save_data)` + `SearchRegistry` with `PanSouSource` + `SeedHubSource`
  - `search_torrents` delegates to handler (page>0 still empty; `max_results` cap; log count)
  - `async_search_torrents` unchanged (`asyncio.to_thread` → `search_torrents`)
  - `_to_torrent_info` wraps `_build_torrent_info` (keeps `TorrentInfo.site` stamping + title black-words)
- Tests: `tests/v3/quarkpansearch/test_search_handler.py` — FakeRegistry + in-memory `PluginStore`; no MP host

## TDD

1. RED: `ModuleNotFoundError: No module named 'handlers.search'`
2. GREEN: SearchHandler + wire `__init__.py`

## Tests

Python: `E:\workspace\luyanan\MoviePilot\.venv\Scripts\python.exe`

- `python -m unittest tests.v3.quarkpansearch.test_search_handler -v` → **2 OK**
  - 3 candidates: blacklisted dropped, wrong episode dropped, good kept; `torrent_builder` sees mediainfo; `site=12`
  - disabled site filter: empty, registry not called
- `python -m unittest discover -s tests/v3/quarkpansearch -v` → **78 OK**

## Concerns

- Default `enabled_sources` is `pansou` + `seedhub` before Task 10 form exists, so live search now hits SeedHub (and may be slow / Cloudflare).
- `_ensure_search_stack` rebuilds circuit on every `init_plugin` (cooldown state resets on reload).
- Title `black_words` stays in `_to_torrent_info`, not in `SearchHandler` (preserves old loop, not in Task 8 flow list).
- No host-level test of `search_torrents` itself (TorrentInfo construction still needs MP).

## Follow-up (Important): source labels

**Commit:** `fix(quarkpansearch): use candidate.source in torrent labels`

- `_build_torrent_info` no longer hardcodes label `"PanSou"`.
- Labels are `["夸克", "网盘"]` plus `item["source"]` from `candidate.source` (`pansou` / `seedhub` / empty omitted).
- Helper `torrent_result_labels` in `util.py`; covered by `TorrentResultLabelsTests`.
- Re-run: `python -m unittest discover -s tests/v3/quarkpansearch -v` → **79 OK**.

## Follow-up (Important): pansou source id + search error logging

**Commit:** `fix(quarkpansearch): pansou source id and search error logging`

- `PanSouClient` default `source` is `"pansou"` (lowercase id), not `"PanSou"`.
- `PanSouSource` mapping uses the same default when the client row has no source.
- `SearchHandler.search` logs `logger.exception("quarkpansearch search failed")` on unexpected errors, then still returns `[]`.
- Tests: default source assertion; exception path uses `assertLogs`.
- Re-run: `python -m unittest discover -s tests/v3/quarkpansearch -v` → **81 OK**.
