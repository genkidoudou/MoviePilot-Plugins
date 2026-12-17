# -*- coding: utf-8 -*-
from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[3]
PLUGIN = ROOT / "plugins.v3" / "quarkpansearch"
sys.path.insert(0, str(PLUGIN))

from search.pansou.provider import PanSouSource  # noqa: E402
from search.types import SearchCandidate  # noqa: E402


class PanSouSourceTests(unittest.TestCase):
    def test_retries_then_dedupes_quark_links(self):
        payload = {
            "code": 0,
            "data": {
                "merged_by_type": {
                    "quark": [
                        {
                            "url": "https://pan.quark.cn/s/aaa111?x=1#frag",
                            "note": "测试影片",
                            "password": "",
                            "source": "tg:demo",
                            "datetime": "2026-01-01T00:00:00Z",
                            "content": "desc",
                        },
                        {
                            "url": "https://pan.quark.cn/s/aaa111",
                            "note": "重复链接",
                        },
                        {
                            "url": "https://pan.baidu.com/s/bbb",
                            "note": "应被过滤",
                        },
                    ]
                }
            },
        }
        ok_resp = MagicMock()
        ok_resp.status_code = 200
        ok_resp.json.return_value = payload

        source = PanSouSource("http://pansou.test", retries=1)
        self.assertEqual(source.id, "pansou")

        with patch("search.pansou.client.requests.request") as req:
            req.side_effect = [RuntimeError("boom"), ok_resp]
            results = source.search("斗破苍穹")

        self.assertEqual(req.call_count, 2)
        self.assertEqual(len(results), 1)
        cand = results[0]
        self.assertIsInstance(cand, SearchCandidate)
        self.assertEqual(cand.link, "https://pan.quark.cn/s/aaa111")
        self.assertEqual(cand.title, "测试影片")
        self.assertEqual(cand.source, "tg:demo")

    def test_default_source_is_lowercase_pansou(self):
        payload = {
            "code": 0,
            "data": {
                "merged_by_type": {
                    "quark": [
                        {
                            "url": "https://pan.quark.cn/s/nosource",
                            "note": "无来源",
                        }
                    ]
                }
            },
        }
        ok_resp = MagicMock()
        ok_resp.status_code = 200
        ok_resp.json.return_value = payload
        source = PanSouSource("http://pansou.test")
        with patch("search.pansou.client.requests.request") as req:
            req.return_value = ok_resp
            results = source.search("keyword")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].source, "pansou")


if __name__ == "__main__":
    unittest.main()
