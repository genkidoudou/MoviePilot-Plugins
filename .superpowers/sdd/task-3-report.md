# Task 3 Report: Wire search filter + TorrentInfo.site

**Status:** DONE_WITH_CONCERNS  
**Branch:** `feat/quarkpansearch-site-shell`  
**Commit:** `c0b85f7d1cc95b11c50dda78d249a8a930f6f45d`  
**Message:** `feat(quarkpansearch): filter search by site shell and set TorrentInfo.site`

## What shipped

Changed only `plugins.v3/quarkpansearch/__init__.py` (`search_torrents`, `_build_torrent_info`).

- Replaced early `if site or not keyword or not self.get_state(): return []` with `should_participate_search(...)` using `_read_indexer_site_ids()`, `self._site_id`, and `SITE_NAME`.
- Non-dict `site` is passed as `None` (aggregate/global search path).
- `TorrentInfo(...)` now includes `site=self._site_id` beside `site_name=SITE_NAME`.
- Kept: page>0 early return, PanSou body, `_normalize_pubdate` in `_build_torrent_info`, class `QuarkPanSearch`, QR without enable gate.
- **Not changed:** `plugin_version` remains `"1.2.1"` (no bump to 1.3.0).

## Interfaces

| Symbol | Role |
|---|---|
| `should_participate_search` | imported from `.site_shell` inside `search_torrents` |
| `_read_indexer_site_ids()` | IndexerSites as ints; empty ⇒ treat as all |
| `_site_id` | gate + `TorrentInfo.site`; `None` ⇒ do not search |
| `SITE_NAME` | `"夸克盘搜"` passed into participation + `site_name` |

## Verification

Python: `C:\Users\luyan\.local\share\TeleAgent\runtimes\python\python.exe`

```
ast.parse(...) → ok
python -m unittest tests.v3.quarkpansearch.test_helpers tests.v3.quarkpansearch.test_site_shell -v
Ran 31 tests in 0.001s
OK
```

First `test_helpers` import failed with `ModuleNotFoundError: No module named 'requests'`. Installed `requests` into that TeleAgent runtime, then re-ran: 31 tests OK.

Host MoviePilot search path (real IndexerSites + SitesHelper) was not executed here.

## Self-review

- Empty IndexerSites ⇒ `selected_ids=[]` ⇒ helper treats as all (still requires `_site_id` and enabled + keyword).
- Non-empty `site` dict only participates when it is this virtual site (id/name/domain).
- `TorrentInfo.site` can still be `None` if `_build_torrent_info` is reached before ensure; search gate should prevent that on the search path.
- Commit is 1 file: `plugins.v3/quarkpansearch/__init__.py`.

## Concerns

1. **`test_helpers` needed a pip install of `requests`** on TeleAgent Python; not part of repo. Subsequent CI/NAS without that extra may fail the same import.
2. **No host integration test** that `search_torrents` actually calls the helper with live configs; unit tests cover helper rules only, not the plugin method.
3. **`site=self._site_id` may be `None`** if `_build_torrent_info` is used outside `search_torrents` after teardown; search gate does not protect other call sites.

## Files committed

```
plugins.v3/quarkpansearch/__init__.py
```
