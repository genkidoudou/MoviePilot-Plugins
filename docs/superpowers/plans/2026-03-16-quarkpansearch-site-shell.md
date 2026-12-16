# QuarkPanSearch Site Shell (A+B) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make「夸克盘搜」selectable in MoviePilot 搜索站点 / 订阅站点 while keeping PanSou search and QAS transfer in the plugin.

**Architecture:** Register a thin virtual site (`quarkpansearch.local`) via `SitesHelper.add_indexer` + `SiteOper` row; cache integer `site.id`; in `search_torrents(site={})` self-filter against `IndexerSites` (empty = all); stamp `TorrentInfo.site` with that id. Download interception unchanged.

**Tech Stack:** MoviePilot V3 plugin (`plugins.v3/quarkpansearch`), `SitesHelper`, `SiteOper`, `SystemConfigKey.IndexerSites` / `RssSites`, unittest (host-free helpers).

**Spec:** `docs/superpowers/specs/2026-03-16-quarkpansearch-site-shell-design.md`

## Global Constraints

- Domain key: `quarkpansearch.local`; URL: `http://quarkpansearch.local/`; display name: `夸克盘搜`; indexer config id: `quarkpansearch`
- No MoviePilot host core changes
- No `_site_id` ⇒ do not search (never “always on” without a cancellable site id)
- Empty `IndexerSites` ⇒ treat as all sites selected
- Do not auto-write this site into user’s IndexerSites/RssSites
- Bump plugin to **1.3.0**
- Prefer UTF-8 source; if `__init__.py` is locked/garbled, edit via copy/`__init__.py.fixed` then replace (known repo issue)

## File Structure

| File | Responsibility |
| --- | --- |
| `plugins.v3/quarkpansearch/site_shell.py` | Constants + pure helpers (`is_our_site`, `should_participate_search`, payloads) — no host imports |
| `plugins.v3/quarkpansearch/__init__.py` | Call register/unregister on init/stop; wire search filter + `TorrentInfo.site` |
| `tests/v3/quarkpansearch/test_site_shell.py` | Host-free unit tests for helpers |
| `plugins.v3/quarkpansearch/README.md` | User-facing site-shell notes |
| `package.v3.json` | Version 1.3.0 + history line |

---

### Task 1: Pure site-shell helpers + tests

**Files:**
- Create: `plugins.v3/quarkpansearch/site_shell.py`
- Create: `tests/v3/quarkpansearch/test_site_shell.py`

**Interfaces:**
- Produces:
  - `SITE_DOMAIN = "quarkpansearch.local"`
  - `SITE_URL = "http://quarkpansearch.local/"`
  - `INDEXER_ID = "quarkpansearch"`
  - `build_indexer_dict(site_name: str) -> dict`
  - `build_site_row(site_name: str) -> dict`
  - `normalize_domain(value: str) -> str`
  - `is_our_site(site: dict | None, *, site_id: int | None, site_name: str) -> bool`
  - `should_participate_search(*, enabled: bool, keyword: str, site: dict | None, site_id: int | None, selected_site_ids: list[int] | None, site_name: str) -> bool`

- [ ] **Step 1: Write the failing tests**

Create `tests/v3/quarkpansearch/test_site_shell.py`:

