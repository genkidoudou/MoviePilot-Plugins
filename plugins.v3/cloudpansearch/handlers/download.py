# -*- coding: utf-8 -*-
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Callable

from ..core.storage import PluginStore
from ..drive.quark.blacklist import get_blacklist_reason, is_share_blacklisted
from ..drive.quark.precheck import precheck_share
from ..search.pansou.client import normalize_quark_url
from ..util import as_bool

IntervalGuard = Callable[[], tuple[bool, str]]
SavepathBuilder = Callable[..., str]
AfterSuccess = Callable[["TransferResult", "TransferRequest"], None]


@dataclass
class TransferRequest:
    shareurl: str
    password: str = ""
    title: str = ""
    savepath: str = ""
    media: Any = None


@dataclass
class TransferResult:
    ok: bool
    message: str
    savepath: str = ""


def _safe_taskname(title: str) -> str:
    name = re.sub(r'[\\/:*?"<>|]+', "_", (title or "").strip())
    return (name[:80] or "夸克转存").strip()


def _auto_unarchive_addition(cfg: dict) -> dict | None:
    if not as_bool(cfg.get("auto_unarchive_enable"), default=False):
        return None
    return {
        "auto_unarchive": {
            "enable": True,
            "auto_clean": as_bool(cfg.get("auto_unarchive_auto_clean"), default=True),
            "auto_clean_zipdir": as_bool(
                cfg.get("auto_unarchive_auto_clean_zipdir"), default=True
            ),
        }
    }


def _display_name(title: str, savepath: str = "") -> str:
    name = (title or "").strip()
    if not name and savepath:
        name = str(savepath).rstrip("/").rsplit("/", 1)[-1].strip()
    name = name or "资源"
    return name if len(name) <= 42 else f"{name[:41]}…"


def _format_transfer_success(
    *,
    title: str,
    savepath: str,
    run_now: bool,
    persist_task: bool,
    unarchive: bool,
    qas_msg: str = "",
) -> str:
    """面向用户的短提示：标题 + 少量状态标签，不回吐 QAS SSE 原文。"""
    name = _display_name(title, savepath)
    raw = str(qas_msg or "")
    flags: list[str] = []
    if unarchive or ("云解压" in raw) or ("解压" in raw and "失败" not in raw):
        flags.append("云解压")
    if "SmartStrm" in raw or "smartstrm" in raw.lower():
        flags.append("SmartStrm")
    elif run_now:
        flags.append("已执行")
    if persist_task:
        flags.append("已写入任务")
    clean: list[str] = []
    for flag in flags:
        if flag not in clean:
            clean.append(flag)
    if clean:
        return f"转存成功：{name}（{' · '.join(clean)}）"
    return f"转存成功：{name}"


class TransferService:
    def __init__(
        self,
        *,
        qas_client,
        store: PluginStore,
        config_getter: Callable[[], dict],
        interval_guard: IntervalGuard,
        build_savepath: SavepathBuilder,
        after_success: AfterSuccess | None = None,
    ) -> None:
        self._qas = qas_client
        self._store = store
        self._config = config_getter
        self._interval_guard = interval_guard
        self._build_savepath = build_savepath
        self._after_success = after_success

    def _resolve_savepath(self, req: TransferRequest) -> str:
        path = (req.savepath or "").strip()
        if path:
            return path
        try:
            return str(self._build_savepath(req) or "")
        except TypeError:
            return str(self._build_savepath() or "")

    def transfer(self, req: TransferRequest) -> TransferResult:
        link = normalize_quark_url(req.shareurl, req.password)
        savepath = self._resolve_savepath(req)
        if not link:
            return TransferResult(ok=False, message="分享链接为空", savepath=savepath)

        allowed, wait_msg = self._interval_guard()
        if not allowed:
            return TransferResult(
                ok=False,
                message=wait_msg or "全局限速中，请稍后再试",
                savepath=savepath,
            )

        cfg = self._config() or {}
        want_precheck = as_bool(cfg.get("precheck_share"), default=True)
        if want_precheck:
            ok, msg, _ = precheck_share(
                self._store,
                self._qas.check_share,
                link,
                blacklist_ttl=int(cfg.get("blacklist_ttl") or 86400),
                snapshot_ttl=int(cfg.get("snapshot_ttl") or 3600),
            )
            if not ok:
                if str(msg or "").startswith("分享已拉黑:"):
                    return TransferResult(ok=False, message=msg, savepath=savepath)
                return TransferResult(
                    ok=False,
                    message=f"分享预检失败: {msg}",
                    savepath=savepath,
                )
        elif is_share_blacklisted(self._store, link):
            reason = get_blacklist_reason(self._store, link) or link
            return TransferResult(
                ok=False,
                message=f"分享已拉黑: {reason}",
                savepath=savepath,
            )

        return self._submit_qas(req, link, savepath, cfg)

    def _submit_qas(
        self,
        req: TransferRequest,
        link: str,
        savepath: str,
        cfg: dict,
    ) -> TransferResult:
        run_now = as_bool(cfg.get("run_now"), default=True)
        persist_task = as_bool(cfg.get("persist_task"), default=False)
        pattern = str(cfg.get("pattern") or "")
        replace = str(cfg.get("replace") or "")
        addition = _auto_unarchive_addition(cfg)
        taskname = _safe_taskname(req.title)
        qas_msg = ""

        if persist_task:
            ok, msg, _ = self._qas.add_task(
                taskname=taskname,
                shareurl=link,
                savepath=savepath,
                pattern=pattern,
                replace=replace,
                addition=addition,
            )
            if not ok:
                return TransferResult(
                    ok=False, message=f"写入任务失败: {msg}", savepath=savepath
                )
            qas_msg = str(msg or "")

        if run_now:
            ok, msg, _ = self._qas.run_now(
                taskname=taskname,
                shareurl=link,
                savepath=savepath,
                pattern=pattern,
                replace=replace,
                addition=addition,
            )
            if not ok:
                return TransferResult(
                    ok=False, message=f"立即执行失败: {msg}", savepath=savepath
                )
            qas_msg = str(msg or qas_msg)

        if not run_now and not persist_task:
            ok, msg, _ = self._qas.add_task(
                taskname=taskname,
                shareurl=link,
                savepath=savepath,
                pattern=pattern,
                replace=replace,
                addition=addition,
            )
            if not ok:
                return TransferResult(
                    ok=False, message=f"提交失败: {msg}", savepath=savepath
                )
            qas_msg = str(msg or "")

        result = TransferResult(
            ok=True,
            message=_format_transfer_success(
                title=req.title,
                savepath=savepath,
                run_now=run_now,
                persist_task=persist_task,
                unarchive=bool(addition),
                qas_msg=qas_msg,
            ),
            savepath=savepath,
        )
        if self._after_success:
            self._after_success(result, req)
        return result
