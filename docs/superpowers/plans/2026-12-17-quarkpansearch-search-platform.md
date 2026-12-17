# QuarkPanSearch Search Platform (1.4.0) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Refactor QuarkPanSearch into layered `core/search/drive/handlers`, harden PanSou, add SeedHub + circuit breaker, subscription matching B, share blacklist/precheck snapshot, and message/command/data-page direct transfer — still QAS for transfer, still site-shell A+B, still VForm (no Vue MF).

**Architecture:** `__init__.py` becomes a thin plugin shell. Search sources implement a common `SearchCandidate` + registry; handlers orchestrate MP hooks; `drive/quark` classifies QAS precheck failures and persists TTL blacklists via plugin `get_data`/`save_data`. No independent DB; no SearchChain monkey-patch.

**Tech Stack:** MoviePilot V3 plugin (`plugins.v3/quarkpansearch`), `requests`, `concurrent.futures`, unittest under `tests/v3/quarkpansearch` (host-free where possible).

**Spec:** `docs/superpowers/specs/2026-12-17-quarkpansearch-search-platform-design.md`

## Global Constraints

- Plugin id / class / package key: `QuarkPanSearch`; directory: `quarkpansearch`; keep alias `quarkpansearch = QuarkPanSearch`
- Bump to **1.4.0**; sync `package.v3.json` `version` + `history.v1.4.0`
- Transfer execution only via QAS; no self-built Quark transfer protocol
- Site shell path unchanged (`site_shell.py` + IndexerSites self-filter)
- No Vue module federation; config stays VForm; enhance `get_page()` only
- No SearchChain/SubscribeChain monkey-patch
- No progressive dual-layout migration — cut over to new tree directly
- Prefer UTF-8 source; if `__init__.py` is locked/garbled, edit via copy then replace
- Test runner: `python -m unittest tests.v3.quarkpansearch.test_<name> -v` from repo root (with `plugins.v3/quarkpansearch` on `sys.path` as existing tests do)

## File Structure

| File | Responsibility |
| --- | --- |
| `plugins.v3/quarkpansearch/core/__init__.py` | Re-exports |
| `plugins.v3/quarkpansearch/core/config.py` | Parse config dict → typed defaults (search sources, circuit, matching, blacklist TTL) |
| `plugins.v3/quarkpansearch/core/circuit.py` | In-memory per-source failure/cooldown ledger |
| `plugins.v3/quarkpansearch/core/matching.py` | Subscription matching strategy B (pure) |
| `plugins.v3/quarkpansearch/core/storage.py` | Blacklist + precheck snapshot helpers over get/save callables |
| `plugins.v3/quarkpansearch/search/types.py` | `SearchCandidate` dataclass |
| `plugins.v3/quarkpansearch/search/registry.py` | Source protocol + registry + concurrent runner |
| `plugins.v3/quarkpansearch/search/pansou/` | Hardened PanSou provider (move logic from `pansou.py`) |
| `plugins.v3/quarkpansearch/search/seedhub/` | SeedHub quark-only provider (`seedhub.cc` scrape + resolve) |
| `plugins.v3/quarkpansearch/drive/quark/precheck.py` | Classify QAS `check_share` outcomes |
| `plugins.v3/quarkpansearch/drive/quark/blacklist.py` | Thin wrappers around storage for share URLs |
| `plugins.v3/quarkpansearch/handlers/search.py` | Orchestrate sources → match → TorrentInfo build hooks |
| `plugins.v3/quarkpansearch/handlers/download.py` | Shared transfer pipeline (blacklist → precheck → QAS) |
| `plugins.v3/quarkpansearch/handlers/message.py` | Commands + MessageAction link extract |
| `plugins.v3/quarkpansearch/handlers/sync.py` | Cookie / SmartStrm / auto_unarchive sync facades |
| `plugins.v3/quarkpansearch/__init__.py` | Thin shell: lifecycle, events, form/page wiring |
| Delete after move: `plugins.v3/quarkpansearch/pansou.py` | Replaced by `search/pansou` |
| `tests/v3/quarkpansearch/test_*.py` | Host-free unit tests per module |
| `plugins.v3/quarkpansearch/README.md` | User-facing 1.4.0 notes |
| `package.v3.json` | Version + history |

