# -*- coding: utf-8 -*-
"""夸克网页扫码登录：获取可用于 QAS 的 Cookie（体验对齐 SmartStrm「获取登录二维码」）。"""

from __future__ import annotations

import base64
import threading
import time
import uuid
from typing import Any, Dict, Tuple
from urllib.parse import urlencode

import requests

QUARK_HOME = "https://pan.quark.cn/"
QUARK_TOKEN_URL = "https://uop.quark.cn/cas/ajax/getTokenForQrcodeLogin"
QUARK_TICKET_URL = "https://uop.quark.cn/cas/ajax/getServiceTicketByQrcodeToken"
QUARK_EXCHANGE_URL = "https://pan.quark.cn/account/info"
QUARK_SCAN_URL = "https://su.quark.cn/4_eMHBJ"
QUARK_CONFIG_URL = "https://drive.quark.cn/1/clouddrive/config"
QUARK_PC_LIST_URL = "https://drive-pc.quark.cn/1/clouddrive/file/sort"
QUARK_CLIENT_ID = "532"
QUARK_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
QUARK_LIST_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/87.0.4280.88 Safari/537.36"
)
AUTH_COOKIE_NAMES = ("__pus", "__puus", "__kp", "__kps", "__ktd", "__uid")

QR_DURATION = 180
QR_POLL_DELAY = 2.0
QR_SAVE_WINDOW = 300
QR_MAX_SESSIONS = 8


