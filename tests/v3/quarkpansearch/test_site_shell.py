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

    def test_stop_service_does_not_teardown_site_shell(self):
        text = (PLUGIN / "__init__.py").read_text(encoding="utf-8")
        start = text.find("def stop_service")
        end = text.find("def _read_indexer_site_ids")
        self.assertGreater(start, 0)
        self.assertGreater(end, start)
        body = text[start:end]
        self.assertNotIn("_teardown_site_shell", body)
        self.assertIn("_site_id = None", body)
        disable_block = text[text.find("if self._enabled") : text.find("def get_state")]
        self.assertIn("_teardown_site_shell()", disable_block)


if __name__ == "__main__":
    unittest.main()
