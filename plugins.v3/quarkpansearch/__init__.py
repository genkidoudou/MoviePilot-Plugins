# -*- coding: utf-8 -*-
"""夸克盘搜：资源搜索出夸克结果，点下载/保存时走 quark-auto-save 转存。"""

from __future__ import annotations

import re
import threading
import time
from typing import Any, Dict, List, Optional, Tuple

from app.log import logger

try:
    from app.sdk.plugin import _PluginBase
except ImportError:  # 兼容仍从 app.plugins 导入的宿主
    from app.plugins import _PluginBase

try:
    from app.sdk.events import Event, eventmanager
except ImportError:
    from app.core.event import eventmanager, Event

from app.schemas.types import ChainEventType

try:
    from app.domain.context import TorrentInfo
except ImportError:
    from app.schemas.context import TorrentInfo  # type: ignore

from .pansou import PanSouClient, is_quark_share, normalize_quark_url
from .qas import QuarkAutoSaveClient

SITE_NAME = "夸克盘搜"
BLACK_WORDS_DEFAULT = "花絮,预告,trailer,样片,sample,字幕组招聘,枪版,TC,TS"


def _pick(obj: Any, *names: str, default: Any = None) -> Any:
    """兼容 pydantic 模型 / dict / 普通对象取值。"""
    if obj is None:
        return default
    for name in names:
        if isinstance(obj, dict) and name in obj:
            value = obj.get(name)
            if value is not None:
                return value
        if hasattr(obj, name):
            value = getattr(obj, name)
            if value is not None:
                return value
    return default


def _set_field(obj: Any, name: str, value: Any) -> None:
    """兼容 dict / 对象写回链式事件字段。"""
    if obj is None:
        return
    if isinstance(obj, dict):
        obj[name] = value
        return
    try:
        setattr(obj, name, value)
    except Exception:
        pass