**SeedHub note:** Public site is HTML (`seedhub.cc/s/{kw}/`, `seedhub.cc/movies/{id}/`, quark via `/link_start/?redirect_to=...`). Implement a small scraper client with injectable `session` (tests mock HTTP). Cap movies and quark resolves (defaults: 5 movies, 10 quark links). If Cloudflare blocks plain `requests`, add optional `cloudscraper` in `requirements.txt` only when proven necessary; keep tests mocked either way. Prefer reading odomu `search/seedhub` for field mapping if reachable at implement time.

---

### Task 1: SearchCandidate + circuit + storage (pure)

**Files:**
- Create: `plugins.v3/quarkpansearch/core/__init__.py`
- Create: `plugins.v3/quarkpansearch/core/circuit.py`
- Create: `plugins.v3/quarkpansearch/core/storage.py`
- Create: `plugins.v3/quarkpansearch/search/__init__.py`
- Create: `plugins.v3/quarkpansearch/search/types.py`
- Test: `tests/v3/quarkpansearch/test_circuit_storage.py`

**Interfaces:**
- Produces:
  - `@dataclass SearchCandidate`: `title: str`, `link: str`, `password: str = ""`, `source: str = ""`, `datetime: str = ""`, `description: str = ""`
  - `class CircuitBreaker`: `__init__(threshold: int = 3, cooldown_seconds: int = 60, clock: Callable[[], float] | None = None)`; `allow(source_id: str) -> bool`; `record_success(source_id: str) -> None`; `record_failure(source_id: str) -> None`; `snapshot(source_id: str) -> dict`
  - `class PluginStore`: `__init__(get_data: Callable, save_data: Callable)`; blacklist methods: `is_blacklisted(url: str, now: float | None = None) -> bool`; `blacklist(url: str, reason: str, ttl_seconds: int = 86400, now: float | None = None) -> None`; `list_blacklist(limit: int = 20) -> list[dict]`; snapshot: `get_share_snapshot(url: str) -> dict | None`; `put_share_snapshot(url: str, data: dict, ttl_seconds: int = 3600, now: float | None = None) -> None`
  - Storage keys: `"share_blacklist"`, `"share_snapshots"` (dicts keyed by normalized URL)

- [ ] **Step 1: Write the failing tests**

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest tests.v3.quarkpansearch.test_circuit_storage -v`  
Expected: FAIL (ImportError / module not found)

- [ ] **Step 3: Implement minimal modules**

`search/types.py`:

```python
# -*- coding: utf-8 -*-
from __future__ import annotations
from dataclasses import dataclass

@dataclass
class SearchCandidate:
    title: str
    link: str
    password: str = ""
    source: str = ""
    datetime: str = ""
    description: str = ""
```

`core/circuit.py`: dict of `{failures: int, open_until: float}`; `allow` false while `now < open_until`; on failure increment and if `>= threshold` set `open_until = now + cooldown`; success zeros failures and clears open_until.

`core/storage.py`: normalize URL with same rules as quark share cleaner (strip query except pwd optional — for blacklist key use scheme+netloc+path only, lower host). Persist dict `{url: {"reason", "until"}}` and `{url: {"data", "until"}}`.

Empty `core/__init__.py` and `search/__init__.py`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m unittest tests.v3.quarkpansearch.test_circuit_storage -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add plugins.v3/quarkpansearch/core plugins.v3/quarkpansearch/search/types.py plugins.v3/quarkpansearch/search/__init__.py tests/v3/quarkpansearch/test_circuit_storage.py
git commit -m "feat(quarkpansearch): add SearchCandidate, circuit breaker, plugin store"
```

---

### Task 2: Matching strategy B (pure)

**Files:**
- Create: `plugins.v3/quarkpansearch/core/matching.py`
- Test: `tests/v3/quarkpansearch/test_matching.py`

**Interfaces:**
- Consumes: `SearchCandidate`
- Produces:
  - `parse_episode_hint(title: str) -> tuple[int | None, int | None]`  # (season, episode)
  - `titles_related(media_title: str, candidate_title: str) -> bool`
  - `filter_candidates(candidates: list[SearchCandidate], *, media_title: str = "", media_type: str = "", season: int | None = None, episode: int | None = None, drop_tv_titles_for_movie: bool = True) -> list[SearchCandidate]`

