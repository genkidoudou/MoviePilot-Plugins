# -*- coding: utf-8 -*-
from __future__ import annotations

import re
from typing import Any

from handlers.download import TransferRequest, TransferResult

QUARK_URL_RE = re.compile(
    r"(https?://pan\.quark\.cn/s/[0-9a-zA-Z]+)(?:\?pwd=([^\s&#]*))?",
    re.IGNORECASE,
)


def extract_quark_links(text: str) -> list[tuple[str, str]]:
    """从正文提取全部夸克分享链接，返回 (url, password)。"""
    found: list[tuple[str, str]] = []
    for match in QUARK_URL_RE.finditer(text or ""):
        found.append((match.group(1), match.group(2) or ""))
    return found


def should_reply_qas_unconfigured(command: bool, text: str) -> bool:
    """未配置 QAS 时是否回复：命令路径总是回复；消息路径仅在含夸克链接时回复。"""
    if command:
        return True
    return bool(extract_quark_links(text or ""))


class MessageTransferHandler:
    """串行转存消息/命令中的夸克链接；条目间隔由 TransferService.interval_guard 负责。"""

    def __init__(self, transfer: Any) -> None:
        self._transfer = transfer

    def handle_text(self, text: str) -> list[TransferResult]:
        results: list[TransferResult] = []
        for url, password in extract_quark_links(text):
            results.append(
                self._transfer.transfer(
                    TransferRequest(
                        shareurl=url,
                        password=password,
                        title="消息转存",
                    )
                )
            )
        return results