```python
# -*- coding: utf-8 -*-
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PLUGIN = ROOT / "plugins.v3" / "quarkpansearch"
sys.path.insert(0, str(PLUGIN))

from site_shell import (  # noqa: E402
    INDEXER_ID,
    SITE_DOMAIN,
    SITE_URL,
    build_indexer_dict,
    build_site_row,
    is_our_site,
    should_participate_search,
)


class SiteShellTests(unittest.TestCase):
    def test_payloads(self):
        idx = build_indexer_dict("夸克盘搜")
        self.assertEqual(idx["id"], INDEXER_ID)
        self.assertEqual(idx["domain"], SITE_DOMAIN)
        self.assertEqual(idx["name"], "夸克盘搜")
        self.assertTrue(idx["public"])
        row = build_site_row("夸克盘搜")
        self.assertEqual(row["domain"], SITE_DOMAIN)
        self.assertEqual(row["url"], SITE_URL)
        self.assertEqual(row["name"], "夸克盘搜")
        self.assertEqual(row["public"], 1)
        self.assertTrue(row["is_active"])

    def test_is_our_site_by_domain_name_id(self):
        self.assertTrue(
            is_our_site(
                {"domain": "http://quarkpansearch.local/", "name": "x"},
                site_id=9,
                site_name="夸克盘搜",
            )
        )
        self.assertTrue(
            is_our_site({"name": "夸克盘搜"}, site_id=9, site_name="夸克盘搜")
        )
        self.assertTrue(is_our_site({"id": 9}, site_id=9, site_name="夸克盘搜"))
        self.assertFalse(
            is_our_site({"domain": "other.local", "name": "PT"}, site_id=9, site_name="夸克盘搜")
        )

    def test_should_participate_global_empty_selected_means_all(self):
        self.assertTrue(
            should_participate_search(
                enabled=True,
                keyword="三体",
                site=None,
                site_id=12,
                selected_site_ids=[],
                site_name="夸克盘搜",
            )
        )

    def test_should_participate_global_requires_id_in_selected(self):
        self.assertTrue(
            should_participate_search(
                enabled=True,
                keyword="三体",
                site={},
                site_id=12,
                selected_site_ids=[3, 12],
                site_name="夸克盘搜",
            )
        )
        self.assertFalse(
            should_participate_search(
                enabled=True,
                keyword="三体",
                site={},
                site_id=12,
                selected_site_ids=[3, 5],
                site_name="夸克盘搜",
            )
        )

    def test_should_not_search_without_site_id(self):
        self.assertFalse(
            should_participate_search(
                enabled=True,
                keyword="三体",
                site=None,
                site_id=None,
                selected_site_ids=[],
                site_name="夸克盘搜",
            )
        )

    def test_should_not_search_when_disabled_or_empty_keyword(self):
        self.assertFalse(
            should_participate_search(
                enabled=False,
                keyword="三体",
                site=None,
                site_id=12,
                selected_site_ids=[],
                site_name="夸克盘搜",
            )
        )
        self.assertFalse(
            should_participate_search(
                enabled=True,
                keyword="",
                site=None,
                site_id=12,
                selected_site_ids=[],
                site_name="夸克盘搜",
            )
        )

    def test_nonempty_site_only_when_ours(self):
        self.assertTrue(
            should_participate_search(
                enabled=True,
                keyword="三体",
                site={"domain": SITE_DOMAIN, "name": "夸克盘搜"},
                site_id=12,
                selected_site_ids=[1],
                site_name="夸克盘搜",
            )
        )
        self.assertFalse(
            should_participate_search(
                enabled=True,
                keyword="三体",
                site={"domain": "pt.example", "name": "Other"},
                site_id=12,
                selected_site_ids=[],
                site_name="夸克盘搜",
            )
        )


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
python -m unittest tests.v3.quarkpansearch.test_site_shell -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'site_shell'` (or import error).

- [ ] **Step 3: Implement `site_shell.py`**

Create `plugins.v3/quarkpansearch/site_shell.py`:

```python
# -*- coding: utf-8 -*-
"""夸克盘搜站点壳：纯逻辑，无 MoviePilot 宿主依赖。"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

SITE_DOMAIN = "quarkpansearch.local"
SITE_URL = "http://quarkpansearch.local/"
INDEXER_ID = "quarkpansearch"


def normalize_domain(value: str) -> str:
    raw = (value or "").strip().lower()
    raw = raw.replace("https://", "").replace("http://", "").rstrip("/")
    return raw


def build_indexer_dict(site_name: str) -> Dict[str, Any]:
    """最小 indexer 配置：只为出现在站点目录，不依赖内建爬虫出结果。"""
    return {
        "id": INDEXER_ID,
        "name": site_name,
        "domain": SITE_DOMAIN,
        "encoding": "UTF-8",
        "public": True,
        "proxy": False,
        "result_num": 50,
        "timeout": 30,
        "search": {
            "paths": [{"path": "/", "method": "get"}],
        },
        "torrents": {
            "list": {"selector": "body"},
            "fields": {
                "title": {"selector": "title"},
                "downloadvolumefactor": {"case": {"*": 0}},
                "uploadvolumefactor": {"case": {"*": 1}},
            },
        },
    }


def build_site_row(site_name: str) -> Dict[str, Any]:
    """站点库落库字段。"""
    return {
        "name": site_name,
        "domain": SITE_DOMAIN,
        "url": SITE_URL,
        "public": 1,
        "is_active": True,
        "pri": 1,
        "timeout": 15,
    }


def is_our_site(
    site: Optional[Dict[str, Any]],
    *,
    site_id: Optional[int],
    site_name: str,
) -> bool:
    if not isinstance(site, dict) or not site:
        return False
    sid = site.get("id")
    if site_id is not None and sid is not None:
        try:
            if int(sid) == int(site_id):
                return True
        except (TypeError, ValueError):
            pass
    name = str(site.get("name") or "").strip()
    if name and name == site_name:
        return True
    domain = normalize_domain(str(site.get("domain") or ""))
    return domain == SITE_DOMAIN


def should_participate_search(
    *,
    enabled: bool,
    keyword: str,
    site: Optional[Dict[str, Any]],
    site_id: Optional[int],
    selected_site_ids: Optional[List[int]],
    site_name: str,
) -> bool:
    if not enabled or not (keyword or "").strip():
        return False
    if site_id is None:
        return False

    # 非空 site：仅本壳站点继续（兼容按站调用）
    if isinstance(site, dict) and site:
        return is_our_site(site, site_id=site_id, site_name=site_name)

    # 全局插件入口 site 为空 / {}
    selected = list(selected_site_ids or [])
    if not selected:
        return True
    try:
        return int(site_id) in {int(x) for x in selected}
    except (TypeError, ValueError):
        return False
```

