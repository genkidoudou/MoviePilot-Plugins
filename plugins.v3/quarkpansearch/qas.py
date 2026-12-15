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
        return self._post_json("/api/add_task", payload)

    def run_now(
        self,
        taskname: str,
        shareurl: str,
        savepath: str,
        pattern: str = "",
        replace: str = "",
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
        return self._post_json("/run_script_now", {"tasklist": [task]}, allow_text=True)

    def health(self) -> Tuple[bool, str]:
        """探测 QAS 是否可访问（优先 /data）。"""
        if not self.base_url:
            return False, "未配置 quark-auto-save 地址"
        try:
            resp = requests.get(self._url("/data"), timeout=self.timeout)
            if resp.status_code == 401:
                return False, "Token 无效或未登录"
            if resp.status_code >= 400:
                return False, f"HTTP {resp.status_code}"
            body = resp.json() if "application/json" in (resp.headers.get("Content-Type") or "") else {}
            if isinstance(body, dict) and body.get("success") is False:
                return False, str(body.get("message") or "接口返回失败")
            return True, "连接成功"
        except Exception as exc:
            return False, str(exc)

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
                return True, text[:500] or "已触发执行", {"raw": text}
            return False, f"HTTP {resp.status_code}: {resp.text[:200]}", {}
        except Exception as exc:
            return False, str(exc), {}
