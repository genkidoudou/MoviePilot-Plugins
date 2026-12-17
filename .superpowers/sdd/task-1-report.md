# Task 1 Report: SearchCandidate + circuit + storage (pure)

**Status:** DONE_WITH_CONCERNS  
**Branch:** `feat/quarkpansearch-1.4.0`  
**Commit:** `496aea3` feat(quarkpansearch): add SearchCandidate, circuit breaker, plugin store  
**Worktree:** `E:\workspace\luyanan\MoviePilot-Plugins\.worktrees\quarkpansearch-1.4.0`  
**Python:** `E:\workspace\luyanan\MoviePilot\.venv\Scripts\python.exe`

## What shipped

Host-free foundational modules only (no MoviePilot imports):

- `SearchCandidate` dataclass
- `CircuitBreaker` (per-`source_id` in-memory ledger)
- `PluginStore` (get_data/save_data façade for TTL blacklist + share snapshots)

Empty packages: `core/__init__.py`, `search/__init__.py`.

## Interfaces

| Symbol | Signature / shape |
|---|---|
| `SearchCandidate` | `title, link, password="", source="", datetime="", description=""` |
| `CircuitBreaker.__init__` | `threshold=3, cooldown_seconds=60, clock=None` |
| `allow / record_success / record_failure` | `(source_id: str)` |
| `snapshot` | `(source_id) -> {failures, open_until, open}` |
| `PluginStore` | `get_data, save_data` callables |
| blacklist | `is_blacklisted(url, now=None)`, `blacklist(url, reason, ttl_seconds=86400, now=None)`, `list_blacklist(limit=20)` |
| snapshot store | `get_share_snapshot(url, now=None)`, `put_share_snapshot(url, data, ttl_seconds=3600, now=None)` |
| storage keys | `"share_blacklist"`, `"share_snapshots"` keyed by `normalize_url_key` |

URL key: `scheme + lower(netloc) + rstrip('/') path`; query/fragment dropped (same idea as `normalize_quark_url` without `pwd=`).

Blacklist persist: `{url: {"reason", "until"}}`. Snapshot persist: `{url: {"data", "until"}}`.

## TDD evidence

### RED (tests first, no modules)

Command:

```
& "E:\workspace\luyanan\MoviePilot\.venv\Scripts\python.exe" -m unittest tests.v3.quarkpansearch.test_circuit_storage -v
```

Result:

```
ImportError: Failed to import test module: test_circuit_storage
ModuleNotFoundError: No module named 'core'
FAILED (errors=1)
```

Failure mode matches the brief (module not found). Test file is the verbatim brief listing.

### GREEN (after minimal implementation)

Same command, cwd = worktree:

```
test_blacklist_ttl ... ok
test_candidate_fields ... ok
test_circuit_opens_after_threshold ... ok
test_circuit_success_resets ... ok
test_snapshot_ttl ... ok

Ran 5 tests in 0.000s
OK
```

## Self-review

- Production files import only stdlib (`dataclasses`, `time`, `urllib.parse`, `typing`). No host, no `requests`.
- Circuit: `allow` is false while `now < open_until`; failure increments and opens at `failures >= threshold`; success zeros failures and `open_until`.
- After cooldown, `allow` becomes true without resetting `failures` (next failure immediately re-opens). Matches brief; no half-open probe test.
- `get_share_snapshot` accepts `now=` because the brief test calls it; the interface table omitted `now`.
- `list_blacklist` / `CircuitBreaker.snapshot` implemented per interface but not covered by the five tests.
- Commit includes only the six files from the brief `git add` list (not `.superpowers/sdd/*`).

## Concerns

1. **Untested API:** `list_blacklist`, `snapshot()`, URL normalization of query/`pwd`, empty URL.
2. **Half-open:** cooldown expiry does not reset failure count; one more failure re-opens immediately.
3. **`get_share_snapshot(now=)`** is extra vs the written interface list, required by tests.
4. **Expired entries** stay in persisted dicts until overwritten; `is_blacklisted` / `get_share_snapshot` treat them as inactive; `list_blacklist` skips expired via `time.time()`.

## Files committed

```
plugins.v3/quarkpansearch/core/__init__.py
plugins.v3/quarkpansearch/core/circuit.py
plugins.v3/quarkpansearch/core/storage.py
plugins.v3/quarkpansearch/search/__init__.py
plugins.v3/quarkpansearch/search/types.py
tests/v3/quarkpansearch/test_circuit_storage.py
```

## Follow-up fix (Important self-review)

**Status:** DONE  
**Fix:** `CircuitBreaker.allow()` now resets `failures` and `open_until` when cooldown expires (`open_until > 0` and `now >= open_until`), so a single post-cooldown failure does not immediately re-open.

**Tests added:**

- `test_list_blacklist_active_only` — expired entries omitted; only live rows returned
- `test_circuit_snapshot` — `{failures, open_until, open}` before/after open
- `test_circuit_half_open_resets_failures` — cooldown expiry zeros failures; next failure stays closed until threshold

Command:

```
& "E:\workspace\luyanan\MoviePilot\.venv\Scripts\python.exe" -m unittest tests.v3.quarkpansearch.test_circuit_storage -v
```

Result:

```
test_blacklist_ttl ... ok
test_candidate_fields ... ok
test_circuit_half_open_resets_failures ... ok
test_circuit_opens_after_threshold ... ok
test_circuit_snapshot ... ok
test_circuit_success_resets ... ok
test_list_blacklist_active_only ... ok
test_snapshot_ttl ... ok

Ran 8 tests in 0.000s
OK
```

Remaining unaddressed concerns: URL normalization of query/`pwd` / empty URL still untested; `get_share_snapshot(now=)` still extra vs interface table; expired persist until overwrite.