class QuarkQRLogin:
    """单次网页 CAS 扫码会话。"""

    def __init__(self) -> None:
        self._session = requests.Session()
        self._session.headers.update(
            {
                "User-Agent": QUARK_UA,
                "Accept": "application/json, text/plain, */*",
                "Accept-Language": "zh-CN,zh;q=0.9",
                "Origin": "https://pan.quark.cn",
                "Referer": QUARK_HOME,
            }
        )
        self.token = ""
        self._retried = False

    def start(self) -> str:
        """申请二维码，返回夸克 App 扫码 URL。"""
        self._session.get(QUARK_HOME, timeout=8)
        params = {
            "client_id": QUARK_CLIENT_ID,
            "v": "1.2",
            "request_id": str(uuid.uuid4()),
        }
        resp = self._session.get(QUARK_TOKEN_URL, params=params, timeout=8)
        body = resp.json() if resp.text else {}
        status = int(body.get("status") or 0)
        members = ((body.get("data") or {}).get("members") or {})
        token = str(members.get("token") or "").strip()
        if status != 2000000 or not token:
            raise RuntimeError(f"申请二维码失败（status={status}）")
        self.token = token
        self._retried = False
        query = urlencode(
            {
                "token": token,
                "client_id": QUARK_CLIENT_ID,
                "ssb": "weblogin",
                "uc_param_str": "",
                "uc_biz_str": "S:custom|OPT:SAREA@0|OPT:IMMERSIVE@1|OPT:BACK_BTN_STYLE@0",
            }
        )
        return f"{QUARK_SCAN_URL}?{query}"

    def poll(self) -> Tuple[str, str]:
        """
        轮询扫码状态。

        :return: (status, cookie) status=waiting|expired|authorized|error
        """
        if not self.token:
            return "expired", ""
        params = {
            "client_id": QUARK_CLIENT_ID,
            "v": "1.2",
            "request_id": str(uuid.uuid4()),
            "token": self.token,
        }
        resp = self._session.get(QUARK_TICKET_URL, params=params, timeout=8)
        body = resp.json() if resp.text else {}
        status = int(body.get("status") or 0)
        if status == 50004001:
            self._retried = False
            return "waiting", ""
        if status == 50004002:
            self.token = ""
            return "expired", ""
        if status == 50001:
            if not self._retried:
                self._retried = True
                return "waiting", ""
            self.token = ""
            return "error", "夸克登录服务暂时不可用"
        if status != 2000000:
            self.token = ""
            return "error", f"登录查询失败（status={status}）"

        members = ((body.get("data") or {}).get("members") or {})
        ticket = str(members.get("service_ticket") or "").strip()
        self.token = ""
        if not ticket:
            return "error", "未返回登录票据"
        cookie = self._exchange(ticket)
        return "authorized", cookie

    def _exchange(self, ticket: str) -> str:
        """用 service_ticket 换取网盘 Cookie。"""
        ctoken = ""
        for cookie in self._session.cookies:
            if cookie.name == "ctoken" and cookie.value:
                ctoken = cookie.value
                break
        headers = {}
        if ctoken:
            headers["X-CSRF-Token"] = ctoken
        # 不自动跟随跳转，避免吞掉 Set-Cookie
        resp = self._session.get(
            QUARK_EXCHANGE_URL,
            params={"st": ticket, "lw": "scan"},
            headers=headers,
            timeout=8,
            allow_redirects=False,
        )
        # 手动跟有限跳转并保留 cookie
        hops = 0
        while resp.is_redirect and hops < 5:
            loc = resp.headers.get("Location") or ""
            if not loc:
                break
            resp = self._session.get(loc, timeout=8, allow_redirects=False)
            hops += 1

        try:
            payload = resp.json() if resp.text else {}
        except Exception:
            payload = {}
        if isinstance(payload, dict) and payload.get("success") is False:
            code = str(payload.get("code") or "")
            if "50051" in code:
                raise RuntimeError("登录票据已失效，请刷新二维码")
            raise RuntimeError("夸克拒绝签发登录凭证，请刷新二维码")

        auth = self._collect_auth_cookies()
        if not auth.get("__puus"):
            if not auth.get("__pus"):
                raise RuntimeError("扫码已确认，但未拿到登录 Cookie")
            self._complete_cookies(auth)
        return self._auth_header(auth)

    def _collect_auth_cookies(self) -> Dict[str, str]:
        auth: Dict[str, str] = {}
        for cookie in self._session.cookies:
            if cookie.name in AUTH_COOKIE_NAMES and cookie.value:
                auth[cookie.name] = f"{cookie.name}={cookie.value}"
        return auth

    def _complete_cookies(self, auth: Dict[str, str]) -> None:
        """部分账号扫码只给 __pus，再调网盘接口补 __puus。"""
        cookie_header = self._auth_header(auth)
        steps = (
            (
                QUARK_CONFIG_URL,
                {"pr": "ucpro", "fr": "pc"},
                QUARK_LIST_UA,
                "https://pan.quark.cn",
            ),
            (
                QUARK_PC_LIST_URL,
                {
                    "pr": "ucpro",
                    "fr": "pc",
                    "uc_param_str": "",
                    "pdir_fid": "0",
                    "_page": "1",
                    "_size": "50",
                    "_fetch_total": "1",
                },
                QUARK_UA,
                QUARK_HOME,
            ),
        )
        for endpoint, params, ua, referer in steps:
            try:
                resp = requests.get(
                    endpoint,
                    params=params,
                    headers={
                        "Cookie": cookie_header,
                        "User-Agent": ua,
                        "Referer": referer,
                        "Accept": "application/json, text/plain, */*",
                    },
                    timeout=8,
                )
                for name, value in resp.cookies.items():
                    if name in AUTH_COOKIE_NAMES and value:
                        auth[name] = f"{name}={value}"
                if auth.get("__puus"):
                    return
            except Exception:
                continue
        raise RuntimeError("扫码已确认，但未能补全登录 Cookie，请重试")

    @staticmethod
    def _auth_header(auth: Dict[str, str]) -> str:
        parts = [auth[name] for name in AUTH_COOKIE_NAMES if auth.get(name)]
        return "; ".join(parts)


