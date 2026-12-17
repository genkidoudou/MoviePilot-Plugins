BASE: 3333e7981cb0fa962a4d3019e26799fad47087cf
HEAD: 2a9ef6d7d23eb28133d6be0be5a9bd1ec190b65e

## Commits
2a9ef6d feat(quarkpansearch): add host-free site-shell helpers

## Diffstat
 plugins.v3/quarkpansearch/site_shell.py    | 104 +++++++++++++++++++++
 tests/v3/quarkpansearch/test_site_shell.py | 145 +++++++++++++++++++++++++++++
 2 files changed, 249 insertions(+)

## Diff
diff --git a/plugins.v3/quarkpansearch/site_shell.py b/plugins.v3/quarkpansearch/site_shell.py
new file mode 100644
index 0000000..4601381
--- /dev/null
+++ b/plugins.v3/quarkpansearch/site_shell.py
@@ -0,0 +1,104 @@
+# -*- coding: utf-8 -*-
+"""夸克盘搜站点壳：纯逻辑，无 MoviePilot 宿主依赖。"""
+
+from __future__ import annotations
+
+from typing import Any, Dict, List, Optional
+
+SITE_DOMAIN = "quarkpansearch.local"
+SITE_URL = "http://quarkpansearch.local/"
+INDEXER_ID = "quarkpansearch"
+
+
+def normalize_domain(value: str) -> str:
+    raw = (value or "").strip().lower()
+    raw = raw.replace("https://", "").replace("http://", "").rstrip("/")
+    return raw
+
+
+def build_indexer_dict(site_name: str) -> Dict[str, Any]:
+    """最小 indexer 配置：只为出现在站点目录，不依赖内建爬虫出结果。"""
+    return {
+        "id": INDEXER_ID,
+        "name": site_name,
+        "domain": SITE_DOMAIN,
+        "encoding": "UTF-8",
+        "public": True,
+        "proxy": False,
+        "result_num": 50,
+        "timeout": 30,
+        "search": {
+            "paths": [{"path": "/", "method": "get"}],
+        },
+        "torrents": {
+            "list": {"selector": "body"},
+            "fields": {
+                "title": {"selector": "title"},
+                "downloadvolumefactor": {"case": {"*": 0}},
+                "uploadvolumefactor": {"case": {"*": 1}},
+            },
+        },
+    }
+
+
+def build_site_row(site_name: str) -> Dict[str, Any]:
+    """站点库落库字段。"""
+    return {
+        "name": site_name,
+        "domain": SITE_DOMAIN,
+        "url": SITE_URL,
+        "public": 1,
+        "is_active": True,
+        "pri": 1,
+        "timeout": 15,
+    }
+
+
+def is_our_site(
+    site: Optional[Dict[str, Any]],
+    *,
+    site_id: Optional[int],
+    site_name: str,
+) -> bool:
+    if not isinstance(site, dict) or not site:
+        return False
+    sid = site.get("id")
+    if site_id is not None and sid is not None:
+        try:
+            if int(sid) == int(site_id):
+                return True
+        except (TypeError, ValueError):
+            pass
+    name = str(site.get("name") or "").strip()
+    if name and name == site_name:
+        return True
+    domain = normalize_domain(str(site.get("domain") or ""))
+    return domain == SITE_DOMAIN
+
+
+def should_participate_search(
+    *,
+    enabled: bool,
+    keyword: str,
+    site: Optional[Dict[str, Any]],
+    site_id: Optional[int],
+    selected_site_ids: Optional[List[int]],
+    site_name: str,
+) -> bool:
+    if not enabled or not (keyword or "").strip():
+        return False
+    if site_id is None:
+        return False
+
+    # 非空 site：仅本站站点继续（兼容按站调用）
+    if isinstance(site, dict) and site:
+        return is_our_site(site, site_id=site_id, site_name=site_name)
+
+    # 全局插件入口 site 为空 / {}
+    selected = list(selected_site_ids or [])
+    if not selected:
+        return True
+    try:
+        return int(site_id) in {int(x) for x in selected}
+    except (TypeError, ValueError):
+        return False
diff --git a/tests/v3/quarkpansearch/test_site_shell.py b/tests/v3/quarkpansearch/test_site_shell.py
new file mode 100644
index 0000000..a36903f
--- /dev/null
+++ b/tests/v3/quarkpansearch/test_site_shell.py
@@ -0,0 +1,145 @@
+# -*- coding: utf-8 -*-
+from __future__ import annotations
+
+import sys
+import unittest
+from pathlib import Path
+
+ROOT = Path(__file__).resolve().parents[3]
+PLUGIN = ROOT / "plugins.v3" / "quarkpansearch"
+sys.path.insert(0, str(PLUGIN))
+
+from site_shell import (  # noqa: E402
+    INDEXER_ID,
+    SITE_DOMAIN,
+    SITE_URL,
+    build_indexer_dict,
+    build_site_row,
+    is_our_site,
+    should_participate_search,
+)
+
+
+class SiteShellTests(unittest.TestCase):
+    def test_payloads(self):
+        idx = build_indexer_dict("夸克盘搜")
+        self.assertEqual(idx["id"], INDEXER_ID)
+        self.assertEqual(idx["domain"], SITE_DOMAIN)
+        self.assertEqual(idx["name"], "夸克盘搜")
+        self.assertTrue(idx["public"])
+        row = build_site_row("夸克盘搜")
+        self.assertEqual(row["domain"], SITE_DOMAIN)
+        self.assertEqual(row["url"], SITE_URL)
+        self.assertEqual(row["name"], "夸克盘搜")
+        self.assertEqual(row["public"], 1)
+        self.assertTrue(row["is_active"])
+
+    def test_is_our_site_by_domain_name_id(self):
+        self.assertTrue(
+            is_our_site(
+                {"domain": "http://quarkpansearch.local/", "name": "x"},
+                site_id=9,
+                site_name="夸克盘搜",
+            )
+        )
+        self.assertTrue(
+            is_our_site({"name": "夸克盘搜"}, site_id=9, site_name="夸克盘搜")
+        )
+        self.assertTrue(is_our_site({"id": 9}, site_id=9, site_name="夸克盘搜"))
+        self.assertFalse(
+            is_our_site({"domain": "other.local", "name": "PT"}, site_id=9, site_name="夸克盘搜")
+        )
+
+    def test_should_participate_global_empty_selected_means_all(self):
+        self.assertTrue(
+            should_participate_search(
+                enabled=True,
+                keyword="三体",
+                site=None,
+                site_id=12,
+                selected_site_ids=[],
+                site_name="夸克盘搜",
+            )
+        )
+
+    def test_should_participate_global_requires_id_in_selected(self):
+        self.assertTrue(
+            should_participate_search(
+                enabled=True,
+                keyword="三体",
+                site={},
+                site_id=12,
+                selected_site_ids=[3, 12],
+                site_name="夸克盘搜",
+            )
+        )
+        self.assertFalse(
+            should_participate_search(
+                enabled=True,
+                keyword="三体",
+                site={},
+                site_id=12,
+                selected_site_ids=[3, 5],
+                site_name="夸克盘搜",
+            )
+        )
+
+    def test_should_not_search_without_site_id(self):
+        self.assertFalse(
+            should_participate_search(
+                enabled=True,
+                keyword="三体",
+                site=None,
+                site_id=None,
+                selected_site_ids=[],
+                site_name="夸克盘搜",
+            )
+        )
+
+    def test_should_not_search_when_disabled_or_empty_keyword(self):
+        self.assertFalse(
+            should_participate_search(
+                enabled=False,
+                keyword="三体",
+                site=None,
+                site_id=12,
+                selected_site_ids=[],
+                site_name="夸克盘搜",
+            )
+        )
+        self.assertFalse(
+            should_participate_search(
+                enabled=True,
+                keyword="",
+                site=None,
+                site_id=12,
+                selected_site_ids=[],
+                site_name="夸克盘搜",
+            )
+        )
+
+    def test_nonempty_site_only_when_ours(self):
+        self.assertTrue(
+            should_participate_search(
+                enabled=True,
+                keyword="三体",
+                site={"domain": SITE_DOMAIN, "name": "夸克盘搜"},
+                site_id=12,
+                selected_site_ids=[1],
+                site_name="夸克盘搜",
+            )
+        )
+        self.assertFalse(
+            should_participate_search(
+                enabled=True,
+                keyword="三体",
+                site={"domain": "pt.example", "name": "Other"},
+                site_id=12,
+                selected_site_ids=[],
+                site_name="夸克盘搜",
+            )
+        )
+
+
+if __name__ == "__main__":
+    unittest.main()