- [ ] **Step 4: Run tests to verify they pass**

Run:

```bash
python -m unittest tests.v3.quarkpansearch.test_site_shell -v
```

Expected: all tests PASS.

- [ ] **Step 5: Commit**

```bash
git add plugins.v3/quarkpansearch/site_shell.py tests/v3/quarkpansearch/test_site_shell.py
git commit -m "feat(quarkpansearch): add host-free site-shell helpers"
```

---

### Task 2: Register / unregister site shell in plugin lifecycle

**Files:**
- Modify: `plugins.v3/quarkpansearch/__init__.py` (class fields, `init_plugin`, `stop_service`; add private methods `_ensure_site_shell`, `_teardown_site_shell`, `_read_indexer_site_ids`)
- Optionally extend: `tests/v3/quarkpansearch/test_site_shell.py` only if extracting more pure logic — host calls stay in plugin and are verified manually on NAS

**Interfaces:**
- Consumes: `site_shell.build_indexer_dict`, `build_site_row`, `SITE_DOMAIN`, `SITE_NAME` (existing)
- Produces: instance `_site_id: Optional[int]`; methods below

- [ ] **Step 1: Add instance field**

Near other class attributes (`_pansou_refresh = False` area), add:

```python
    _site_id = None  # Optional[int]: 站点库整型 id
```

- [ ] **Step 2: Implement host helpers on the plugin class**

Add methods (place above `search_torrents`):

