# Final fix: do not teardown site shell on stop_service reload

**Status:** FIXED  
**Branch:** `feat/quarkpansearch-site-shell`  
**plugin_version:** `1.3.0` (not bumped)

## Problem

V3 reload is `stop_service` → `init_plugin`. `stop_service` called `_teardown_site_shell()`, which deleted the virtual site row and removed its id from IndexerSites/RssSites. After start the new row got a new id, so quark search silently stopped when IndexerSites was non-empty (user 勾选 lost).

## Fix

1. `stop_service` only clears in-memory `_site_id = None` (debug log). **No teardown.**
2. `_teardown_site_shell()` still runs only when `init_plugin` has `_enabled` False.
3. `_remove_site_id_from_configs` updates each SystemConfigKey independently.
4. README: disable/uninstall still deletes the site; reload/`stop_service` does not.

## Tests

Python: `C:\Users\luyan\.local\share\TeleAgent\runtimes\python\python.exe`

```
python -m unittest tests.v3.quarkpansearch.test_site_shell tests.v3.quarkpansearch.test_helpers -v
Ran 32 tests in 0.002s
OK
```

Includes `test_stop_service_does_not_teardown_site_shell`.

## Confirm

`stop_service` no longer teardowns the site shell.