Rules (exact):
- Empty `media_title` ⇒ return candidates unchanged (still list copy).
- Related: normalize by lowercasing, strip spaces/`./-/_/[]()/第季集`, require media core in candidate or candidate core in media (min core length 2).
- Episode parse: `(?i)S(\d{1,2})E(\d{1,3})` or `第\s*(\d{1,3})\s*集` (season None if only 集); also `第\s*(\d{1,2})\s*季`.
- If season/episode provided and candidate parsed conflicting numbers ⇒ drop.
- If candidate has no parseable ep ⇒ keep.
- If `media_type` in `{"movie","电影"}` and `drop_tv_titles_for_movie` and title matches `第.+季` or `S\d+E\d+` ⇒ drop.

- [ ] **Step 1: Write the failing tests**

```python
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
```

- [ ] **Step 2: Run tests — expect FAIL**

Run: `python -m unittest tests.v3.quarkpansearch.test_matching -v`

- [ ] **Step 3: Implement `core/matching.py`**

Implement the rules above with `re` only; no host imports.

- [ ] **Step 4: Run tests — expect PASS**

- [ ] **Step 5: Commit**

```bash
git add plugins.v3/quarkpansearch/core/matching.py tests/v3/quarkpansearch/test_matching.py
git commit -m "feat(quarkpansearch): add subscription matching strategy B"
```

---

### Task 3: Config defaults + search registry runner

**Files:**
- Create: `plugins.v3/quarkpansearch/core/config.py`
- Create: `plugins.v3/quarkpansearch/search/registry.py`
- Test: `tests/v3/quarkpansearch/test_registry.py`

**Interfaces:**
- Produces:
  - `SearchSourceConfig` dataclass fields: `enabled_sources: list[str]` (default `["pansou","seedhub"]`), `search_concurrency: int = 2`, `search_timeout: int = 20`, `search_retries: int = 1`, `circuit_threshold: int = 3`, `circuit_cooldown: int = 60`, `pansou_url: str`, `pansou_token: str`, `pansou_refresh: bool`, `seedhub_base_url: str = "https://seedhub.cc"`, `seedhub_movie_limit: int = 5`, `seedhub_link_limit: int = 10`, `blacklist_ttl: int = 86400`, `snapshot_ttl: int = 3600`, `drop_tv_titles_for_movie: bool = True`
  - `parse_search_config(raw: dict | None) -> SearchSourceConfig`
  - Protocol `SearchSource`: `id: str`; `search(keyword: str, *, timeout: int, refresh: bool = False) -> list[SearchCandidate]` (raises or returns; runner catches)
  - `class SearchRegistry`: `register(source: SearchSource)`; `run(keyword, *, config: SearchSourceConfig, circuit: CircuitBreaker) -> list[SearchCandidate]` — concurrent, skip if not in enabled or circuit open; on exception `record_failure`; on empty after call still success if no exception; dedupe by `link`

- [ ] **Step 1: Failing tests** with two fake sources — one raises twice then circuit skips; merge+dedupe by link.

- [ ] **Step 2: Run — expect FAIL**

- [ ] **Step 3: Implement config + registry** using `ThreadPoolExecutor(max_workers=config.search_concurrency)`.

- [ ] **Step 4: Run — expect PASS**

- [ ] **Step 5: Commit**

```bash
git add plugins.v3/quarkpansearch/core/config.py plugins.v3/quarkpansearch/search/registry.py tests/v3/quarkpansearch/test_registry.py
git commit -m "feat(quarkpansearch): add search config and concurrent registry"
```

---

### Task 4: Harden PanSou as search provider

**Files:**
- Create: `plugins.v3/quarkpansearch/search/pansou/__init__.py`
- Create: `plugins.v3/quarkpansearch/search/pansou/client.py` (move+harden from `pansou.py`)
- Create: `plugins.v3/quarkpansearch/search/pansou/provider.py`
- Modify: `tests/v3/quarkpansearch/test_helpers.py` (import paths)
- Delete: `plugins.v3/quarkpansearch/pansou.py` after providers work
- Keep root re-export only if something still needs `from pansou import ...` during cutover — prefer update all imports and delete

**Interfaces:**
- Produces:
  - `normalize_quark_url`, `is_quark_share` (same behavior as today)
  - `class PanSouClient` with `search(...)` retries: on `_request_json` both POST/GET fail, retry whole search up to `retries` with same timeout
  - `class PanSouSource`: `id = "pansou"`; `__init__(base_url, token="", timeout=20, retries=1, refresh=False)`; `search(keyword, **_) -> list[SearchCandidate]` mapping client dicts