class QuarkPanSearch(_PluginBase):
    """PanSou 夸克搜索源 + 下载拦截转存到 quark-auto-save。"""

    plugin_name = "夸克盘搜"
    plugin_desc = "资源搜索展示夸克网盘结果；点击下载/保存时提交 quark-auto-save 转存"
    plugin_icon = "Cloud.png"
    plugin_version = "1.0.0"
    plugin_author = "luyanan"
    author_url = "https://github.com/luyanan"
    plugin_config_prefix = "quarkpansearch_"
    plugin_order = 28
    auth_level = 1

    _enabled = False
    _notify = True
    _pansou_url = "http://pansou:8085"
    _pansou_token = ""
    _qas_url = "http://quark-auto-save:5005"
    _qas_token = ""
    _savepath = "/MoviePilot"
    _pattern = ""
    _replace = ""
    _run_now = True
    _persist_task = False
    _global_interval = 10
    _black_words = BLACK_WORDS_DEFAULT
    _max_results = 50
    _search_timeout = 20
    _last_submit_at = 0.0
    _lock = threading.Lock()

    def init_plugin(self, config: Optional[dict] = None) -> None:
        """读取配置并建立运行状态。"""
        config = config or {}
        self._enabled = bool(config.get("enabled"))
        self._notify = bool(config.get("notify", True))
        self._pansou_url = str(config.get("pansou_url") or "http://pansou:8085").rstrip("/")
        self._pansou_token = str(config.get("pansou_token") or "").strip()
        self._qas_url = str(config.get("qas_url") or "http://quark-auto-save:5005").rstrip("/")
        self._qas_token = str(config.get("qas_token") or "").strip()
        self._savepath = str(config.get("savepath") or "/MoviePilot").strip() or "/MoviePilot"
        self._pattern = str(config.get("pattern") or "")
        self._replace = str(config.get("replace") or "")
        self._run_now = bool(config.get("run_now", True))
        self._persist_task = bool(config.get("persist_task", False))
        try:
            self._global_interval = max(0, int(config.get("global_interval") or 10))
        except (TypeError, ValueError):
            self._global_interval = 10
        self._black_words = str(config.get("black_words") or BLACK_WORDS_DEFAULT)
        try:
            self._max_results = max(1, min(200, int(config.get("max_results") or 50)))
        except (TypeError, ValueError):
            self._max_results = 50
        try:
            self._search_timeout = max(5, min(120, int(config.get("search_timeout") or 20)))
        except (TypeError, ValueError):
            self._search_timeout = 20
        self._lock = getattr(self, "_lock", None) or threading.Lock()
        if self._enabled:
            logger.info(
                f"【{self.plugin_name}】已启用：PanSou={self._pansou_url} "
                f"QAS={self._qas_url} savepath={self._savepath}"
            )

    def get_state(self) -> bool:
        """插件是否启用。"""
        return bool(self._enabled)

    @staticmethod
    def get_command() -> List[Dict[str, Any]]:
        return []

    def get_module(self) -> Dict[str, Any]:
        """注册为资源搜索源，进入 MP 资源搜索列表。"""
        return {
            "search_torrents": self.search_torrents,
            "async_search_torrents": self.async_search_torrents,
        }

    def get_api(self) -> List[Dict[str, Any]]:
        return [
            {
                "path": "/test",
                "endpoint": self.api_test,
                "methods": ["GET"],
                "auth": "apikey",
                "summary": "测试 PanSou / quark-auto-save 连通性",
            },
            {
                "path": "/transfer",
                "endpoint": self.api_transfer,
                "methods": ["POST"],
                "auth": "apikey",
                "summary": "手动提交一条夸克分享到 quark-auto-save",
            },
        ]

    def stop_service(self) -> None:
        """无常驻后台服务。"""
        return None

    # ------------------------------------------------------------------ search

    def search_torrents(
        self,
        site: dict,
        keyword: str,
        mtype: Any = None,
        page: Optional[int] = 0,
    ) -> List[TorrentInfo]:
        """
        插件资源源入口。

        宿主在聚合搜索时会以空 site 调用；普通站点搜索不会走这里。
        """
        if site or not keyword or not self.get_state():
            return []
        # 分页：PanSou 无真实分页，仅第一页返回
        try:
            page_no = int(page or 0)
        except (TypeError, ValueError):
            page_no = 0
        if page_no > 0:
            return []

        client = PanSouClient(
            self._pansou_url,
            token=self._pansou_token,
            timeout=self._search_timeout,
        )
        try:
            raw = client.search(keyword)
        except Exception as exc:
            logger.error(f"【{self.plugin_name}】PanSou 搜索异常: {exc}")
            return []

        black = self._split_words(self._black_words)
        torrents: List[TorrentInfo] = []
        for item in raw:
            title = str(item.get("title") or "")
            link = str(item.get("link") or "")
            if not link:
                continue
            lowered = title.lower()
            if any(w.lower() in lowered for w in black):
                continue

            desc_parts = [
                str(item.get("source") or ""),
                str(item.get("datetime") or ""),
                "点击下载将转存到夸克",
            ]
            if item.get("password"):
                desc_parts.insert(0, f"提取码:{item['password']}")
            description = " | ".join([p for p in desc_parts if p])

            try:
                torrent = TorrentInfo(
                    site_name=SITE_NAME,
                    site_cookie=None,
                    site_ua=None,
                    site_proxy=False,
                    site_order=0,
                    site_downloader=None,
                    title=title,
                    enclosure=link,
                    description=description,
                    size=0,
                    seeders=0,
                    peers=0,
                    grabs=0,
                    pubdate=str(item.get("datetime") or "") or None,
                    page_url=link,
                    labels=["夸克", "网盘", "PanSou"],
                    category=self._guess_category(mtype),
                )
            except (TypeError, ValueError) as exc:
                logger.warning(f"【{self.plugin_name}】构造 TorrentInfo 失败: {exc}")
                continue
            torrents.append(torrent)
            if len(torrents) >= self._max_results:
                break

        logger.info(
            f"【{self.plugin_name}】搜索完成 keyword={keyword!r} 返回 {len(torrents)} 条"
        )
        return torrents

    async def async_search_torrents(
        self,
        site: dict,
        keyword: str,
        mtype: Any = None,
        page: Optional[int] = 0,
    ) -> List[TorrentInfo]:
        """异步入口，直接复用同步搜索。"""
        return self.search_torrents(site=site, keyword=keyword, mtype=mtype, page=page)

    # -------------------------------------------------------------- download

    @eventmanager.register(ChainEventType.ResourceDownload)
    def on_resource_download(self, event: Event) -> None:
        """拦截夸克分享的下载动作，改为提交 quark-auto-save。"""
        if not self.get_state():
            return
        data = event.event_data
        if data is None:
            return

        context = _pick(data, "context")
        torrent = _pick(context, "torrent_info") if context is not None else None
        enclosure = str(_pick(torrent, "enclosure", default="") or "").strip()
        title = str(_pick(torrent, "title", default="") or "").strip() or "夸克转存"
        site_name = str(_pick(torrent, "site_name", default="") or "").strip()

        link = normalize_quark_url(enclosure)
        is_ours = site_name == SITE_NAME or is_quark_share(link)
        if not is_ours or not is_quark_share(link):
            return

        ok, message = self._submit_transfer(title=title, shareurl=link)
        _set_field(data, "cancel", True)
        _set_field(data, "source", self.plugin_name)
        _set_field(data, "reason", message)

        if ok:
            logger.info(f"【{self.plugin_name}】已拦截下载并转存: {title} -> {link}")
            if self._notify:
                try:
                    self.post_message(
                        title=f"{self.plugin_name} 转存已提交",
                        text=f"{title}\n{link}\n{message}",
                    )
                except Exception:
                    pass
        else:
            logger.error(f"【{self.plugin_name}】转存失败: {title} | {message}")
            if self._notify:
                try:
                    self.post_message(
                        title=f"{self.plugin_name} 转存失败",
                        text=f"{title}\n{link}\n{message}",
                    )
                except Exception:
                    pass

    def _submit_transfer(self, title: str, shareurl: str) -> Tuple[bool, str]:
        """带全局限速地提交转存。"""
        with self._lock:
            wait = self._global_interval - (time.time() - self._last_submit_at)
            if wait > 0:
                time.sleep(wait)
            self._last_submit_at = time.time()

            client = QuarkAutoSaveClient(
                self._qas_url,
                token=self._qas_token,
                timeout=30,
            )
            taskname = self._safe_taskname(title)
            messages: List[str] = []

            if self._persist_task:
                ok, msg, _ = client.add_task(
                    taskname=taskname,
                    shareurl=shareurl,
                    savepath=self._savepath,
                    pattern=self._pattern,
                    replace=self._replace,
                )
                if not ok:
                    return False, f"写入任务失败: {msg}"
                messages.append(f"已写入任务: {msg}")

            if self._run_now:
                ok, msg, _ = client.run_now(
                    taskname=taskname,
                    shareurl=shareurl,
                    savepath=self._savepath,
                    pattern=self._pattern,
                    replace=self._replace,
                )
                if not ok:
                    return False, f"立即执行失败: {msg}"
                messages.append(f"已立即执行: {msg}")

            if not self._run_now and not self._persist_task:
                # 兜底：至少写入任务
                ok, msg, _ = client.add_task(
                    taskname=taskname,
                    shareurl=shareurl,
                    savepath=self._savepath,
                    pattern=self._pattern,
                    replace=self._replace,
                )
                if not ok:
                    return False, f"提交失败: {msg}"
                messages.append(msg)

            return True, "；".join(messages) if messages else "已提交"

    # ----------------------------------------------------------------- API

    def api_test(self) -> Dict[str, Any]:
        """测试 PanSou / QAS 连通性。"""
        pansou_ok = False
        pansou_msg = ""
        try:
            client = PanSouClient(
                self._pansou_url,
                token=self._pansou_token,
                timeout=self._search_timeout,
            )
            sample = client.search("测试")
            pansou_ok = True
            pansou_msg = f"可达，样例返回 {len(sample)} 条（关键词=测试）"
        except Exception as exc:
            pansou_msg = str(exc)

        qas = QuarkAutoSaveClient(self._qas_url, token=self._qas_token)
        qas_ok, qas_msg = qas.health()
        success = pansou_ok and qas_ok
        return {
            "success": success,
            "message": "全部正常" if success else "存在不可用依赖",
            "pansou": {"ok": pansou_ok, "message": pansou_msg, "url": self._pansou_url},
            "qas": {"ok": qas_ok, "message": qas_msg, "url": self._qas_url},
            "savepath": self._savepath,
        }

    def api_transfer(
        self,
        shareurl: str,
        title: str = "",
    ) -> Dict[str, Any]:
        """手动转存接口，便于调试。"""
        if not self.get_state():
            return {"success": False, "message": "插件未启用"}
        link = normalize_quark_url(shareurl)
        if not is_quark_share(link):
            return {"success": False, "message": "不是有效的夸克分享链接"}
        ok, message = self._submit_transfer(title=title or "手动转存", shareurl=link)
        return {"success": ok, "message": message, "shareurl": link}

    # ------------------------------------------------------------------ UI

    def get_form(self) -> Tuple[List[dict], Dict[str, Any]]:
        """配置页。"""
        return [
            {
                "component": "VForm",
                "content": [
                    {
                        "component": "VRow",
                        "content": [
                            {
                                "component": "VCol",
                                "props": {"cols": 12, "md": 4},
                                "content": [
                                    {
                                        "component": "VSwitch",
                                        "props": {
                                            "model": "enabled",
                                            "label": "启用插件",
                                        },
                                    }
                                ],
                            },
                            {
                                "component": "VCol",
                                "props": {"cols": 12, "md": 4},
                                "content": [
                                    {
                                        "component": "VSwitch",
                                        "props": {
                                            "model": "notify",
                                            "label": "转存结果通知",
                                        },
                                    }
                                ],
                            },
                            {
                                "component": "VCol",
                                "props": {"cols": 12, "md": 4},
                                "content": [
                                    {
                                        "component": "VSwitch",
                                        "props": {
                                            "model": "run_now",
                                            "label": "立即执行转存",
                                            "hint": "调用 QAS /run_script_now，点保存后马上转存",
                                        },
                                    }
                                ],
                            },
                        ],
                    },
                    {
                        "component": "VRow",
                        "content": [
                            {
                                "component": "VCol",
                                "props": {"cols": 12, "md": 4},
                                "content": [
                                    {
                                        "component": "VSwitch",
                                        "props": {
                                            "model": "persist_task",
                                            "label": "同时写入 QAS 任务列表",
                                            "hint": "额外调用 /api/add_task 便于在 QAS 里留档",
                                        },
                                    }
                                ],
                            },
                            {
                                "component": "VCol",
                                "props": {"cols": 12, "md": 4},
                                "content": [
                                    {
                                        "component": "VTextField",
                                        "props": {
                                            "model": "global_interval",
                                            "label": "提交间隔(秒)",
                                            "type": "number",
                                            "hint": "防止连续点击触发夸克风控，默认 10",
                                        },
                                    }
                                ],
                            },
                            {
                                "component": "VCol",
                                "props": {"cols": 12, "md": 4},
                                "content": [
                                    {
                                        "component": "VTextField",
                                        "props": {
                                            "model": "max_results",
                                            "label": "最多返回条数",
                                            "type": "number",
                                        },
                                    }
                                ],
                            },
                        ],
                    },
                    {
                        "component": "VRow",
                        "content": [
                            {
                                "component": "VCol",
                                "props": {"cols": 12, "md": 6},
                                "content": [
                                    {
                                        "component": "VTextField",
                                        "props": {
                                            "model": "pansou_url",
                                            "label": "PanSou 地址",
                                            "placeholder": "http://pansou:8085",
                                            "hint": "容器内可用服务名；宿主机请填局域网 IP",
                                        },
                                    }
                                ],
                            },
                            {
                                "component": "VCol",
                                "props": {"cols": 12, "md": 6},
                                "content": [
                                    {
                                        "component": "VTextField",
                                        "props": {
                                            "model": "pansou_token",
                                            "label": "PanSou Token(可选)",
                                            "hint": "AUTH_ENABLED 时填写 JWT",
                                            "type": "password",
                                        },
                                    }
                                ],
                            },
                        ],
                    },
                    {
                        "component": "VRow",
                        "content": [
                            {
                                "component": "VCol",
                                "props": {"cols": 12, "md": 6},
                                "content": [
                                    {
                                        "component": "VTextField",
                                        "props": {
                                            "model": "qas_url",
                                            "label": "quark-auto-save 地址",
                                            "placeholder": "http://quark-auto-save:5005",
                                        },
                                    }
                                ],
                            },
                            {
                                "component": "VCol",
                                "props": {"cols": 12, "md": 6},
                                "content": [
                                    {
                                        "component": "VTextField",
                                        "props": {
                                            "model": "qas_token",
                                            "label": "QAS API Token",
                                            "hint": "QAS 系统配置 - API 中获取；放在 URL query",
                                            "type": "password",
                                        },
                                    }
                                ],
                            },
                        ],
                    },
                    {
                        "component": "VRow",
                        "content": [
                            {
                                "component": "VCol",
                                "props": {"cols": 12, "md": 6},
                                "content": [
                                    {
                                        "component": "VTextField",
                                        "props": {
                                            "model": "savepath",
                                            "label": "夸克转存目录",
                                            "placeholder": "/MoviePilot",
                                            "hint": "对应 QAS 的 savepath，需已在夸克中存在或由 QAS 创建",
                                        },
                                    }
                                ],
                            },
                            {
                                "component": "VCol",
                                "props": {"cols": 12, "md": 6},
                                "content": [
                                    {
                                        "component": "VTextField",
                                        "props": {
                                            "model": "search_timeout",
                                            "label": "搜索超时(秒)",
                                            "type": "number",
                                        },
                                    }
                                ],
                            },
                        ],
                    },
                    {
                        "component": "VRow",
                        "content": [
                            {
                                "component": "VCol",
                                "props": {"cols": 12, "md": 6},
                                "content": [
                                    {
                                        "component": "VTextField",
                                        "props": {
                                            "model": "pattern",
                                            "label": "文件匹配正则(可选)",
                                            "placeholder": "(.*)\\.(mp4|mkv)",
                                        },
                                    }
                                ],
                            },
                            {
                                "component": "VCol",
                                "props": {"cols": 12, "md": 6},
                                "content": [
                                    {
                                        "component": "VTextField",
                                        "props": {
                                            "model": "replace",
                                            "label": "重命名替换(可选)",
                                        },
                                    }
                                ],
                            },
                        ],
                    },
                    {
                        "component": "VRow",
                        "content": [
                            {
                                "component": "VCol",
                                "props": {"cols": 12},
                                "content": [
                                    {
                                        "component": "VTextField",
                                        "props": {
                                            "model": "black_words",
                                            "label": "标题黑名单词(逗号分隔)",
                                            "hint": "命中则不展示",
                                        },
                                    }
                                ],
                            }
                        ],
                    },
                    {
                        "component": "VRow",
                        "content": [
                            {
                                "component": "VCol",
                                "props": {"cols": 12},
                                "content": [
                                    {
                                        "component": "VAlert",
                                        "props": {
                                            "type": "info",
                                            "variant": "tonal",
                                            "text": (
                                                "使用方式：1) 资源搜索时与 BT/PT 一起出现「夸克盘搜」结果；"
                                                "2) 若宿主支持按源筛选，只选本源即可只搜网盘；"
                                                "3) 点下载/保存会拦截默认下载器，改为提交 quark-auto-save。"
                                                "安装/更新后请重启 MoviePilot。连通性："
                                                "/api/v1/plugin/QuarkPanSearch/test"
                                            ),
                                        },
                                    }
                                ],
                            }
                        ],
                    },
                ],
            }
        ], self._defaults()

    def get_page(self) -> List[dict]:
        """简单状态页。"""
        status = "已启用" if self._enabled else "未启用"
        return [
            {
                "component": "VAlert",
                "props": {
                    "type": "success" if self._enabled else "warning",
                    "variant": "tonal",
                    "text": (
                        f"{status}｜PanSou: {self._pansou_url}｜"
                        f"QAS: {self._qas_url}｜转存目录: {self._savepath}｜"
                        f"立即执行: {'开' if self._run_now else '关'}"
                    ),
                },
            }
        ]

    # -------------------------------------------------------------- helpers

    @staticmethod
    def _defaults() -> Dict[str, Any]:
        return {
            "enabled": False,
            "notify": True,
            "pansou_url": "http://pansou:8085",
            "pansou_token": "",
            "qas_url": "http://quark-auto-save:5005",
            "qas_token": "",
            "savepath": "/MoviePilot",
            "pattern": "",
            "replace": "",
            "run_now": True,
            "persist_task": False,
            "global_interval": 10,
            "black_words": BLACK_WORDS_DEFAULT,
            "max_results": 50,
            "search_timeout": 20,
        }

    @staticmethod
    def _split_words(text: str) -> List[str]:
        if not text:
            return []
        parts = re.split(r"[,，\s]+", text)
        return [p.strip() for p in parts if p.strip()]

    @staticmethod
    def _safe_taskname(title: str) -> str:
        name = re.sub(r'[\\/:*?"<>|]+', "_", (title or "").strip())
        return (name[:80] or "夸克转存").strip()

    @staticmethod
    def _guess_category(mtype: Any) -> Optional[str]:
        name = getattr(mtype, "name", "")
        value = getattr(mtype, "value", mtype)
        if name == "MOVIE" or value in ("电影", "Movie", "movie", "MOVIE"):
            return "电影"
        if name == "TV" or value in ("电视剧", "TV", "tv", "TV"):
            return "电视剧"
        return None
