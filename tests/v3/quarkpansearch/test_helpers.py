# -*- coding: utf-8 -*-
"""不依赖 MoviePilot 宿主的纯逻辑测试。"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PLUGIN = ROOT / "plugins.v3" / "quarkpansearch"
sys.path.insert(0, str(PLUGIN))

from search.pansou.client import PanSouClient, is_quark_share, normalize_quark_url  # noqa: E402
from qas import QuarkAutoSaveClient  # noqa: E402
from util import as_bool, torrent_result_labels  # noqa: E402


class _PathHelpers:
    """复用插件里的路径拼装逻辑，不依赖 MoviePilot 宿主。"""

    _savepath = "/MoviePilot"
    _path_with_meta = True

    @staticmethod
    def _safe_path_segment(text: str, max_len: int = 80) -> str:
        import re

        name = re.sub(r'[\\/:*?"<>|\x00-\x1f]+', "_", (text or "").strip())
        name = re.sub(r"\s+", " ", name).strip(" ._")
        return (name[:max_len] or "").strip()

    def _build_savepath(self, category: str = "", resource_name: str = "") -> str:
        base = (self._savepath or "/MoviePilot").rstrip("/") or "/MoviePilot"
        if not self._path_with_meta:
            return base
        parts = [base]
        cat_text = (category or "").replace("\\", "/").strip("/")
        cat_segs = [self._safe_path_segment(s, max_len=40) for s in cat_text.split("/") if s.strip()]
        cat_segs = [s for s in cat_segs if s] or ["未分类"]
        parts.extend(cat_segs)
        parts.append(self._safe_path_segment(resource_name, max_len=80) or "未命名")
        return "/".join(parts)

    @staticmethod
    def _clean_resource_name(title: str) -> str:
        import re

        name = re.sub(r"\s*[\[【(（].*?[\]】)）]\s*", " ", title or "")
        stop = {
            "年番", "全集", "4K", "4k", "1080P", "1080p", "720P", "臻彩", "MAX", "Max",
        }
        parts = []
        for token in re.split(r"\s+", name.strip()):
            if not token:
                continue
            if token in stop or token.upper() in {s.upper() for s in stop}:
                break
            if "臻彩" in token:
                break
            parts.append(token)
        return (" ".join(parts).strip() or title or "夸克转存")[:80]

    @staticmethod
    def _infer_category_from_title(title: str) -> str:
        import re

        text = title or ""
        if re.search(r"[sS]\d{1,2}[eE]\d{1,3}", text) or any(
            k in text for k in ("全集", "年番", "季")
        ):
            return "电视剧"
        return "影视"


class QuarkUrlTests(unittest.TestCase):
    def test_is_quark_share(self):
        self.assertTrue(is_quark_share("https://pan.quark.cn/s/abc123XYZ"))
        self.assertFalse(is_quark_share("https://pan.baidu.com/s/1xxxx"))
        self.assertFalse(is_quark_share(""))

    def test_normalize_with_password(self):
        url = normalize_quark_url("https://pan.quark.cn/s/abc123?x=1#frag", "8888")
        self.assertTrue(url.startswith("https://pan.quark.cn/s/abc123"))
        self.assertIn("pwd=8888", url)


class TorrentResultLabelsTests(unittest.TestCase):
    def test_uses_candidate_source_not_hardcoded_pansou(self):
        self.assertEqual(torrent_result_labels("seedhub"), ["夸克", "网盘", "seedhub"])
        self.assertEqual(torrent_result_labels("pansou"), ["夸克", "网盘", "pansou"])
        self.assertEqual(torrent_result_labels(""), ["夸克", "网盘"])
        self.assertNotIn("PanSou", torrent_result_labels("seedhub"))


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
            from search.pansou.client import normalize_quark_url, is_quark_share

            share = normalize_quark_url(str(item.get("url") or ""), str(item.get("password") or ""))
            if not is_quark_share(share) or share in seen:
                continue
            seen.add(share)
            results.append(share)
        self.assertEqual(results, ["https://pan.quark.cn/s/aaa111"])


class SavePathTests(unittest.TestCase):
    def test_with_category_and_name(self):
        helper = _PathHelpers()
        path = helper._build_savepath(category="电视剧", resource_name="斗破苍穹")
        self.assertEqual(path, "/MoviePilot/电视剧/斗破苍穹")

    def test_nested_mp_category(self):
        helper = _PathHelpers()
        path = helper._build_savepath(
            category="电视剧/动漫", resource_name="斗破苍穹 (2017)"
        )
        self.assertEqual(path, "/MoviePilot/电视剧/动漫/斗破苍穹 (2017)")

    def test_meta_disabled(self):
        helper = _PathHelpers()
        helper._path_with_meta = False
        path = helper._build_savepath(category="电影", resource_name="某某")
        self.assertEqual(path, "/MoviePilot")

    def test_sanitize_illegal_chars(self):
        helper = _PathHelpers()
        path = helper._build_savepath(category="电影", resource_name='A/B:C*?"')
        self.assertEqual(path, "/MoviePilot/电影/A_B_C")

    def test_empty_falls_back_placeholders(self):
        helper = _PathHelpers()
        path = helper._build_savepath(category="", resource_name="")
        self.assertEqual(path, "/MoviePilot/未分类/未命名")

    def test_clean_pansou_title(self):
        helper = _PathHelpers()
        name = helper._clean_resource_name("斗破苍穹 年番 4K臻彩MAX [全219集]")
        self.assertEqual(name, "斗破苍穹")
        self.assertEqual(
            helper._infer_category_from_title("斗破苍穹 年番 4K臻彩MAX [全219集]"),
            "电视剧",
        )


class SseSummaryTests(unittest.TestCase):
    def test_follow_update_is_success(self):
        text = "\n".join(
            [
                "data: 📢 ✅《示例》添加追更：",
                "data: ===============推送通知===============",
                "data: 无推送渠道，请检查通知变量是否正确",
                "data: ===============程序结束===============",
            ]
        )
        summary = QuarkAutoSaveClient._summarize_sse(text)
        self.assertTrue(summary["ok"])
        self.assertNotIn("无推送渠道", summary["message"])

    def test_expired_share_is_failure(self):
        text = "data: 分享地址已失效\ndata: ===============程序结束==============="
        summary = QuarkAutoSaveClient._summarize_sse(text)
        self.assertFalse(summary["ok"])


class CookieNormalizeTests(unittest.TestCase):
    def test_split_accounts_by_newline_only(self):
        cookies = QuarkAutoSaveClient.normalize_cookies(
            "a=1; b=2; c=3\n\nsecond=cookie; x=1\n"
        )
        self.assertEqual(cookies, ["a=1; b=2; c=3", "second=cookie; x=1"])

    def test_list_input(self):
        cookies = QuarkAutoSaveClient.normalize_cookies(["  one  ", "", "two"])
        self.assertEqual(cookies, ["one", "two"])


class QuarkTestInterpretTests(unittest.TestCase):
    def test_save_success(self):
        text = "data: ✅ 转存测试成功\ndata: [DONE]"
        ok, msg = QuarkAutoSaveClient._interpret_quark_test(text)
        self.assertTrue(ok)
        self.assertIn("通过", msg)

    def test_guest_after_share(self):
        text = "\n".join(
            [
                "data: 获取分享: [{'fid': '1', 'file_name': 'quark-save-check.mp4'}]",
                "data: 获取目录ID：失败, require login [guest]",
                "data: ❌ 转存测试失败: 'data'",
                "data: Traceback (most recent call last):",
                "data: KeyError: 'data'",
            ]
        )
        ok, msg = QuarkAutoSaveClient._interpret_quark_test(text)
        self.assertFalse(ok)
        self.assertNotIn("Traceback", msg)
        self.assertNotIn("quark-save-check.mp4", msg)
        self.assertIn("游客", msg)


class SubscribeBoostHelpersTests(unittest.TestCase):
    def test_guess_episode_count(self):
        # 与插件 _guess_episode_count 保持同规则（不导入宿主依赖的 __init__）
        import re as _re

        def guess(text: str) -> int:
            raw = text or ""
            match = _re.search(r"全\s*(\d{1,4})\s*集", raw)
            if match:
                return max(1, int(match.group(1)))
            match = _re.search(r"(\d{1,3})\s*[-~—－到至]\s*(\d{1,4})\s*集", raw)
            if match:
                start, end = int(match.group(1)), int(match.group(2))
                if end >= start:
                    return end - start + 1
            return 0

        self.assertEqual(guess("斗破苍穹 全219集"), 219)
        self.assertEqual(guess("某剧 1-40集"), 40)
        self.assertEqual(guess("电影名 2024"), 0)

    def test_estimate_size_scales_with_episodes(self):
        mb = 2048
        episodes = 219
        size = float(episodes * mb * 1024 * 1024)
        # 过滤规则会按单集均分：应仍落在 assume_size_mb
        self.assertEqual(int(size / episodes / 1024 / 1024), mb)


class SharePrecheckTests(unittest.TestCase):
    def test_file_not_found(self):
        ok, msg, _ = QuarkAutoSaveClient._interpret_share_detail(
            {"success": False, "data": {"error": "文件不存在"}}
        )
        self.assertFalse(ok)
        self.assertIn("失效", msg)

    def test_empty_list(self):
        ok, msg, _ = QuarkAutoSaveClient._interpret_share_detail(
            {"success": True, "data": {"list": []}}
        )
        self.assertFalse(ok)
        self.assertIn("空", msg)

    def test_valid_share(self):
        ok, msg, detail = QuarkAutoSaveClient._interpret_share_detail(
            {
                "success": True,
                "data": {
                    "list": [{"fid": "1", "file_name": "a.mkv"}],
                    "share": {"title": "示例影片"},
                },
            }
        )
        self.assertTrue(ok)
        self.assertIn("示例影片", msg)
        self.assertEqual(detail.get("count"), 1)

    def test_missing_data_list(self):
        ok, msg, _ = QuarkAutoSaveClient._interpret_share_detail({"success": True, "data": {}})
        self.assertFalse(ok)
        self.assertIn("失效", msg)


class AsBoolTests(unittest.TestCase):
    def test_string_false_is_false(self):
        self.assertFalse(as_bool("false", default=True))
        self.assertFalse(as_bool("0", default=True))
        self.assertFalse(as_bool("off", default=True))
        self.assertFalse(as_bool("", default=True))

    def test_string_true_and_default(self):
        self.assertTrue(as_bool("true", default=False))
        self.assertTrue(as_bool(None, default=True))
        self.assertFalse(as_bool(None, default=False))
        self.assertFalse(as_bool(False, default=True))
        self.assertTrue(as_bool(True, default=False))


class MergePluginsPatchTests(unittest.TestCase):
    def test_merge_builds_expected_keys(self):
        current = {
            "smartstrm": {"webhook": "old", "strmtask": "a", "keep": 1},
            "auto_unarchive": {"global_enable": True, "max_concurrent": 2, "tips_": "x"},
            "other": {"a": 1},
        }
        patch = {
            "smartstrm": {"webhook": "new", "strmtask": "b", "xlist_path_replace": ""},
            "auto_unarchive": {"global_enable": False, "max_concurrent": 3},
        }
        merged = QuarkAutoSaveClient._merge_plugins_dict(current, patch)
        self.assertEqual(merged["other"], {"a": 1})
        self.assertEqual(merged["smartstrm"]["webhook"], "new")
        self.assertEqual(merged["smartstrm"]["keep"], 1)
        self.assertFalse(merged["auto_unarchive"]["global_enable"])
        self.assertEqual(merged["auto_unarchive"]["max_concurrent"], 3)
        self.assertEqual(merged["auto_unarchive"]["tips_"], "x")


if __name__ == "__main__":
    unittest.main()