- [ ] **Step 1: Add `tests/v3/quarkpansearch/test_pansou_source.py`**

Use `unittest.mock` to stub `requests.request`: first call raises, second returns merge payload with two quark links (one duplicate URL) → one candidate; non-quark filtered.

- [ ] **Step 2: Run — expect FAIL**

- [ ] **Step 3: Implement `search/pansou/*`; update `test_helpers` imports to `from search.pansou.client import ...`; delete root `pansou.py`; grep repo for `from pansou` / `import pansou` and fix.

- [ ] **Step 4: Run**

```text
python -m unittest tests.v3.quarkpansearch.test_pansou_source tests.v3.quarkpansearch.test_helpers -v
```

Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add plugins.v3/quarkpansearch/search/pansou tests/v3/quarkpansearch/test_pansou_source.py tests/v3/quarkpansearch/test_helpers.py
git rm plugins.v3/quarkpansearch/pansou.py
git commit -m "feat(quarkpansearch): move PanSou into search provider with retries"
```

---

### Task 5: SeedHub provider (quark-only)

**Files:**
- Create: `plugins.v3/quarkpansearch/search/seedhub/__init__.py`
- Create: `plugins.v3/quarkpansearch/search/seedhub/client.py`
- Create: `plugins.v3/quarkpansearch/search/seedhub/provider.py`
- Test: `tests/v3/quarkpansearch/test_seedhub_source.py`

**Interfaces:**
- Produces:
  - `class SeedHubClient`: `__init__(base_url: str = "https://seedhub.cc", timeout: int = 20, session=None)`; `search_movies(keyword: str, limit: int) -> list[dict]` with `id`,`title`; `fetch_quark_links(movie_id: str, limit: int) -> list[dict]` with `title`,`url`,`password`
  - `class SeedHubSource`: `id = "seedhub"`; builds candidates; skips non-quark

Implementation sketch for `client.py` (adjust selectors if live HTML differs; tests use fixtures):

```python
# search: GET {base}/s/{quote(keyword)}/
# parse movie cards → id + title (regex href /movies/(\d+)/ and title text)
# detail: GET {base}/movies/{id}/
# find quark redirect hrefs containing link_start or pan.quark.cn
# if link_start: GET follow allow_redirects / parse final pan.quark.cn/s/...
```

- [ ] **Step 1: Failing tests** with HTML fixtures as strings passed through mocked `session.get().text` / `.url`.

- [ ] **Step 2: Run — expect FAIL**

- [ ] **Step 3: Implement client+provider; registerable via `SeedHubSource(base_url=..., timeout=..., movie_limit=..., link_limit=...)`.**

- [ ] **Step 4: Run — expect PASS**

- [ ] **Step 5: Commit**

```bash
git add plugins.v3/quarkpansearch/search/seedhub tests/v3/quarkpansearch/test_seedhub_source.py
git commit -m "feat(quarkpansearch): add SeedHub quark search source"
```

---

### Task 6: Quark precheck classify + blacklist helpers

**Files:**
- Create: `plugins.v3/quarkpansearch/drive/__init__.py`
- Create: `plugins.v3/quarkpansearch/drive/quark/__init__.py`
- Create: `plugins.v3/quarkpansearch/drive/quark/precheck.py`
- Create: `plugins.v3/quarkpansearch/drive/quark/blacklist.py`
- Test: `tests/v3/quarkpansearch/test_precheck.py`

**Interfaces:**
- Consumes: `PluginStore`, QAS `check_share` result shape `(ok: bool, msg: str, detail: dict)`
- Produces:
  - `classify_share_error(ok: bool, msg: str) -> str` → one of `ok|expired|forbidden|risk|other`
  - Treat as expired if msg contains any of: `失效`, `过期`, `不存在`, `取消`, `deleted`, `expired` (casefold)
  - `risk` if `429`, `频繁`, `风控`
  - `forbidden` if `禁止`, `无权`, `违规`
  - `def precheck_share(store: PluginStore, check_fn, url: str, *, blacklist_ttl=86400, snapshot_ttl=3600) -> tuple[bool, str, dict]`:
    1. if blacklisted → `(False, "分享已拉黑: ...", {})`
    2. if snapshot hit → `(True, "snapshot", snapshot)`
    3. call `check_fn(url)`; on expired → blacklist + fail; on ok → put snapshot `{title, file_count}` from detail if present

- [ ] **Step 1–5:** TDD as above; commit `feat(quarkpansearch): add quark precheck classification and blacklist`

---

### Task 7: handlers/download shared transfer pipeline

**Files:**
- Create: `plugins.v3/quarkpansearch/handlers/__init__.py`
- Create: `plugins.v3/quarkpansearch/handlers/download.py`
- Test: `tests/v3/quarkpansearch/test_download_handler.py` (mock QAS + store; no MP host)

**Interfaces:**
- Produces:
  - `dataclass TransferRequest`: `shareurl`, `password=""`, `title=""`, `savepath=""`, `media=None`
  - `dataclass TransferResult`: `ok: bool`, `message: str`, `savepath: str = ""`
  - `class TransferService`:
    - `__init__(self, *, qas_client, store: PluginStore, config_getter: Callable[[], dict], interval_guard: Callable[[], tuple[bool,str]], build_savepath: Callable[..., str], after_success: Callable[[TransferResult, TransferRequest], None] | None = None)`
    - `transfer(req: TransferRequest) -> TransferResult` runs: normalize URL → blacklist/precheck → QAS add_task/run_now per existing flags (`run_now`, `persist_task`, `auto_unarchive` from config_getter) → append history via store/plugin callbacks

Extract logic from current `__init__.py` transfer paths (`api_transfer`, ResourceDownload handler, page retry) into this service; keep behavior flags identical.

- [ ] **Step 1: Write tests** for: blacklisted short-circuit; precheck fail; happy path calls qas; interval_guard block.

- [ ] **Step 2–4:** Implement + PASS

- [ ] **Step 5: Commit** `feat(quarkpansearch): extract shared QAS transfer service`

---

### Task 8: handlers/search + wire search_torrents

**Files:**
- Create: `plugins.v3/quarkpansearch/handlers/search.py`
- Modify: `plugins.v3/quarkpansearch/__init__.py` (`search_torrents` / `async_search_torrents` delegate)
- Test: `tests/v3/quarkpansearch/test_search_handler.py`

**Interfaces:**
- Produces:
  - `class SearchHandler`:
    - `__init__(plugin_ref)` or explicit deps: registry, circuit, store, config, site_id provider, torrent builder callback
    - `search(keyword, *, site, mediainfo=None, selected_site_ids=None) -> list` of objects produced by `torrent_builder(candidate, mediainfo)`
  - Flow: `should_participate_search` → drop blacklisted links after registry → if mediainfo present call `filter_candidates` with title/type/season/episode from mediainfo attributes (`title`/`name`/`season`/`episode`/`type` with `_pick`-style getattr) → map to TorrentInfo via existing `_to_torrent_info` moved or wrapped

- [ ] **Step 1: Unit test SearchHandler with fake registry returning 3 candidates (1 blacklisted, 1 wrong ep, 1 good).**

- [ ] **Step 2–4:** Implement; change `__init__.py` `search_torrents` to call handler; keep `TorrentInfo.site` stamping.

- [ ] **Step 5: Commit** `feat(quarkpansearch): wire multi-source search handler`

---

### Task 9: Message / command / PluginAction direct transfer

**Files:**
- Create: `plugins.v3/quarkpansearch/handlers/message.py`
- Modify: `plugins.v3/quarkpansearch/__init__.py` — `get_command`, register `EventType.MessageAction` (+ `PluginAction` if used for command payload), `EventType.CommandExcute` if required by host for registered commands
- Test: `tests/v3/quarkpansearch/test_message_handler.py`

**Interfaces:**
- Produces:
  - `QUARK_URL_RE` extracting all `https?://pan\.quark\.cn/s/[0-9a-zA-Z]+` (optional `?pwd=`)
  - `extract_quark_links(text: str) -> list[tuple[str,str]]` → `(url, password)`
  - `class MessageTransferHandler.handle_text(text: str) -> list[TransferResult]` serial with interval between items
  - Command dict: `{"cmd": "/quarktransfer", "event": "quarktransfer", "desc": "夸克转存", "category": "插件", "data": {"action": "quarktransfer"}}` — align field names with other V3 plugins in this repo if present; otherwise match MoviePilot `get_command` schema used by host

