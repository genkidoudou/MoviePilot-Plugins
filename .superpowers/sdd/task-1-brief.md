# Task 1 Brief

**Repo:** E:/workspace/luyanan/MoviePilot-Plugins
**Branch:** feat/quarkpansearch-site-shell
**Work dir:** E:/workspace/luyanan/MoviePilot-Plugins

## Global Constraints
- Domain key: `quarkpansearch.local`; URL: `http://quarkpansearch.local/`; display name: `夸克盘搜`; indexer config id: `quarkpansearch`
- No MoviePilot host core changes
- No `_site_id` ⇒ do not search
- Empty `IndexerSites` ⇒ treat as all sites selected
- Do not auto-write this site into user's IndexerSites/RssSites
- Bump plugin to **1.3.0** (not this task)
- Prefer UTF-8 source

## Task text from plan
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
        idx = build_indexer_dict("澶稿厠鐩樻悳")
        self.assertEqual(idx["id"], INDEXER_ID)
        self.assertEqual(idx["domain"], SITE_DOMAIN)
        self.assertEqual(idx["name"], "澶稿厠鐩樻悳")
        self.assertTrue(idx["public"])
        row = build_site_row("澶稿厠鐩樻悳")
        self.assertEqual(row["domain"], SITE_DOMAIN)
        self.assertEqual(row["url"], SITE_URL)
        self.assertEqual(row["name"], "澶稿厠鐩樻悳")
        self.assertEqual(row["public"], 1)
        self.assertTrue(row["is_active"])

    def test_is_our_site_by_domain_name_id(self):
        self.assertTrue(
            is_our_site(
                {"domain": "http://quarkpansearch.local/", "name": "x"},
                site_id=9,
                site_name="澶稿厠鐩樻悳",
            )
        )
        self.assertTrue(
            is_our_site({"name": "澶稿厠鐩樻悳"}, site_id=9, site_name="澶稿厠鐩樻悳")
        )
        self.assertTrue(is_our_site({"id": 9}, site_id=9, site_name="澶稿厠鐩樻悳"))
        self.assertFalse(
            is_our_site({"domain": "other.local", "name": "PT"}, site_id=9, site_name="澶稿厠鐩樻悳")
        )

    def test_should_participate_global_empty_selected_means_all(self):
        self.assertTrue(
            should_participate_search(
                enabled=True,
                keyword="涓変綋",
                site=None,
                site_id=12,
                selected_site_ids=[],
                site_name="澶稿厠鐩樻悳",
            )
        )

    def test_should_participate_global_requires_id_in_selected(self):
        self.assertTrue(
            should_participate_search(
                enabled=True,
                keyword="涓変綋",
                site={},
                site_id=12,
                selected_site_ids=[3, 12],
                site_name="澶稿厠鐩樻悳",
            )
        )
        self.assertFalse(
            should_participate_search(
                enabled=True,
                keyword="涓変綋",
                site={},
                site_id=12,
                selected_site_ids=[3, 5],
                site_name="澶稿厠鐩樻悳",
            )
        )

    def test_should_not_search_without_site_id(self):
        self.assertFalse(
            should_participate_search(
                enabled=True,
                keyword="涓変綋",
                site=None,
                site_id=None,
                selected_site_ids=[],
                site_name="澶稿厠鐩樻悳",
            )
        )

    def test_should_not_search_when_disabled_or_empty_keyword(self):
        self.assertFalse(
            should_participate_search(
                enabled=False,
                keyword="涓変綋",
                site=None,
                site_id=12,
                selected_site_ids=[],
                site_name="澶稿厠鐩樻悳",
            )
        )
        self.assertFalse(
            should_participate_search(
                enabled=True,
                keyword="",
                site=None,
                site_id=12,
                selected_site_ids=[],
                site_name="澶稿厠鐩樻悳",
            )
        )

    def test_nonempty_site_only_when_ours(self):
        self.assertTrue(
            should_participate_search(
                enabled=True,
                keyword="涓変綋",
                site={"domain": SITE_DOMAIN, "name": "澶稿厠鐩樻悳"},
                site_id=12,
                selected_site_ids=[1],
                site_name="澶稿厠鐩樻悳",
            )
        )
        self.assertFalse(
            should_participate_search(
                enabled=True,
                keyword="涓変綋",
                site={"domain": "pt.example", "name": "Other"},
                site_id=12,
                selected_site_ids=[],
                site_name="澶稿厠鐩樻悳",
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
"""澶稿厠鐩樻悳绔欑偣澹筹細绾€昏緫锛屾棤 MoviePilot 瀹夸富渚濊禆銆?""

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
    """鏈€灏?indexer 閰嶇疆锛氬彧涓哄嚭鐜板湪绔欑偣鐩綍锛屼笉渚濊禆鍐呭缓鐖櫕鍑虹粨鏋溿€?""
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
    """绔欑偣搴撹惤搴撳瓧娈点€?""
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

    # 闈炵┖ site锛氫粎鏈３绔欑偣缁х画锛堝吋瀹规寜绔欒皟鐢級
    if isinstance(site, dict) and site:
        return is_our_site(site, site_id=site_id, site_name=site_name)

    # 鍏ㄥ眬鎻掍欢鍏ュ彛 site 涓虹┖ / {}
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