```python
    def _read_indexer_site_ids(self) -> List[int]:
        """读取系统搜索站点勾选；失败视为全选（空列表）。"""
        try:
            from app.application.configuration import get_configured_system_config
            from app.schemas.types import SystemConfigKey

            raw = get_configured_system_config().get(SystemConfigKey.IndexerSites) or []
            out: List[int] = []
            for item in raw:
                try:
                    out.append(int(item))
                except (TypeError, ValueError):
                    continue
            return out
        except Exception as exc:
            logger.warning(f"【{self.plugin_name}】读取 IndexerSites 失败，按全选处理: {exc}")
            return []

    def _ensure_site_shell(self) -> None:
        """注册 indexer + 确保站点库有记录，缓存 _site_id。"""
        from .site_shell import SITE_DOMAIN, build_indexer_dict, build_site_row

        self._site_id = None
        try:
            from app.sdk.network import SitesHelper

            SitesHelper().add_indexer(SITE_DOMAIN, build_indexer_dict(SITE_NAME))
        except Exception as exc:
            logger.warning(f"【{self.plugin_name}】add_indexer 失败: {exc}")

        try:
            from app.sdk._legacy.site import SiteOper
        except ImportError:
            try:
                from app.db.oper.site import SiteOper  # type: ignore
            except ImportError:
                logger.warning(f"【{self.plugin_name}】无法导入 SiteOper，站点壳未落库")
                return

        try:
            oper = SiteOper()
            existing = oper.get_by_domain(SITE_DOMAIN)
            if existing is None:
                ok, msg = oper.add(**build_site_row(SITE_NAME))
                if not ok:
                    logger.warning(f"【{self.plugin_name}】新增站点失败: {msg}")
                existing = oper.get_by_domain(SITE_DOMAIN)
            else:
                # 复用已有记录，纠正展示名 / url
                try:
                    oper.update(
                        int(existing.id),
                        {"name": SITE_NAME, "url": build_site_row(SITE_NAME)["url"], "is_active": True},
                    )
                    existing = oper.get_by_domain(SITE_DOMAIN) or existing
                except Exception as exc:
                    logger.debug(f"【{self.plugin_name}】刷新站点行失败（可忽略）: {exc}")
            if existing is not None and getattr(existing, "id", None) is not None:
                self._site_id = int(existing.id)
                logger.info(
                    f"【{self.plugin_name}】站点壳就绪 id={self._site_id} domain={SITE_DOMAIN}"
                )
            else:
                logger.warning(f"【{self.plugin_name}】站点壳无 id，搜索将不参与")
        except Exception as exc:
            logger.warning(f"【{self.plugin_name}】站点库操作失败: {exc}")

    def _remove_site_id_from_configs(self, site_id: int) -> None:
        try:
            from app.application.configuration import get_configured_system_config
            from app.schemas.types import SystemConfigKey

            config = get_configured_system_config()
            for key in (
                SystemConfigKey.IndexerSites,
                SystemConfigKey.MusicIndexerSites,
                SystemConfigKey.RssSites,
                SystemConfigKey.MusicRssSites,
            ):
                selected = list(config.get(key) or [])
                if site_id in selected:
                    config.set(key, [x for x in selected if x != site_id])
        except Exception as exc:
            logger.warning(f"【{self.plugin_name}】清理站点勾选配置失败: {exc}")

    def _teardown_site_shell(self) -> None:
        """停用时删除站点库记录并清理勾选；indexer 无删除 API 则仅不再注册。"""
        from .site_shell import SITE_DOMAIN

        site_id = self._site_id
        self._site_id = None
        try:
            from app.sdk.network import SitesHelper

            helper = SitesHelper()
            remover = getattr(helper, "remove_indexer", None) or getattr(
                helper, "delete_indexer", None
            )
            if callable(remover):
                remover(SITE_DOMAIN)
        except Exception as exc:
            logger.debug(f"【{self.plugin_name}】移除 indexer 配置失败（可忽略）: {exc}")

        try:
            from app.sdk._legacy.site import SiteOper
        except ImportError:
            try:
                from app.db.oper.site import SiteOper  # type: ignore
            except ImportError:
                return
        try:
            oper = SiteOper()
            row = oper.get_by_domain(SITE_DOMAIN)
            if row is not None and getattr(row, "id", None) is not None:
                sid = int(row.id)
                oper.delete(sid)
                self._remove_site_id_from_configs(sid)
                logger.info(f"【{self.plugin_name}】已删除站点壳 id={sid}")
            elif site_id is not None:
                self._remove_site_id_from_configs(int(site_id))
        except Exception as exc:
            logger.warning(f"【{self.plugin_name}】删除站点壳失败: {exc}")
```

If the working tree’s `__init__.py` is mojibake/locked: copy to a temp file, apply patches, then replace the locked file (same approach used previously with `__init__.py.fixed`).

- [ ] **Step 3: Call ensure/teardown from lifecycle**

At end of `init_plugin`, after other sync work when enabled — and always clear when disabled:

```python
        if self._enabled:
            self._ensure_site_shell()
        else:
            self._teardown_site_shell()
```

Replace `stop_service`:

```python
    def stop_service(self) -> None:
        """停用时拆除站点壳。"""
        self._teardown_site_shell()
```

- [ ] **Step 4: Smoke-check imports (syntax)**

Run:

```bash
python -c "import ast; ast.parse(open('plugins.v3/quarkpansearch/__init__.py', encoding='utf-8').read()); print('ok')"
python -m unittest tests.v3.quarkpansearch.test_site_shell -v
```

Expected: `ok` and tests PASS.

- [ ] **Step 5: Commit**

```bash
git add plugins.v3/quarkpansearch/__init__.py
git commit -m "feat(quarkpansearch): register virtual site shell on enable"
```

---

### Task 3: Wire search filter + `TorrentInfo.site`

**Files:**
- Modify: `plugins.v3/quarkpansearch/__init__.py` (`search_torrents`, `_build_torrent_info`)

**Interfaces:**
- Consumes: `should_participate_search`, `_read_indexer_site_ids`, `_site_id`, `SITE_NAME`
- Produces: search respects site selection; torrents carry integer `site`

- [ ] **Step 1: Update `search_torrents` gate**

Replace the early return:

```python
        if site or not keyword or not self.get_state():
            return []
```

with:

```python
        from .site_shell import should_participate_search

        selected_ids = self._read_indexer_site_ids()
        if not should_participate_search(
            enabled=self.get_state(),
            keyword=keyword or "",
            site=site if isinstance(site, dict) else None,
            site_id=self._site_id,
            selected_site_ids=selected_ids,
            site_name=SITE_NAME,
        ):
            return []
```

Keep page>0 early return and PanSou body unchanged.

- [ ] **Step 2: Stamp `site` on `TorrentInfo`**