At implement time, open one official V3 plugin's `get_command` + message handler as template (e.g. under `plugins.v3/`) and mirror event payload keys (`event.event_data` text fields: `text`/`message`/`content`).

- [ ] **Step 1: Tests for extract + multi-link calls transfer N times**

- [ ] **Step 2–4:** Implement + wire events in `__init__.py`

- [ ] **Step 5: Commit** `feat(quarkpansearch): add command and message direct transfer`

---

### Task 10: VForm search-source section + data page enhancements

**Files:**
- Modify: `plugins.v3/quarkpansearch/__init__.py` — `get_form` add「搜索源」section; `get_page` add paste-transfer controls + source/circuit/blacklist panels; APIs for page actions
- Create: `plugins.v3/quarkpansearch/handlers/sync.py` if sync methods are still bulky — optional move of cookie/smartstrm helpers
- Modify: `init_plugin` to construct registry (PanSou+SeedHub), circuit, store, handlers

**Form fields (exact keys):**
- `enabled_sources` (array): options pansou / seedhub
- `search_concurrency` (int, default 2)
- `search_retries` (int, default 1)
- `circuit_threshold` (int, default 3)
- `circuit_cooldown` (int, default 60)
- `seedhub_base_url` (str)
- `blacklist_ttl_hours` (int, default 24) — convert to seconds in config parse
- `drop_tv_titles_for_movie` (bool, default true)
- Move `pansou_url`, `pansou_token`, `pansou_refresh`, `search_timeout` into this section

