# -*- coding: utf-8 -*-
"""quark-auto-save API 客户端。"""

from __future__ import annotations

from typing import Any, Dict, Tuple
from urllib.parse import urlencode

import requests


class QuarkAutoSaveClient:
    """调用 Cp0204/quark-auto-save 的 add_task / run_script_now。"""

    def __init__(
        self,
        base_url: str,
        token: str = "",
        timeout: int = 30,
    ) -> None:
        self.base_url = (base_url or "").rstrip("/")
        self.token = (token or "").strip()
        self.timeout = max(5, int(timeout or 30))

    def _url(self, path: str) -> str:
        path = path if path.startswith("/") else f"/{path}"
        query = urlencode({"token": self.token}) if self.token else ""
        base = f"{self.base_url}{path}"
        return f"{base}?{query}" if query else base

    def add_task(
        self,
        taskname: str,
        shareurl: str,
        savepath: str,
        pattern: str = "",
        replace: str = "",
        addition: Dict[str, Any] | None = None,
    ) -> Tuple[bool, str, Dict[str, Any]]:
        """写入 QAS 任务列表。"""
        payload: Dict[str, Any] = {
            "taskname": taskname,
            "shareurl": shareurl,
            "savepath": savepath,
        }
        if pattern:
            payload["pattern"] = pattern
        if replace:
            payload["replace"] = replace
        if isinstance(addition, dict) and addition:
            payload["addition"] = addition
        return self._post_json("/api/add_task", payload)

    def run_now(
        self,
        taskname: str,
        shareurl: str,
        savepath: str,
        pattern: str = "",
        replace: str = "",
        addition: Dict[str, Any] | None = None,
    ) -> Tuple[bool, str, Dict[str, Any]]:
        """立即执行一次转存（不依赖任务列表是否已保存）。"""
        task: Dict[str, Any] = {
            "taskname": taskname,
            "shareurl": shareurl,
            "savepath": savepath,
        }
        if pattern:
            task["pattern"] = pattern
        if replace:
            task["replace"] = replace
        if isinstance(addition, dict) and addition:
            task["addition"] = addition
        return self._post_json("/run_script_now", {"tasklist": [task]}, allow_text=True)

    def health(self) -> Tuple[bool, str]:
        """探测 QAS 是否可访问（优先 /data）。"""
        ok, msg, _ = self.get_config()
        return ok, msg if ok else msg

    def get_config(self) -> Tuple[bool, str, Dict[str, Any]]:
        """读取 QAS 配置（含 cookie，不含 webui 密码）。"""
        if not self.base_url:
            return False, "未配置 quark-auto-save 地址", {}
        try:
            resp = requests.get(self._url("/data"), timeout=self.timeout)
            body = resp.json() if resp.text else {}
            if not isinstance(body, dict):
                body = {}
            if resp.status_code == 401:
                return False, "Token 无效或未登录", body
            if resp.status_code >= 400:
                return False, str(body.get("message") or f"HTTP {resp.status_code}"), body
            if body.get("success") is False:
                return False, str(body.get("message") or "接口返回失败"), body
            data = body.get("data") if isinstance(body.get("data"), dict) else body
            if not isinstance(data, dict):
                data = {}
            return True, "连接成功", data
        except Exception as exc:
            return False, str(exc), {}

    @staticmethod
    def normalize_cookies(cookie: str | list[str] | None) -> list[str]:
        """
        规范化 cookie 列表。

        多账号用换行分隔；单条 cookie 内部的 ``;`` 不能当作账号分隔符。
        """
        if cookie is None:
            return []
        if isinstance(cookie, list):
            return [str(item).strip() for item in cookie if str(item).strip()]
        text = str(cookie).strip()
        if not text:
            return []
        return [line.strip() for line in text.splitlines() if line.strip()]

    def update_cookie(self, cookie: str | list[str]) -> Tuple[bool, str]:
        """
        将夸克 Cookie 写入 QAS（POST /update，只改 cookie，不动任务列表）。

        QAS 约定：cookie 可为字符串或数组；数组第一项用于转存，其余仅签到。
        """
        cookies = self.normalize_cookies(cookie)
        if not cookies:
            return False, "Cookie 为空"
        if not self.base_url:
            return False, "未配置 quark-auto-save 地址"
        if not self.token:
            return False, "未配置 QAS Token"
        payload_cookie: str | list[str] = cookies[0] if len(cookies) == 1 else cookies
        try:
            resp = requests.post(
                self._url("/update"),
                headers={"Content-Type": "application/json"},
                json={"cookie": payload_cookie},
                timeout=self.timeout,
            )
            body = resp.json() if resp.text else {}
            if not isinstance(body, dict):
                body = {}
            if resp.status_code == 401:
                return False, "Token 无效或未登录"
            if resp.status_code >= 400:
                return False, str(body.get("message") or f"HTTP {resp.status_code}")
            if body.get("success") is False:
                return False, str(body.get("message") or "写入 Cookie 失败")
            return True, f"已同步 {len(cookies)} 个账号 Cookie 到 QAS"
        except Exception as exc:
            return False, str(exc)

    @staticmethod
    def _merge_plugins_dict(
        current: Dict[str, Any],
        patch: Dict[str, Dict[str, Any]],
    ) -> Dict[str, Any]:
        """浅合并 plugins：各子插件 dict 在原有键上 update，其它插件原样保留。"""
        plugins = dict(current or {})
        for name, fields in (patch or {}).items():
            if not isinstance(fields, dict):
                continue
            base = plugins.get(name) if isinstance(plugins.get(name), dict) else {}
            merged = dict(base)
            merged.update(fields)
            plugins[name] = merged
        return plugins

    def update_plugins_patch(
        self,
        patch: Dict[str, Dict[str, Any]],
    ) -> Tuple[bool, str]:
        """
        一次读取后合并写入多个 QAS plugins（避免多次 /update 互相覆盖）。

        ``patch`` 形如 ``{"smartstrm": {...}, "auto_unarchive": {...}}``。
        """
        if not patch:
            return True, "无插件配置需要同步"
        if not self.base_url:
            return False, "未配置 quark-auto-save 地址"
        if not self.token:
            return False, "未配置 QAS Token"

        ok, msg, data = self.get_config()
        if not ok:
            return False, f"读取 QAS 配置失败: {msg}"

        current = data.get("plugins") if isinstance(data.get("plugins"), dict) else {}
        merged = self._merge_plugins_dict(current, patch)
        # 无实际变化则跳过
        changed = False
        for name, fields in patch.items():
            if not isinstance(fields, dict):
                continue
            before = current.get(name) if isinstance(current.get(name), dict) else {}
            after = merged.get(name) if isinstance(merged.get(name), dict) else {}
            for key, value in fields.items():
                if before.get(key) != after.get(key):
                    changed = True
                    break
            if changed:
                break
        if not changed:
            return True, "QAS plugins 已是最新，无需重复同步"

        try:
            resp = requests.post(
                self._url("/update"),
                headers={"Content-Type": "application/json"},
                json={"plugins": merged},
                timeout=self.timeout,
            )
            body = resp.json() if resp.text else {}
            if not isinstance(body, dict):
                body = {}
            if resp.status_code == 401:
                return False, "Token 无效或未登录"
            if resp.status_code >= 400:
                return False, str(body.get("message") or f"HTTP {resp.status_code}")
            if body.get("success") is False:
                return False, str(body.get("message") or "写入 plugins 失败")
            names = "、".join(sorted(patch.keys()))
            return True, f"已同步 QAS plugins（{names}）"
        except Exception as exc:
            return False, str(exc)

    def update_smartstrm(
        self,
        webhook: str,
        strmtask: str,
        xlist_path_replace: str = "",
    ) -> Tuple[bool, str]:
        """
        合并写入 QAS ``plugins.smartstrm``（方案 A：转存成功后由 QAS 触发 SmartStrm）。

        必须先读全量 plugins 再回写，避免 ``/update`` 整段替换冲掉其它插件配置。
        """
        webhook = (webhook or "").strip()
        strmtask = (strmtask or "").strip()
        xlist_path_replace = (xlist_path_replace or "").strip()
        if not webhook or not strmtask:
            return False, "SmartStrm 需同时配置 Webhook 与任务名"
        return self.update_plugins_patch(
            {
                "smartstrm": {
                    "webhook": webhook,
                    "strmtask": strmtask,
                    "xlist_path_replace": xlist_path_replace,
                }
            }
        )

    @staticmethod
    def probe_smartstrm(webhook: str, timeout: int = 5) -> Tuple[bool, str]:
        """GET SmartStrm Webhook，校验连通性（不触发生成）。"""
        webhook = (webhook or "").strip()
        if not webhook:
            return False, "未配置 SmartStrm Webhook"
        try:
            resp = requests.get(webhook, timeout=max(3, int(timeout or 5)))
            body = resp.json() if resp.text else {}
            if not isinstance(body, dict):
                body = {}
            if resp.status_code >= 400:
                return False, str(body.get("message") or f"HTTP {resp.status_code}")
            if body.get("success") is False:
                return False, str(body.get("message") or "Webhook 返回失败")
            version = str(body.get("version") or "").strip()
            tip = "SmartStrm Webhook 可达"
            if version:
                tip = f"{tip}（v{version}）"
            return True, tip
        except Exception as exc:
            return False, str(exc)

    def update_auto_unarchive(
        self,
        global_enable: bool = False,
        max_concurrent: int = 3,
    ) -> Tuple[bool, str]:
        """
        合并写入 QAS ``plugins.auto_unarchive``。

        必须先读全量 plugins 再回写，避免 ``/update`` 整段替换冲掉其它插件配置。
        任务级 enable/auto_clean 由转存时 ``addition.auto_unarchive`` 注入。
        """
        try:
            concurrent = max(1, min(10, int(max_concurrent or 3)))
        except (TypeError, ValueError):
            concurrent = 3
        tip = "开" if global_enable else "关"
        ok, msg = self.update_plugins_patch(
            {
                "auto_unarchive": {
                    "global_enable": bool(global_enable),
                    "max_concurrent": concurrent,
                }
            }
        )
        if ok and "已是最新" in msg:
            return True, "QAS auto_unarchive 已是最新，无需重复同步"
        if ok and "已同步" in msg:
            return True, f"已同步 QAS auto_unarchive（全局={tip}，并发={concurrent}）"
        return ok, msg

    def test_cookie(self, cookie: str | list[str] | None = None) -> Tuple[bool, str]:
        """
        校验夸克 Cookie 是否可用于转存。

        优先直连夸克 ``account/info`` + ``path_list``（比 QAS quark_test 更稳，
        也不会把分享文件 JSON 整段塞进错误提示）。未传 cookie 时用 QAS 已保存账号。
        """
        cookies = self.normalize_cookies(cookie)
        if not cookies:
            # 未显式传入时，尝试读 QAS 当前 Cookie
            if not self.base_url:
                return False, "未配置夸克 Cookie"
            ok, _, data = self.get_config()
            if not ok:
                return False, "无法读取 QAS 配置以获取 Cookie"
            cookies = self.normalize_cookies(data.get("cookie"))
            if not cookies:
                return False, "QAS 中也没有夸克 Cookie"

        direct_ok, direct_msg = self._validate_cookie_direct(cookies[0])
        if direct_ok:
            return True, direct_msg

        # 直连失败时再跑一次 QAS quark_test，并做精简解读
        if not self.base_url:
            return False, direct_msg
        payload: Dict[str, Any] = {
            "quark_test": True,
            "cookie": cookies[0] if len(cookies) == 1 else cookies,
        }
        try:
            ok, message, detail = self._post_json(
                "/run_script_now",
                payload,
                allow_text=True,
            )
            raw = str((detail or {}).get("raw") or message or "")
            parsed_ok, parsed_msg = self._interpret_quark_test(raw)
            if parsed_ok:
                return True, parsed_msg
            # 两边都失败：优先给出直连结论，避免巨段 Traceback/文件 JSON
            if direct_msg:
                return False, f"{direct_msg}；QAS转存测试: {parsed_msg}"
            return False, parsed_msg if not ok else (message or parsed_msg)
        except Exception as exc:
            return False, f"{direct_msg}；QAS测试异常: {exc}"

    @staticmethod
    def _quark_pc_headers(cookie: str) -> Dict[str, str]:
        """与 QAS 一致的 PC 端请求头。"""
        return {
            "cookie": (cookie or "").strip(),
            "content-type": "application/json",
            "user-agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) quark-cloud-drive/3.14.2 Chrome/112.0.5615.165 "
                "Electron/24.1.3.8 Safari/537.36 Channel/pckk_other_ch"
            ),
        }

    def _validate_cookie_direct(self, cookie: str) -> Tuple[bool, str]:
        """直连夸克校验 Cookie：账号信息 + 根目录 path_list。"""
        cookie = (cookie or "").strip()
        if not cookie:
            return False, "Cookie 为空"
        if "__uid" not in cookie and "__pus" not in cookie:
            return False, "Cookie 缺少必要字段（__uid/__pus）"
        headers = self._quark_pc_headers(cookie)
        try:
            info = requests.get(
                "https://pan.quark.cn/account/info",
                params={"fr": "pc", "platform": "pc"},
                headers=headers,
                timeout=min(self.timeout, 20),
            )
            info_body = info.json() if info.text else {}
            account = info_body.get("data") if isinstance(info_body, dict) else None
            if not isinstance(account, dict) or not account:
                return False, "Cookie 无效或已过期（account/info 无数据）"
            nickname = str(account.get("nickname") or "").strip() or "已登录"

            path_resp = requests.post(
                "https://drive.quark.cn/1/clouddrive/file/info/path_list",
                params={"pr": "ucpro", "fr": "pc"},
                headers=headers,
                # 校验常用转存根目录；不存在时仍应返回 code=0（空列表）
                json={"file_path": ["/MoviePilot", "/"], "namespace": "0"},
                timeout=min(self.timeout, 20),
            )
            path_body = path_resp.json() if path_resp.text else {}
            if not isinstance(path_body, dict):
                return False, f"Cookie 登录为「{nickname}」，但目录接口返回异常"
            # 注意：code=0 是成功，不能写 `code or -1`（0 会被当成假值）
            try:
                path_code = int(path_body["code"]) if "code" in path_body else -1
            except (TypeError, ValueError):
                path_code = -1
            if path_code != 0:
                msg = str(path_body.get("message") or "目录接口失败")
                if "guest" in msg.lower() or "login" in msg.lower():
                    return False, (
                        f"账号「{nickname}」可登录，但网盘接口仍是游客态。"
                        "请用浏览器验证码登录 pan.quark.cn 后复制完整 Cookie，或重新扫码。"
                    )
                return False, f"账号「{nickname}」可登录，但目录校验失败：{msg}"
            return True, f"Cookie 有效（账号: {nickname}）"
        except Exception as exc:
            return False, f"直连校验失败: {exc}"

    @staticmethod
    def _interpret_quark_test(text: str) -> Tuple[bool, str]:
        """把 QAS quark_test 的 SSE 日志收成短结论，避免文件 JSON / Traceback 刷屏。"""
        raw = text or ""
        # 去掉 SSE 前缀，便于匹配
        lines: list[str] = []
        for line in raw.splitlines():
            item = line.strip()
            if item.startswith("data:"):
                item = item[5:].strip()
            if item and item != "[DONE]":
                lines.append(item)
        joined = "\n".join(lines)

        if "✅ 转存测试成功" in joined:
            return True, "QAS 转存测试通过"
        if any(m in joined for m in ("登录失败", "cookie无效", "cookie 无效", "账号登录失败")):
            return False, "Cookie 无效或已过期"

        share_ok = "获取分享:" in joined and ("fid" in joined or "file_name" in joined)
        guest = "require login" in joined.lower() or "[guest]" in joined.lower()
        save_fail = "转存测试失败" in joined
        if share_ok and (guest or save_fail):
            return False, (
                "可读分享，但转存建目录失败（游客态/目录接口）。"
                "建议浏览器验证码登录后复制完整 Cookie，或重新扫码。"
            )
        if "Traceback" in joined or "转存测试失败" in joined:
            # 只保留短错误行
            tips = [
                ln for ln in lines
                if ln.startswith(("❌", "获取目录", "转存测试")) or "require login" in ln.lower()
            ]
            tip = "；".join(tips[-3:]) if tips else "QAS 转存测试失败"
            return False, tip[:200]
        if share_ok:
            return True, "Cookie 可用于读取分享（QAS 未完整跑完转存测试）"
        return False, "QAS Cookie 测试未通过"

    def check_share(self, shareurl: str) -> Tuple[bool, str, Dict[str, Any]]:
        """转存前预检分享是否仍有效（QAS /get_share_detail）。"""
        shareurl = (shareurl or "").strip()
        if not shareurl:
            return False, "分享链接为空", {}
        if not self.base_url:
            return False, "未配置 quark-auto-save 地址", {}
        try:
            resp = requests.post(
                self._url("/get_share_detail"),
                headers={"Content-Type": "application/json"},
                json={"shareurl": shareurl},
                timeout=min(self.timeout, 60),
            )
            try:
                body = resp.json() if resp.text else {}
            except Exception:
                body = {}
            if not isinstance(body, dict):
                body = {"raw": body}

            if resp.status_code == 401:
                return False, "Token 无效或未登录", body
            if resp.status_code >= 400:
                return False, str(body.get("message") or f"HTTP {resp.status_code}"), body

            ok, message, detail = self._interpret_share_detail(body)
            return ok, message, detail
        except Exception as exc:
            return False, f"预检请求失败: {exc}", {}

    @staticmethod
    def _interpret_share_detail(body: Dict[str, Any]) -> Tuple[bool, str, Dict[str, Any]]:
        """解析 get_share_detail 返回，统一失效/空目录等错误文案。"""
        data = body.get("data") if isinstance(body.get("data"), dict) else {}
        error = ""
        if isinstance(data, dict):
            error = str(data.get("error") or data.get("message") or "").strip()
        if not error:
            error = str(body.get("message") or body.get("error") or "").strip()

        # QAS 常见：{"success":false,"data":{"error":"文件不存在"}}
        if body.get("success") is False or error:
            text = error or "分享不可用"
            normalized = QuarkAutoSaveClient._normalize_share_error(text)
            return False, normalized, {"body": body}

        file_list = []
        if isinstance(data, dict):
            raw_list = data.get("list")
            if isinstance(raw_list, list):
                file_list = raw_list
            share_meta = data.get("share") if isinstance(data.get("share"), dict) else {}
        else:
            share_meta = {}

        # 没有 data.list 视为无效（避免 QAS KeyError: data）
        if "list" not in data and not file_list:
            # 有些版本成功时 list 在顶层
            top_list = body.get("list")
            if isinstance(top_list, list):
                file_list = top_list
            else:
                return False, "分享详情无文件列表（可能已失效）", {"body": body}

        if not file_list:
            return False, "分享内容为空或已失效", {"body": body}

        title = ""
        if isinstance(share_meta, dict):
            title = str(share_meta.get("title") or share_meta.get("name") or "").strip()
        count = len(file_list)
        tip = f"分享有效，共 {count} 项"
        if title:
            tip = f"分享有效「{title}」，共 {count} 项"
        return True, tip, {"body": body, "count": count, "title": title}

    @staticmethod
    def _normalize_share_error(text: str) -> str:
        """把 QAS/夸克原始错误转成更直观的提示。"""
        raw = (text or "").strip()
        lower = raw.lower()
        mapping = (
            (("文件不存在", "不存在"), "分享地址已失效或不存在"),
            (("失效", "过期", "expired"), "分享地址已失效"),
            (("取消", "forbidden", "禁止"), "分享不可访问"),
            (("提取码", "密码", "password"), "分享需要提取码"),
        )
        for keys, tip in mapping:
            if any(k.lower() in lower or k in raw for k in keys):
                return tip if tip == raw or raw in tip else f"{tip}（{raw}）"
        if raw:
            return f"分享不可用：{raw}"
        return "分享不可用"

    def _post_json(
        self,
        path: str,
        payload: Dict[str, Any],
        allow_text: bool = False,
    ) -> Tuple[bool, str, Dict[str, Any]]:
        if not self.base_url:
            return False, "未配置 quark-auto-save 地址", {}
        try:
            resp = requests.post(
                self._url(path),
                headers={"Content-Type": "application/json"},
                json=payload,
                timeout=self.timeout,
            )
            content_type = resp.headers.get("Content-Type") or ""
            if "application/json" in content_type:
                body = resp.json() if resp.text else {}
                if not isinstance(body, dict):
                    body = {"raw": body}
                if resp.status_code >= 400:
                    return False, str(body.get("message") or f"HTTP {resp.status_code}"), body
                if body.get("success") is False:
                    return False, str(body.get("message") or "提交失败"), body
                return True, str(body.get("message") or "成功"), body
            if allow_text and resp.status_code < 400:
                text = (resp.text or "").strip()
                summary = self._summarize_sse(text)
                ok = summary.get("ok", True)
                message = str(summary.get("message") or text[:500] or "已触发执行")
                return ok, message, {"raw": text, **summary}
            return False, f"HTTP {resp.status_code}: {resp.text[:200]}", {}
        except Exception as exc:
            return False, str(exc), {}

    @staticmethod
    def _summarize_sse(text: str) -> Dict[str, Any]:
        """解析 QAS SSE 日志，把 Traceback / 业务失败转成明确错误。"""
        lines: list[str] = []
        for raw in (text or "").splitlines():
            line = raw.strip()
            if line.startswith("data:"):
                line = line[5:].strip()
            if line and line != "[DONE]":
                lines.append(line)

        joined = "\n".join(lines)
        lower = joined.lower()
        if "traceback (most recent call last)" in lower:
            # 截取最后一段异常类型/信息
            err_lines = [ln for ln in lines if ln]
            tail = " | ".join(err_lines[-8:])
            return {
                "ok": False,
                "message": f"QAS 执行异常: {tail}",
                "lines": err_lines[-30:],
            }
        success_marks = ("转存完成", "添加追更", "追更成功")
        has_success = any(mark in joined for mark in success_marks)
        # 「无推送渠道」只是 QAS 通知未配置，不算转存失败
        fail_marks = ("转存失败", "分享失效", "分享地址已失效", "文件不存在", "提取码", "需要验证")
        if any(mark in joined for mark in fail_marks) and not has_success:
            return {
                "ok": False,
                "message": " | ".join(err_lines[-6:]) if (err_lines := [ln for ln in lines if ln]) else joined[:300],
                "lines": lines[-30:],
            }
        # 宽泛「失败/错误」仅在无成功标记时才判失败，避免误伤
        if not has_success and ("失败" in joined or "错误" in joined) and "无推送渠道" not in joined:
            if "traceback" in lower or "error" in lower or "失败" in joined:
                return {
                    "ok": False,
                    "message": " | ".join(err_lines[-6:]) if (err_lines := [ln for ln in lines if ln]) else joined[:300],
                    "lines": lines[-30:],
                }
        tip_lines = [
            ln
            for ln in lines
            if "无推送渠道" not in ln
            and "程序结束" not in ln
            and "插件收尾" not in ln
            and not set(ln.strip()) <= {"=", "-", " "}
        ]
        # 成功时只回短标签，避免 SSE 原文/emoji/重复路径刷进前端提示
        flags: list[str] = []
        if has_success or any("转存完成" in ln for ln in tip_lines):
            flags.append("转存完成")
        elif any(k in joined for k in ("添加追更", "追更成功")):
            flags.append("转存完成")
        if any("SmartStrm" in ln for ln in tip_lines):
            flags.append("SmartStrm")
        if any(("云解压" in ln) or ("解压" in ln and "失败" not in ln) for ln in tip_lines):
            flags.append("云解压")
        if flags:
            message = " · ".join(flags)
        elif tip_lines:
            # 兜底：取最后一行并去掉 emoji
            tail = tip_lines[-1]
            for ch in ("📢", "✅", "❌", "⚠️", "🎉"):
                tail = tail.replace(ch, "")
            message = " ".join(tail.split())[:80] or "已触发执行"
        else:
            message = "已触发执行"
        return {
            "ok": True,
            "message": message[:120],
            "lines": lines[-30:],
        }