In `_build_torrent_info`, add `site=self._site_id` to the `TorrentInfo(...)` constructor (alongside existing `site_name=SITE_NAME`).

Example fragment:

```python
            return TorrentInfo(
                site=self._site_id,
                site_name=SITE_NAME,
                site_cookie=None,
                # ... remainder unchanged ...
            )
```

- [ ] **Step 3: Re-run unit tests + parse check**

```bash
python -m unittest tests.v3.quarkpansearch.test_helpers tests.v3.quarkpansearch.test_site_shell -v
python -c "import ast; ast.parse(open('plugins.v3/quarkpansearch/__init__.py', encoding='utf-8').read()); print('ok')"
```

Expected: PASS / `ok`.

- [ ] **Step 4: Commit**

```bash
git add plugins.v3/quarkpansearch/__init__.py
git commit -m "feat(quarkpansearch): filter search by site shell and set TorrentInfo.site"
```

---

### Task 4: Docs + version bump 1.3.0

**Files:**
- Modify: `plugins.v3/quarkpansearch/__init__.py` (`plugin_version = "1.3.0"`)
- Modify: `plugins.v3/quarkpansearch/README.md`
- Modify: `package.v3.json`

**Interfaces:** none

- [ ] **Step 1: Bump `plugin_version`**

In `__init__.py`:

```python
    plugin_version = "1.3.0"
```

- [ ] **Step 2: Update README**

After「订阅怎么用」section (or under 注意), add:

```markdown
## 站点壳（搜索 / 订阅勾选）

启用插件后会注册虚拟站点 **夸克盘搜**（`quarkpansearch.local`）：

1. 打开 **设置 → 站点**，应能看到该站（连接测试失败可忽略）。
2. 在 **搜索站点** / **订阅站点** 中勾选「夸克盘搜」后才会参与对应搜索。
3. 未勾选且搜索站点列表非空时，本插件不返回结果；搜索站点为空表示全选，仍会参与。
4. 停用或卸载插件时会删除该虚拟站点记录。

真正检索仍走 PanSou；下载仍拦截为 QAS 转存。内建索引器对该虚拟站的爬取结果可忽略。
```

Also tweak the opening bullet if it still implies “always mixed in without site selection”.

- [ ] **Step 3: Update `package.v3.json`**

Set `"version": "1.3.0"` and add history:

```json
"v1.3.0": "注册夸克盘搜站点壳：可在搜索站点/订阅站点中勾选；结果带站点 ID。"
```

Keep existing history keys.

- [ ] **Step 4: Commit**

```bash
git add plugins.v3/quarkpansearch/__init__.py plugins.v3/quarkpansearch/README.md package.v3.json
git commit -m "chore(quarkpansearch): bump 1.3.0 for site-shell selectable indexer"
```

---

### Task 5: Manual verification on running MoviePilot (NAS)

**Files:** none (deploy + UI)

- [ ] **Step 1: Deploy**

Copy `plugins.v3/quarkpansearch/*` to host `app/plugins/quarkpansearch/` (real files, not junction). Restart MoviePilot or reload plugins. Confirm market/runtime version shows **1.3.0**.

- [ ] **Step 2: Enable + find site**

Enable QuarkPanSearch → 设置 → 站点 → 确认「夸克盘搜」存在。勾选进搜索站点与订阅站点。

- [ ] **Step 3: Search matrix**

| 操作 | 期望 |
| --- | --- |
| 仅勾选夸克盘搜后搜索 | 有夸克结果；结果站点名为夸克盘搜 |
| 取消勾选夸克且仍有其它站点 | 无夸克结果 |
| 搜索站点配置为空（全选） | 有夸克结果 |
| 下载一条夸克结果 | 走 QAS 转存，不进默认下载器 |
| 停用插件 | 站点列表中夸克壳消失（或已删除） |

- [ ] **Step 4: Commit any fixups** only if bugs found; otherwise done.

---

## Spec coverage (self-review)

| Spec requirement | Task |
| --- | --- |
| add_indexer + SiteOper row + cache id | Task 2 |
| Search self-filter / empty=all / no id ⇒ no search | Task 1 + 3 |
| `TorrentInfo.site` set | Task 3 |
| Teardown delete site + clean configs | Task 2 |
| Reuse existing domain conflict | Task 2 `_ensure_site_shell` |
| README + no auto IndexerSites write | Task 4 |
| QAS / download unchanged | (no task — leave code) |
| Manual selectable UI check | Task 5 |

No placeholders remaining. Types consistent: `_site_id: Optional[int]`, `selected_site_ids: List[int]`.