**Page:**
- Inputs: share URL, password; button → existing `/page_retry_transfer` or new `/page_paste_transfer`
- Display rows: source id + allow/cooling from `circuit.snapshot`
- Blacklist count + last 5 entries
- Keep existing history table

- [ ] **Step 1:** Manually verify form JSON structure still returns list/dict pair (no unit test for Vuetify tree required); add API smoke unittest for paste endpoint function with mocked TransferService if extracted as pure function.

- [ ] **Step 2–4:** Implement wiring; ensure `init_plugin` builds components once.

- [ ] **Step 5: Commit** `feat(quarkpansearch): add search-source form and data-page transfer UI`

---

### Task 11: Slim `__init__.py`, ResourceDownload delegate, docs + 1.4.0 package

**Files:**
- Modify: `plugins.v3/quarkpansearch/__init__.py` — ResourceDownload → `TransferService`; remove inlined search/transfer duplication left after Tasks 7–10; set `plugin_version = "1.4.0"`
- Modify: `plugins.v3/quarkpansearch/README.md`
- Modify: `package.v3.json`
- Run full unittest package

**README sections to add/update:**
- Multi-source (PanSou + SeedHub), circuit settings
- Matching B behavior
- Blacklist TTL
- Command `/quarktransfer` + message paste + data page
- Confirm site-shell still required for search participation

**package.v3.json history line (Chinese):**  
`v1.4.0`: `搜索平台化：分层重构；PanSou 加固 + SeedHub；熔断并发；订阅季集匹配；失效拉黑与消息/命令直达转存。`

- [ ] **Step 1: Run all plugin tests**

```bash
python -m unittest discover -s tests/v3/quarkpansearch -v
```

Expected: all PASS

- [ ] **Step 2: Local manual checklist** (against running MP if available): enable plugin → form loads as QuarkPanSearch → search returns mixed sources → paste transfer on data page → blacklist after fake expired (mock or known dead link)

- [ ] **Step 3: Commit**

```bash
git add plugins.v3/quarkpansearch package.v3.json
git commit -m "feat(quarkpansearch): 1.4.0 search platform release prep"
```

---

## Spec coverage checklist

| Spec item | Task |
| --- | --- |
| Layered refactor core/search/drive/handlers | 1–11 |
| PanSou harden + retries/dedupe | 4 |
| SeedHub + pluggable registry | 3, 5 |
| Circuit / concurrency / timeout | 1, 3 |
| Precheck classify + TTL blacklist + snapshot | 6–7 |
| Matching strategy B | 2, 8 |
| Command + MessageAction + data page paste | 9–10 |
| VForm search section (no Vue MF) | 10 |
| ID + 1.4.0 package/README | 11 |
| Keep site shell / QAS transfer | 8, 7, 11 |
| No independent DB / no chain monkey-patch | Global constraints |

## Self-review notes

- No TBD left for behavior; SeedHub HTML selectors may need live adjust — tests lock intended parse via fixtures.
- `TransferService` is the single write path for QAS transfers (download, message, page, API).
- `pansou.py` removal must update `test_helpers` imports in Task 4.
- Message command schema must be verified against host at Task 9 implement time (field names called out explicitly as “mirror existing V3 plugin”).
