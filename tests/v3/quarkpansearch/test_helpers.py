# -*- coding: utf-8 -*-
"""不依赖 MoviePilot 宿主的纯逻辑测试。"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PLUGIN = ROOT / "plugins.v3" / "quarkpansearch"
sys.path.insert(0, str(PLUGIN))

from pansou import PanSouClient, is_quark_share, normalize_quark_url  # noqa: E402


class QuarkUrlTests(unittest.TestCase):
    def test_is_quark_share(self):
        self.assertTrue(is_quark_share("https://pan.quark.cn/s/abc123XYZ"))
        self.assertFalse(is_quark_share("https://pan.baidu.com/s/1xxxx"))
        self.assertFalse(is_quark_share(""))

    def test_normalize_with_password(self):
        url = normalize_quark_url("https://pan.quark.cn/s/abc123?x=1#frag", "8888")
        self.assertTrue(url.startswith("https://pan.quark.cn/s/abc123"))
        self.assertIn("pwd=8888", url)


class PanSouParseTests(unittest.TestCase):
    def test_extract_merged_by_type(self):
        body = {
            "code": 0,
            "data": {
                "merged_by_type": {
                    "quark": [
                        {
                            "url": "https://pan.quark.cn/s/aaa111",
                            "note": "测试影片 1080P",
                            "password": "",
                            "source": "tg:demo",
                            "datetime": "2026-01-01T00:00:00Z",
                        },
                        {
                            "url": "https://pan.baidu.com/s/bbb",
                            "note": "应被过滤",
                        },
                    ]
                }
            },
        }
        items = PanSouClient._extract_quark_items(body)
        self.assertEqual(len(items), 2)
        client = PanSouClient("http://example.invalid")
        # 不发请求，直接测格式化链路：用 extract + normalize 手工走一遍
        results = []
        seen = set()
        for item in items:
            from pansou import normalize_quark_url, is_quark_share

            share = normalize_quark_url(str(item.get("url") or ""), str(item.get("password") or ""))
            if not is_quark_share(share) or share in seen:
                continue
            seen.add(share)
            results.append(share)
        self.assertEqual(results, ["https://pan.quark.cn/s/aaa111"])


if __name__ == "__main__":
    unittest.main()
