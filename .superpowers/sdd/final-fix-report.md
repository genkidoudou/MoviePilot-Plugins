# Whole-branch review fix report

Worktree: `E:\workspace\luyanan\MoviePilot-Plugins\.worktrees\quarkpansearch-1.4.0`  
Branch: `feat/quarkpansearch-1.4.0`  
Python: `E:\workspace\luyanan\MoviePilot\.venv\Scripts\python.exe`

## Status

All Critical and Important findings addressed. Discover tests **109 OK**.

## Verification

```
python -m unittest discover -s tests/v3/quarkpansearch -v
Ran 109 tests in 0.813s
OK
```

Explicit host-style load (plugins.v3 on `sys.path`, plugin dir **not** inserted):

```
importlib.import_module("quarkpansearch.handlers.search")
# -> quarkpansearch.handlers.search SearchHandler=True
importlib.import_module("quarkpansearch.search.pansou")
# -> quarkpansearch.search.pansou PanSouSource=True
```

(Plugin root `__init__.py` still needs MoviePilot `app.sdk`; tests register a namespace-like parent package so submodules load without executing the host plugin class.)

## Critical

1. **Relative imports** — All `from search/core/handlers/util/drive...` under `plugins.v3/quarkpansearch` subpackages now use package-relative imports (`from ..core...`, `from .client import ...`). Plugin root `__init__.py` was already relative.

2. **MediaType matching** — Host `search_torrents(..., mtype: MediaType)` no longer treats `MediaType.name` (`TV`/`MOVIE`) as `media_title`. `resolve_media_hint` uses the keyword as title, maps the enum to `movie`/`tv`, and skips the strategy B title filter when there is no real title. Regression tests simulate a `MediaType`-like enum.

3. **Host-style import test** — `test_host_import.py` adds `plugins.v3` only (not the plugin directory) and imports `quarkpansearch.search.pansou` / `quarkpansearch.handlers.search`. Existing tests migrated off `sys.path.insert(PLUGIN)`.

## Important

4. **Circuit failures** — PanSou/SeedHub network, HTTP ≥400, and timeout raise `SearchSourceError`. Empty successful results still count as success.

5. **SeedHub budget** — `SearchRegistry` uses `fut.result(timeout=...)`; SeedHub client has a wall-clock `deadline` so remaining HTTP time shrinks instead of hanging forever.

6. **UserMessage auto-transfer** — Gated by `auto_transfer_user_message` default **False**. Command `/quarktransfer` and directed `MessageAction` still run.

7. **README** — Market key documented as `QuarkPanSearch` (not lowercase `quarkpansearch`).

## Minor

- `get_blacklist_reason` does direct key lookup via `PluginStore.get_blacklist_reason` instead of scanning `list_blacklist(limit=10_000)`.

## Remaining concerns

- Plugin root `__init__.py` still cannot be imported without MoviePilot (`app.sdk`). Host loads the package normally; tests stub the parent package only.
- `fut.result(timeout=)` cancels waiting, not the worker thread; a stuck HTTP call may occupy a pool thread until the process HTTP timeout fires.
- SeedHub `link_start` GET failure still tries `redirect_to=` fallback before raising; that is intentional so encoded quark URLs still work when the hop errors.
- UserMessage flag is plugin config, not `SearchSourceConfig`; existing installs stay off unless the user enables the switch.
