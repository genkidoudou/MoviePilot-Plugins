# Task 6 Report: Quark precheck classify + blacklist helpers

**Status:** DONE  
**Branch:** `feat/quarkpansearch-1.4.0`  
**Commit:** `feat(quarkpansearch): add quark precheck classification and blacklist`

## What shipped

- `drive/quark/precheck.py` (host-free):
  - `classify_share_error(ok, msg)` → `ok|expired|forbidden|risk|other`
  - expired: `失效`/`过期`/`不存在`/`取消`/`deleted`/`expired` (casefold); then risk (`429`/`频繁`/`风控`); then forbidden (`禁止`/`无权`/`违规`)
  - `precheck_share(store, check_fn, url, *, blacklist_ttl=86400, snapshot_ttl=3600)`:
    1. blacklisted → `(False, "分享已拉黑: {reason}", {})`
    2. snapshot hit → `(True, "snapshot", snapshot)`
    3. `check_fn(url)`; expired → TTL blacklist + fail; ok → snapshot `{title, file_count}` (`count` mapped)
- `drive/quark/blacklist.py`: thin `is_share_blacklisted` / `blacklist_share` / `get_blacklist_reason` over `PluginStore`
- Package `__init__`s under `drive/` and `drive/quark/`
- Tests: `tests/v3/quarkpansearch/test_precheck.py` — 12 cases; QAS `check_fn` injected (no HTTP)

## Tests

Python: `E:\workspace\luyanan\MoviePilot\.venv\Scripts\python.exe`

1. RED: `ModuleNotFoundError: No module named 'drive'`
2. GREEN:
   - `python -m unittest tests.v3.quarkpansearch.test_precheck -v` → **12 OK**
   - `python -m unittest discover -s tests/v3/quarkpansearch -v` → **72 OK**

## Concerns

- `precheck_share` has no `now=` clock injection; blacklist/snapshot TTL uses `time.time()` (tests use live TTL).
- `get_blacklist_reason` scans `list_blacklist(limit=10000)` rather than a dedicated store getter.
- `forbidden`/`risk`/`other` do not blacklist (only `expired`).
- Not wired into plugin `__init__.py` / download handler (Task 7).
- QAS `check_share` detail uses `count`; helper also accepts `file_count`.