class QuarkQRSessionManager:
    """进程内扫码会话表。"""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._sessions: Dict[str, Dict[str, Any]] = {}

    def start(self) -> Dict[str, Any]:
        self._purge()
        with self._lock:
            if len(self._sessions) >= QR_MAX_SESSIONS:
                raise RuntimeError("扫码请求过多，请稍后再试")
            session_id = uuid.uuid4().hex
            client = QuarkQRLogin()
            self._sessions[session_id] = {
                "client": client,
                "expires_at": time.time() + QR_DURATION,
                "next_poll": 0.0,
                "cookie": "",
                "busy": False,
            }
        try:
            qr_url = client.start()
        except Exception:
            with self._lock:
                self._sessions.pop(session_id, None)
            raise
        with self._lock:
            item = self._sessions.get(session_id)
            if item:
                item["expires_at"] = time.time() + QR_DURATION
                item["next_poll"] = time.time() + QR_POLL_DELAY
        return {
            "session_id": session_id,
            "qr_url": qr_url,
            "qr_image": self._qr_image_data_url(qr_url),
            "expires_in": QR_DURATION,
            "hint": "请用「夸克 App」扫一扫（系统相机/微信无效）",
        }

    def poll(self, session_id: str) -> Dict[str, Any]:
        session_id = (session_id or "").strip()
        now = time.time()
        with self._lock:
            item = self._sessions.get(session_id)
            if not item or now >= float(item["expires_at"]):
                self._sessions.pop(session_id, None)
                return {"status": "expired", "message": "二维码已过期，请重新获取"}
            if item.get("cookie"):
                return {"status": "authorized", "message": "已登录", "cookie": item["cookie"]}
            if item.get("busy") or now < float(item.get("next_poll") or 0):
                return {"status": "waiting", "message": "等待扫码确认…"}
            item["busy"] = True
            client: QuarkQRLogin = item["client"]
            deadline = float(item["expires_at"])

        try:
            status, cookie_or_err = client.poll()
        except Exception as exc:
            with self._lock:
                self._sessions.pop(session_id, None)
            return {"status": "error", "message": str(exc)}

        with self._lock:
            item = self._sessions.get(session_id)
            if not item:
                return {"status": "expired", "message": "会话已结束"}
            if time.time() >= deadline:
                self._sessions.pop(session_id, None)
                return {"status": "expired", "message": "二维码已过期，请重新获取"}
            if status == "waiting":
                item["busy"] = False
                item["next_poll"] = time.time() + QR_POLL_DELAY
                return {"status": "waiting", "message": "等待扫码确认…"}
            if status == "authorized" and cookie_or_err:
                item["cookie"] = cookie_or_err
                item["expires_at"] = time.time() + QR_SAVE_WINDOW
                item["busy"] = False
                return {
                    "status": "authorized",
                    "message": "扫码成功，已获取 Cookie",
                    "cookie": cookie_or_err,
                }
            self._sessions.pop(session_id, None)
            return {
                "status": status if status in {"expired", "error"} else "error",
                "message": cookie_or_err or "扫码失败",
            }

    def take_cookie(self, session_id: str) -> str:
        """取出并清除会话中的 Cookie。"""
        with self._lock:
            item = self._sessions.pop((session_id or "").strip(), None)
            if not item:
                return ""
            return str(item.get("cookie") or "")

    def _purge(self) -> None:
        now = time.time()
        with self._lock:
            dead = [sid for sid, item in self._sessions.items() if now >= float(item["expires_at"])]
            for sid in dead:
                self._sessions.pop(sid, None)

    @staticmethod
    def _qr_image_data_url(qr_url: str) -> str:
        """生成 data URL。无 ``qrcode`` 库时返回空（不再外传第三方图床）。"""
        try:
            import qrcode  # type: ignore
            from io import BytesIO

            img = qrcode.make(qr_url)
            buf = BytesIO()
            img.save(buf, format="PNG")
            b64 = base64.b64encode(buf.getvalue()).decode("ascii")
            return f"data:image/png;base64,{b64}"
        except Exception:
            return ""


# 插件进程内单例
qr_manager = QuarkQRSessionManager()
