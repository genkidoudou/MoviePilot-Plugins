# -*- coding: utf-8 -*-
from __future__ import annotations

import unittest

import pluginpkg  # noqa: F401
from quarkpansearch.handlers.download import TransferRequest, TransferResult  # noqa: E402
from quarkpansearch.handlers.message import (  # noqa: E402
    QUARK_URL_RE,
    MessageTransferHandler,
    extract_quark_links,
    run_paste_transfer,
    should_auto_transfer_user_message,
    should_reply_qas_unconfigured,
)


class FakeTransfer:
    def __init__(self) -> None:
        self.calls: list[TransferRequest] = []

    def transfer(self, req: TransferRequest) -> TransferResult:
        self.calls.append(req)
        return TransferResult(ok=True, message=f"ok:{req.shareurl}", savepath="/p")


class ExtractQuarkLinksTests(unittest.TestCase):
    def test_extract_plain_url(self):
        text = "看这个 https://pan.quark.cn/s/abc123 谢谢"
        self.assertEqual(
            extract_quark_links(text),
            [("https://pan.quark.cn/s/abc123", "")],
        )

    def test_extract_url_with_pwd(self):
        text = "https://pan.quark.cn/s/AbC99?pwd=8888"
        links = extract_quark_links(text)
        self.assertEqual(len(links), 1)
        url, pwd = links[0]
        self.assertEqual(url, "https://pan.quark.cn/s/AbC99")
        self.assertEqual(pwd, "8888")
        self.assertTrue(QUARK_URL_RE.search(text))

    def test_extract_multiple_and_ignore_non_quark(self):
        text = (
            "http://pan.quark.cn/s/one\n"
            "https://www.aliyundrive.com/s/nope\n"
            "https://pan.quark.cn/s/two?pwd=pw\n"
        )
        self.assertEqual(
            extract_quark_links(text),
            [
                ("http://pan.quark.cn/s/one", ""),
                ("https://pan.quark.cn/s/two", "pw"),
            ],
        )

    def test_extract_empty(self):
        self.assertEqual(extract_quark_links(""), [])
        self.assertEqual(extract_quark_links("没有链接"), [])


class MessageTransferHandlerTests(unittest.TestCase):
    def test_handle_text_calls_transfer_n_times(self):
        fake = FakeTransfer()
        handler = MessageTransferHandler(fake)
        text = (
            "https://pan.quark.cn/s/aaa\n"
            "中间废话\n"
            "https://pan.quark.cn/s/bbb?pwd=zz"
        )
        results = handler.handle_text(text)
        self.assertEqual(len(results), 2)
        self.assertEqual(len(fake.calls), 2)
        self.assertEqual(fake.calls[0].shareurl, "https://pan.quark.cn/s/aaa")
        self.assertEqual(fake.calls[0].password, "")
        self.assertEqual(fake.calls[1].shareurl, "https://pan.quark.cn/s/bbb")
        self.assertEqual(fake.calls[1].password, "zz")
        self.assertTrue(all(r.ok for r in results))


class QasUnconfiguredReplyTests(unittest.TestCase):
    def test_command_always_replies(self):
        self.assertTrue(should_reply_qas_unconfigured(True, "no links"))
        self.assertTrue(
            should_reply_qas_unconfigured(True, "https://pan.quark.cn/s/abc123")
        )

    def test_message_paths_reply_only_when_quark_links_present(self):
        self.assertTrue(
            should_reply_qas_unconfigured(
                False, "转存这个 https://pan.quark.cn/s/abc123"
            )
        )
        self.assertFalse(should_reply_qas_unconfigured(False, "随便聊聊"))
        self.assertFalse(should_reply_qas_unconfigured(False, ""))


class UserMessageAutoTransferGateTests(unittest.TestCase):
    def test_command_and_directed_ignore_flag(self):
        self.assertTrue(
            should_auto_transfer_user_message(
                command=True, directed=False, enabled=False
            )
        )
        self.assertTrue(
            should_auto_transfer_user_message(
                command=False, directed=True, enabled=False
            )
        )

    def test_plain_user_message_defaults_off(self):
        self.assertFalse(
            should_auto_transfer_user_message(
                command=False, directed=False, enabled=False
            )
        )
        self.assertTrue(
            should_auto_transfer_user_message(
                command=False, directed=False, enabled=True
            )
        )


class PasteTransferTests(unittest.TestCase):
    def test_invalid_url_does_not_call_transfer(self):
        fake = FakeTransfer()
        result = run_paste_transfer(fake, "https://pan.baidu.com/s/nope")
        self.assertFalse(result.ok)
        self.assertIn("无效", result.message)
        self.assertEqual(fake.calls, [])

    def test_valid_url_passes_password_to_transfer(self):
        fake = FakeTransfer()
        result = run_paste_transfer(
            fake,
            "https://pan.quark.cn/s/abc123",
            password="8888",
            title="粘贴转存",
        )
        self.assertTrue(result.ok)
        self.assertEqual(len(fake.calls), 1)
        req = fake.calls[0]
        self.assertEqual(req.shareurl, "https://pan.quark.cn/s/abc123")
        self.assertEqual(req.password, "8888")
        self.assertEqual(req.title, "粘贴转存")


if __name__ == "__main__":
    unittest.main()
