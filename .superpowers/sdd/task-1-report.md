# Task 1 Report: Pure site-shell helpers + tests

**Status:** DONE_WITH_CONCERNS  
**Branch:** `feat/quarkpansearch-site-shell`  
**Commit:** `2a9ef6d` feat(quarkpansearch): add host-free site-shell helpers

## What shipped

- `plugins.v3/quarkpansearch/site_shell.py` — host-free constants and helpers
- `tests/v3/quarkpansearch/test_site_shell.py` — unittest coverage of payloads and search participation

**Not touched:** `plugins.v3/quarkpansearch/__init__.py` (left dirty), plugin version (not bumped).

## Interfaces (as implemented)

| Symbol | Value / role |
|---|---|
| `SITE_DOMAIN` | `"quarkpansearch.local"` |
| `SITE_URL` | `"http://quarkpansearch.local/"` |
| `INDEXER_ID` | `"quarkpansearch"` |
| `build_indexer_dict(site_name)` | min indexer dict for site catalog |
| `build_site_row(site_name)` | DB row fields (`public=1`, `is_active=True`) |
| `normalize_domain(value)` | strip scheme/slash, lower-case |
| `is_our_site(...)` | match by site id, name, or domain |
| `should_participate_search(...)` | enabled + keyword + `_site_id`; empty selected ⇒ all; nonempty `site` ⇒ only our site |

## TDD evidence

Python used (system `python` is a Windows Store stub):

`C:\Users\luyan\.local\share\TeleAgent\runtimes\python\python.exe -m unittest tests.v3.quarkpansearch.test_site_shell -v`

### RED (tests first, no `site_shell.py`)

```
ImportError: Failed to import test module: test_site_shell
ModuleNotFoundError: No module named 'site_shell'
FAILED (errors=1)
```

### GREEN (after adding `site_shell.py`)

```
test_is_our_site_by_domain_name_id ... ok
test_nonempty_site_only_when_ours ... ok
test_payloads ... ok
test_should_not_search_when_disabled_or_empty_keyword ... ok
test_should_not_search_without_site_id ... ok
test_should_participate_global_empty_selected_means_all ... ok
test_should_participate_global_requires_id_in_selected ... ok
Ran 7 tests in 0.000s
OK
```

## Self-review

- Matches plan logic: no `site_id` ⇒ no search; empty `selected_site_ids` ⇒ participate; empty `{}` site uses global selected-id path; nonempty site uses `is_our_site`.
- Domain match via `normalize_domain` so `http://quarkpansearch.local/` equals `quarkpansearch.local`.
- `is_our_site` by numeric `id` can return True even if name/domain differ — intended by tests (`{"id": 9}`).
- Tests do not import `normalize_domain` (plan test file also omitted it); behavior is covered indirectly.
- Commit contains only the two Task 1 files (2 files, 249 insertions).

## Concerns

1. **Brief encoding:** `.superpowers/sdd/task-1-brief.md` shows mojibake (`澶稿厠鐩樻悳`, `涓変綋`). Restored UTF-8 **夸克盘搜** / **三体** per Global Constraints (`display name: 夸克盘搜`) and Prefer UTF-8 source. Behavior is independent of the display-name string as long as tests and helpers share the same `site_name`.
2. **Python on PATH:** `python` in this environment is not a real interpreter; tests were run with TeleAgent’s runtime Python.

## Files committed

```
plugins.v3/quarkpansearch/site_shell.py
tests/v3/quarkpansearch/test_site_shell.py
```
