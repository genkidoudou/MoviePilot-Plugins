# Task 2 Report: Register / unregister site shell in plugin lifecycle

**Status:** DONE_WITH_CONCERNS  
**Branch:** `feat/quarkpansearch-site-shell`  
**Commit:** `c41654b` feat(quarkpansearch): register virtual site shell on enable

## What shipped

Wired virtual site-shell registration into `plugins.v3/quarkpansearch/__init__.py` only.

- Instance field `_site_id = None`
- `_read_indexer_site_ids`, `_ensure_site_shell`, `_remove_site_id_from_configs`, `_teardown_site_shell` (method bodies from the plan)
- `init_plugin`: `_ensure_site_shell()` when enabled, `_teardown_site_shell()` when disabled
- `stop_service`: `_teardown_site_shell()`
- `SITE_NAME` remains UTF-8 `夸克盘搜`
- **Not changed:** `search_torrents` / `TorrentInfo` (Task 3); plugin version not bumped to 1.3.0 (Task 4)

## Interfaces

| Symbol | Role |
|---|---|
| `_site_id` | cached site-db integer id, or `None` |
| `_ensure_site_shell()` | `SitesHelper.add_indexer` + `SiteOper` get/add/update; sets `_site_id` |
| `_teardown_site_shell()` | optional indexer remove/delete + `SiteOper.delete` + config uncheck |
| `_remove_site_id_from_configs(site_id)` | strip id from Indexer/Rss (+ music) system config lists |
| `_read_indexer_site_ids()` | read IndexerSites as ints; fail ⇒ `[]` (all selected). Not called yet (Task 3) |

No auto-write of this site into IndexerSites/RssSites on enable.

## Verification

Python used: `C:\Users\luyan\.local\share\TeleAgent\runtimes\python\python.exe`

```
ast.parse(...) → ok
python -m unittest tests.v3.quarkpansearch.test_site_shell -v
Ran 7 tests in 0.000s
OK
```

Host `SitesHelper` / `SiteOper` calls were not executed (no MoviePilot runtime here); NAS/host smoke is still needed.

## Self-review

- Enable path registers indexer then ensures a site-db row; reuse-by-domain updates name/url/`is_active`.
- Disable / `stop_service` deletes the row and removes the id from selection configs; does not auto-add on enable.
- `_read_indexer_site_ids` is present for Task 3; search participation still does not gate on `_site_id`.
- Commit is 1 file: `plugins.v3/quarkpansearch/__init__.py`.

## Concerns

1. **Pre-existing dirty `__init__.py` was included** (could not split cleanly): class renamed `QuarkPanSearch` → `quarkpansearch` with alias `QuarkPanSearch = quarkpansearch`; `plugin_version` `1.2.1` → `1.1.9`; `_normalize_pubdate` removed. These are unrelated to Task 2.
2. **File lock:** `__init__.py` was mmap-locked by a hung `fc.exe` comparing this repo copy to `MoviePilot\config\plugins\quarkpansearch\__init__.py`. Patch was applied via `__init__.py.fixed` then copy after killing `fc`. Trailing corrupt bytes (`\xb8\x80\xe8\x87\xb4`) after the class alias were removed so the file is valid UTF-8.
3. **Indexer teardown** is best-effort (`remove_indexer` / `delete_indexer` if present); otherwise the indexer stays until next enable.

## Files committed

```
plugins.v3/quarkpansearch/__init__.py
```

## Regression fix (post c41654b)

**Status:** FIXED  
**Commit:** `dd7d12b` (`dd7d12bef4debbba5f8a9f19d3e598e4445bf2e1`)  
**Commit message:** `fix(quarkpansearch): restore QuarkPanSearch id and pubdate normalize after site-shell wire`

Restored marketplace/runtime plugin id and pubdate handling without changing Task 2 site-shell wiring and without bumping version or wiring Task 3 search filter.

- Class name: `QuarkPanSearch` (removed `quarkpansearch` class + alias/`__name__` rewrite)
- Restored `@staticmethod _normalize_pubdate`; `_build_torrent_info` uses it for `pubdate` and description datetime
- API/UI paths and QR `postMessage` source restored to `QuarkPanSearch` / `plugin/QuarkPanSearch/...`
- Kept: `_site_id`, `_read_indexer_site_ids`, `_ensure_site_shell`, `_remove_site_id_from_configs`, `_teardown_site_shell`, enable/disable/stop_service lifecycle

### Verification

Python: `C:\Users\luyan\.local\share\TeleAgent\runtimes\python\python.exe`

```
ast.parse(...) → ok
python -m unittest tests.v3.quarkpansearch.test_site_shell -v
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

## Follow-up (QR / version, post dd7d12b)

**Status:** FIXED  
**Commit message:** `fix(quarkpansearch): restore QR without enable gate and version 1.2.1`

Restored prior product behavior so QR login works before the plugin is enabled. Did not change site-shell lifecycle or `search_torrents`. Did not bump to 1.3.0 (Task 4).

- `plugin_version` set to `"1.2.1"` (was `"1.1.9"`)
- `api_quark_qr_start` / `api_quark_qr_poll`: removed `if not self.get_state(): return 插件未启用` gates

### Verification

Python: `C:\Users\luyan\.local\share\TeleAgent\runtimes\python\python.exe`

```
python -m unittest tests.v3.quarkpansearch.test_site_shell -v
Ran 7 tests in 0.000s
OK
```

## Reload teardown fix (Important finding)

**Status:** FIXED  
**Commit message:** `fix(quarkpansearch): do not teardown site shell on stop_service reload`  
**plugin_version:** still `1.3.0` (not bumped)

V3 plugin reload is stop→start. `stop_service` previously called `_teardown_site_shell()`, which deleted the site row and stripped its id from IndexerSites/RssSites. After reload the shell got a new id, so quark search silently skipped when IndexerSites was non-empty.

### Changes

- `stop_service`: only `self._site_id = None` (+ debug log). Does **not** call `_teardown_site_shell`.
- Teardown remains only on `init_plugin` when `_enabled` is False (disable / uninstall path).
- `_remove_site_id_from_configs`: resolve and update each `SystemConfigKey` independently so a missing enum does not abort the rest.
- README: disable/uninstall still deletes the virtual site; reload/`stop_service` alone does not, checkmarks are kept.
- Test: `test_stop_service_does_not_teardown_site_shell` (source contract).

### Verification

Python: `C:\Users\luyan\.local\share\TeleAgent\runtimes\python\python.exe`

```
python -m unittest tests.v3.quarkpansearch.test_site_shell tests.v3.quarkpansearch.test_helpers -v
Ran 32 tests in 0.002s
OK
```

Confirm: `stop_service` body has `_site_id = None` and does not call `_teardown_site_shell`.

