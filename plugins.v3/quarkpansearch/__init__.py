# -*- coding: utf-8 -*-
"""夸克盘搜：资源搜索出夸克结果，点下载/保存时走 quark-auto-save 转存。"""

from __future__ import annotations

import re
import threading
import time
from typing import Any, Dict, List, Optional, Tuple

from app.sdk.logging import logger
from app.sdk.plugin import _PluginBase
from app.sdk.events import Event, eventmanager
from app.schemas.types import ChainEventType, EventType

try:
    from app.domain.context import TorrentInfo
except ImportError:
    from app.schemas.context import TorrentInfo  # type: ignore

from .search.pansou.client import PanSouClient, is_quark_share, normalize_quark_url
from .qas import QuarkAutoSaveClient
from .quark_qr import qr_manager
from .util import as_bool, torrent_result_labels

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
    """PanSou / SeedHub 夸克搜索源 + 下载拦截转存到 quark-auto-save。"""

    plugin_name = "夸克盘搜"
    plugin_desc = "资源搜索/订阅搜索出夸克结果（PanSou + SeedHub）；扫码获取 Cookie 并同步到 QAS；转存后由 QAS 触发 SmartStrm"
    plugin_icon = "Cloud.png"
    plugin_version = "1.4.0"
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
    _quark_cookie = ""
    _sync_cookie_to_qas = True
    _smartstrm_webhook = ""
    _smartstrm_task = ""
    _smartstrm_path_replace = ""
    _sync_smartstrm_to_qas = True
    _auto_unarchive_enable = False
    _auto_unarchive_auto_clean = True
    _auto_unarchive_auto_clean_zipdir = True
    _auto_unarchive_global = False
    _auto_unarchive_max_concurrent = 3
    _sync_auto_unarchive_to_qas = True
    _savepath = "/MoviePilot"
    _path_with_meta = True
    _pattern = ""
    _replace = ""
    _run_now = True
    _persist_task = False
    _precheck_share = True
    _subscribe_boost = True
    _boost_tags = "WEB-DL 1080p"
    _assume_size_mb = 2048
    _assume_seeders = 50
    _global_interval = 10
    _black_words = BLACK_WORDS_DEFAULT
    _max_results = 50
    _search_timeout = 20
    _pansou_refresh = False
    _site_id = None  # Optional[int]: 站点库整型 id
    _search_handler = None
    _search_registry = None
    _circuit = None
    _plugin_store = None
    _search_config = None
    _transfer_service = None
    _message_handler = None
    _auto_transfer_user_message = False
    _last_submit_at = 0.0
    _lock = threading.Lock()

    def init_plugin(self, config: Optional[dict] = None) -> None:
        """读取配置并建立运行状态。"""
        config = config or {}
        self._enabled = as_bool(config.get("enabled"), default=False)
        self._notify = as_bool(config.get("notify"), default=True)
        self._pansou_url = str(config.get("pansou_url") or "http://pansou:8085").rstrip("/")
        self._pansou_token = str(config.get("pansou_token") or "").strip()
        self._qas_url = str(config.get("qas_url") or "http://quark-auto-save:5005").rstrip("/")
        self._qas_token = str(config.get("qas_token") or "").strip()
        if as_bool(config.get("clear_quark_cookie"), default=False):
            self._clear_quark_cookie(persist=True, reset_flag=True, config=config)
        else:
            self._quark_cookie = self._resolve_cookie_on_init(config)
        self._sync_cookie_to_qas = as_bool(config.get("sync_cookie_to_qas"), default=True)
        self._smartstrm_webhook = str(config.get("smartstrm_webhook") or "").strip()
        self._smartstrm_task = str(config.get("smartstrm_task") or "").strip()
        self._smartstrm_path_replace = str(config.get("smartstrm_path_replace") or "").strip()
        self._sync_smartstrm_to_qas = as_bool(config.get("sync_smartstrm_to_qas"), default=True)
        self._auto_unarchive_enable = as_bool(config.get("auto_unarchive_enable"), default=False)
        self._auto_unarchive_auto_clean = as_bool(config.get("auto_unarchive_auto_clean"), default=True)
        self._auto_unarchive_auto_clean_zipdir = as_bool(
            config.get("auto_unarchive_auto_clean_zipdir"), default=True
        )
        self._auto_unarchive_global = as_bool(config.get("auto_unarchive_global"), default=False)
        self._sync_auto_unarchive_to_qas = as_bool(
            config.get("sync_auto_unarchive_to_qas"), default=True
        )
        try:
            self._auto_unarchive_max_concurrent = max(
                1, min(10, int(config.get("auto_unarchive_max_concurrent") or 3))
            )
        except (TypeError, ValueError):
            self._auto_unarchive_max_concurrent = 3
        self._savepath = str(config.get("savepath") or "/MoviePilot").strip() or "/MoviePilot"
        self._path_with_meta = as_bool(config.get("path_with_meta"), default=True)
        self._pattern = str(config.get("pattern") or "")
        self._replace = str(config.get("replace") or "")
        self._run_now = as_bool(config.get("run_now"), default=True)
        self._persist_task = as_bool(config.get("persist_task"), default=False)
        self._precheck_share = as_bool(config.get("precheck_share"), default=True)
        self._auto_transfer_user_message = as_bool(
            config.get("auto_transfer_user_message"), default=False
        )
        self._subscribe_boost = as_bool(config.get("subscribe_boost"), default=True)
        self._pansou_refresh = as_bool(config.get("pansou_refresh"), default=False)
        self._boost_tags = str(config.get("boost_tags") or "WEB-DL 1080p").strip() or "WEB-DL 1080p"
        try:
            self._assume_size_mb = max(100, min(102400, int(config.get("assume_size_mb") or 2048)))
        except (TypeError, ValueError):
            self._assume_size_mb = 2048
        try:
            self._assume_seeders = max(1, min(9999, int(config.get("assume_seeders") or 50)))
        except (TypeError, ValueError):
            self._assume_seeders = 50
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
            cookie_accounts = len(QuarkAutoSaveClient.normalize_cookies(self._quark_cookie))
            logger.info(
                f"【{self.plugin_name}】已启用：v{self.plugin_version} "
                f"PanSou={self._pansou_url} QAS={self._qas_url} "
                f"savepath={self._savepath} "
                f"分类路径={'开' if self._path_with_meta else '关'} "
                f"订阅增强={'开' if self._subscribe_boost else '关'} "
                f"Cookie账号={cookie_accounts} "
                f"同步QAS={'开' if self._sync_cookie_to_qas else '关'} "
                f"SmartStrm={'已配' if self._smartstrm_webhook and self._smartstrm_task else '未配'} "
                f"云解压={'开' if self._auto_unarchive_enable else '关'} "
                f"precheck={'开' if self._precheck_share else '关'}"
            )
            if self._quark_cookie and self._sync_cookie_to_qas:
                ok, msg = self._sync_quark_cookie(force=False)
                if ok:
                    logger.info(f"【{self.plugin_name}】{msg}")
                else:
                    logger.warning(f"【{self.plugin_name}】同步 Cookie 到 QAS 失败: {msg}")
            ok, msg = self._sync_qas_plugins(force=False)
            if ok:
                if msg and "无需" not in msg and "无插件" not in msg:
                    logger.info(f"【{self.plugin_name}】{msg}")
            else:
                logger.warning(f"【{self.plugin_name}】同步 QAS 插件配置失败: {msg}")

        if self._enabled:
            self._ensure_site_shell()
        else:
            self._teardown_site_shell()
        self._ensure_search_stack(config)
        self._ensure_transfer_service()

    def get_state(self) -> bool:
        """插件是否启用。"""
        return bool(self._enabled)

    @staticmethod
    def get_command() -> List[Dict[str, Any]]:
        return [
            {
                "cmd": "/quarktransfer",
                "event": EventType.PluginAction,
                "desc": "夸克转存",
                "category": "插件",
                "data": {"action": "quarktransfer"},
            }
        ]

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
                "summary": "测试 PanSou / quark-auto-save 连通性与 Cookie",
            },
            {
                "path": "/transfer",
                "endpoint": self.api_transfer,
                "methods": ["POST"],
                "auth": "apikey",
                "summary": "手动提交一条夸克分享到 quark-auto-save",
            },
            {
                "path": "/sync_cookie",
                "endpoint": self.api_sync_cookie,
                "methods": ["POST"],
                "auth": "apikey",
                "summary": "将插件内夸克 Cookie 同步到 QAS",
            },
            {
                "path": "/sync_smartstrm",
                "endpoint": self.api_sync_smartstrm,
                "methods": ["POST"],
                "auth": "apikey",
                "summary": "将 SmartStrm 配置同步到 QAS plugins.smartstrm",
            },
            {
                "path": "/sync_auto_unarchive",
                "endpoint": self.api_sync_auto_unarchive,
                "methods": ["POST"],
                "auth": "apikey",
                "summary": "将云解压配置同步到 QAS plugins.auto_unarchive",
            },
            {
                "path": "/pull_cookie",
                "endpoint": self.api_pull_cookie,
                "methods": ["GET", "POST"],
                "auth": "bear",
                "summary": "从 QAS 拉取 Cookie 写入本插件",
            },
            {
                "path": "/page_sync_cookie",
                "endpoint": self.api_page_sync_cookie,
                "methods": ["GET"],
                "auth": "bear",
                "summary": "查看数据页：同步 Cookie 到 QAS",
            },
            {
                "path": "/page_sync_smartstrm",
                "endpoint": self.api_page_sync_smartstrm,
                "methods": ["GET"],
                "auth": "bear",
                "summary": "查看数据页：同步 SmartStrm 到 QAS",
            },
            {
                "path": "/page_sync_auto_unarchive",
                "endpoint": self.api_page_sync_auto_unarchive,
                "methods": ["GET"],
                "auth": "bear",
                "summary": "查看数据页：同步云解压到 QAS",
            },
            {
                "path": "/page_test",
                "endpoint": self.api_page_test,
                "methods": ["GET"],
                "auth": "bear",
                "summary": "查看数据页：连通性测试",
            },
            {
                "path": "/clear_cookie",
                "endpoint": self.api_clear_cookie,
                "methods": ["GET", "POST"],
                "auth": "bear",
                "summary": "清空本插件夸克 Cookie（含备份）",
            },
            {
                "path": "/page_retry_transfer",
                "endpoint": self.api_page_retry_transfer,
                "methods": ["GET"],
                "auth": "bear",
                "summary": "查看数据页：按历史分享链重新转存",
            },
            {
                "path": "/page_paste_transfer",
                "endpoint": self.api_page_paste_transfer,
                "methods": ["GET"],
                "auth": "bear",
                "summary": "查看数据页：粘贴分享链接转存",
            },
            {
                "path": "/clear_history",
                "endpoint": self.api_clear_history,
                "methods": ["GET"],
                "auth": "bear",
                "summary": "清空转存历史",
            },
            {
                "path": "/quark_qr/start",
                "endpoint": self.api_quark_qr_start,
                "methods": ["GET"],
                "auth": "apikey",
                "summary": "获取夸克扫码登录二维码（网页 Cookie，供 QAS 使用）",
            },
            {
                "path": "/quark_qr/poll",
                "endpoint": self.api_quark_qr_poll,
                "methods": ["GET"],
                "auth": "apikey",
                "summary": "轮询夸克扫码状态；成功后写入插件 Cookie 并可选同步 QAS",
            },
            {
                "path": "/quark_qr/page",
                "endpoint": self.api_quark_qr_page,
                "methods": ["GET"],
                "auth": "apikey",
                "summary": "扫码登录页面（打开后用夸克 App 扫一扫）",
            },
        ]

    def stop_service(self) -> None:
        """重载/停止时只清内存站点 id；站点库拆除仅在禁用时由 init_plugin 执行。"""
        self._site_id = None
        logger.debug(f"【{self.plugin_name}】stop_service：已清空内存站点 id，未拆除站点壳")

    def _read_indexer_site_ids(self) -> List[int]:
        """读取系统搜索站点勾选；失败视为全选（空列表）。"""
        try:
            from app.application.configuration import get_configured_system_config
            from app.schemas.types import SystemConfigKey

            raw = get_configured_system_config().get(SystemConfigKey.IndexerSites) or []
            out: List[int] = []
            for item in raw:
                try:
                    out.append(int(item))
                except (TypeError, ValueError):
                    continue
            return out
        except Exception as exc:
            logger.warning(f"【{self.plugin_name}】读取 IndexerSites 失败，按全选处理: {exc}")
            return []

    def _ensure_site_shell(self) -> None:
        """注册 indexer + 确保站点库有记录，缓存 _site_id。"""
        from .site_shell import SITE_DOMAIN, build_indexer_dict, build_site_row

        self._site_id = None
        try:
            from app.sdk.network import SitesHelper

            SitesHelper().add_indexer(SITE_DOMAIN, build_indexer_dict(SITE_NAME))
        except Exception as exc:
            logger.warning(f"【{self.plugin_name}】add_indexer 失败: {exc}")

        try:
            from app.sdk._legacy.site import SiteOper
        except ImportError:
            try:
                from app.db.oper.site import SiteOper  # type: ignore
            except ImportError:
                logger.warning(f"【{self.plugin_name}】无法导入 SiteOper，站点壳未落库")
                return

        try:
            oper = SiteOper()
            existing = oper.get_by_domain(SITE_DOMAIN)
            if existing is None:
                ok, msg = oper.add(**build_site_row(SITE_NAME))
                if not ok:
                    logger.warning(f"【{self.plugin_name}】新增站点失败: {msg}")
                existing = oper.get_by_domain(SITE_DOMAIN)
            else:
                # 复用已有记录，纠正展示名 / url
                try:
                    oper.update(
                        int(existing.id),
                        {"name": SITE_NAME, "url": build_site_row(SITE_NAME)["url"], "is_active": True},
                    )
                    existing = oper.get_by_domain(SITE_DOMAIN) or existing
                except Exception as exc:
                    logger.debug(f"【{self.plugin_name}】刷新站点行失败（可忽略）: {exc}")
            if existing is not None and getattr(existing, "id", None) is not None:
                self._site_id = int(existing.id)
                logger.info(
                    f"【{self.plugin_name}】站点壳就绪 id={self._site_id} domain={SITE_DOMAIN}"
                )
            else:
                logger.warning(f"【{self.plugin_name}】站点壳无 id，搜索将不参与")
        except Exception as exc:
            logger.warning(f"【{self.plugin_name}】站点库操作失败: {exc}")

    def _remove_site_id_from_configs(self, site_id: int) -> None:
        try:
            from app.application.configuration import get_configured_system_config
            from app.schemas.types import SystemConfigKey
        except Exception as exc:
            logger.warning(f"【{self.plugin_name}】清理站点勾选配置失败: {exc}")
            return

        try:
            config = get_configured_system_config()
        except Exception as exc:
            logger.warning(f"【{self.plugin_name}】读取系统配置失败，无法清理站点勾选: {exc}")
            return

        for name in (
            "IndexerSites",
            "MusicIndexerSites",
            "RssSites",
            "MusicRssSites",
        ):
            try:
                key = getattr(SystemConfigKey, name, None)
                if key is None:
                    continue
                selected = list(config.get(key) or [])
                if site_id in selected:
                    config.set(key, [x for x in selected if x != site_id])
            except Exception as exc:
                logger.warning(
                    f"【{self.plugin_name}】清理站点勾选 {name} 失败: {exc}"
                )

    def _teardown_site_shell(self) -> None:
        """停用时删除站点库记录并清理勾选；indexer 无删除 API 则仅不再注册。"""
        from .site_shell import SITE_DOMAIN

        site_id = self._site_id
        self._site_id = None
        try:
            from app.sdk.network import SitesHelper

            helper = SitesHelper()
            remover = getattr(helper, "remove_indexer", None) or getattr(
                helper, "delete_indexer", None
            )
            if callable(remover):
                remover(SITE_DOMAIN)
        except Exception as exc:
            logger.debug(f"【{self.plugin_name}】移除 indexer 配置失败（可忽略）: {exc}")

        try:
            from app.sdk._legacy.site import SiteOper
        except ImportError:
            try:
                from app.db.oper.site import SiteOper  # type: ignore
            except ImportError:
                return
        try:
            oper = SiteOper()
            row = oper.get_by_domain(SITE_DOMAIN)
            if row is not None and getattr(row, "id", None) is not None:
                sid = int(row.id)
                oper.delete(sid)
                self._remove_site_id_from_configs(sid)
                logger.info(f"【{self.plugin_name}】已删除站点壳 id={sid}")
            elif site_id is not None:
                self._remove_site_id_from_configs(int(site_id))
        except Exception as exc:
            logger.warning(f"【{self.plugin_name}】删除站点壳失败: {exc}")

    def _ensure_search_stack(self, config: Optional[dict] = None) -> None:
        """构建多源检索栈：registry + circuit + store + SearchHandler。"""
        from .core.circuit import CircuitBreaker
        from .core.config import parse_search_config
        from .core.storage import PluginStore
        from .handlers.search import SearchHandler
        from .search.pansou.provider import PanSouSource
        from .search.registry import SearchRegistry
        from .search.seedhub.provider import SeedHubSource

        cfg = parse_search_config(config)
        cfg.search_timeout = int(self._search_timeout)
        cfg.pansou_url = str(self._pansou_url or "").rstrip("/")
        cfg.pansou_token = str(self._pansou_token or "")
        cfg.pansou_refresh = bool(self._pansou_refresh)
        self._search_config = cfg
        self._circuit = CircuitBreaker(
            threshold=cfg.circuit_threshold,
            cooldown_seconds=cfg.circuit_cooldown,
        )
        self._plugin_store = PluginStore(self.get_data, self.save_data)
        registry = SearchRegistry()
        registry.register(
            PanSouSource(
                cfg.pansou_url,
                token=cfg.pansou_token,
                timeout=cfg.search_timeout,
                retries=cfg.search_retries,
                refresh=cfg.pansou_refresh,
            )
        )
        registry.register(
            SeedHubSource(
                base_url=cfg.seedhub_base_url,
                timeout=cfg.search_timeout,
                movie_limit=cfg.seedhub_movie_limit,
                link_limit=cfg.seedhub_link_limit,
            )
        )
        self._search_registry = registry
        self._search_handler = SearchHandler(
            registry=registry,
            circuit=self._circuit,
            store=self._plugin_store,
            config=lambda: self._search_config,
            site_id_provider=lambda: self._site_id,
            torrent_builder=self._to_torrent_info,
            enabled_provider=self.get_state,
            site_name=SITE_NAME,
        )

    def _ensure_transfer_service(self) -> None:
        """构建共享 TransferService + 消息直达 handler。"""
        from .handlers.download import TransferService
        from .handlers.message import MessageTransferHandler

        if self._plugin_store is None:
            self._ensure_search_stack()

        client = QuarkAutoSaveClient(
            self._qas_url,
            token=self._qas_token,
            timeout=120,
        )

        class _TrackedTransfer:
            def transfer(_self, req):
                return self._tracked_transfer(req)

        self._transfer_service = TransferService(
            qas_client=client,
            store=self._plugin_store,
            config_getter=self._transfer_config,
            interval_guard=self._interval_guard,
            build_savepath=self._build_savepath_for_request,
        )
        self._message_handler = MessageTransferHandler(_TrackedTransfer())

    def _transfer_config(self) -> dict:
        cfg = {
            "run_now": self._run_now,
            "persist_task": self._persist_task,
            "precheck_share": self._precheck_share,
            "pattern": self._pattern,
            "replace": self._replace,
            "auto_unarchive_enable": self._auto_unarchive_enable,
            "auto_unarchive_auto_clean": self._auto_unarchive_auto_clean,
            "auto_unarchive_auto_clean_zipdir": self._auto_unarchive_auto_clean_zipdir,
            "blacklist_ttl": 86400,
            "snapshot_ttl": 3600,
        }
        search_cfg = getattr(self, "_search_config", None)
        if search_cfg is not None:
            cfg["blacklist_ttl"] = int(getattr(search_cfg, "blacklist_ttl", 86400) or 86400)
            cfg["snapshot_ttl"] = int(getattr(search_cfg, "snapshot_ttl", 3600) or 3600)
        return cfg

    def _interval_guard(self) -> Tuple[bool, str]:
        """全局限速：不足间隔则 sleep，然后放行（保留原 _submit_transfer 行为）。"""
        with self._lock:
            wait = self._global_interval - (time.time() - self._last_submit_at)
            if wait > 0:
                time.sleep(wait)
            self._last_submit_at = time.time()
        return True, ""

    def _build_savepath_for_request(self, req: Any = None) -> str:
        title = str(getattr(req, "title", "") or "").strip() if req is not None else ""
        return self._build_savepath(resource_name=title)

    def _tracked_transfer(self, req: Any):
        """走 TransferService，成功与失败都写入转存历史。"""
        if getattr(self, "_transfer_service", None) is None:
            self._ensure_transfer_service()
        result = self._transfer_service.transfer(req)
        self._record_transfer(
            ok=bool(result.ok),
            title=str(getattr(req, "title", "") or ""),
            shareurl=str(getattr(req, "shareurl", "") or ""),
            savepath=str(getattr(result, "savepath", "") or ""),
            message=str(getattr(result, "message", "") or ""),
        )
        return result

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
        # 分页：网盘源无真实分页，仅第一页返回
        try:
            page_no = int(page or 0)
        except (TypeError, ValueError):
            page_no = 0
        if page_no > 0:
            return []

        if getattr(self, "_search_handler", None) is None:
            self._ensure_search_stack()
        selected_ids = self._read_indexer_site_ids()
        torrents = self._search_handler.search(
            keyword or "",
            site=site if isinstance(site, dict) else None,
            mediainfo=mtype,
            selected_site_ids=selected_ids,
        )
        out: List[TorrentInfo] = [t for t in (torrents or []) if t is not None]
        limit = int(self._max_results or 50)
        if len(out) > limit:
            out = out[:limit]
        logger.info(
            f"【{self.plugin_name}】搜索完成 keyword={keyword!r} 返回 {len(out)} 条"
            f"（订阅增强={'开' if self._subscribe_boost else '关'}）"
        )
        return out

    @staticmethod
    def _normalize_pubdate(raw: Any) -> str:
        """把 PanSou 时间规范成 MoviePilot 可用的本地时间；无效则用当前时间。

        PanSou 常返回 0001-01-01T00:00:00Z 等占位值。空/非法 pubdate 会让
        pub_minutes()=0，宿主按发布时间筛选时把结果整批刷掉，表现为搜索中可见、结束后消失。
        """
        from datetime import datetime

        now = datetime.now()
        text = str(raw or '').strip()
        if not text:
            return now.strftime('%Y-%m-%d %H:%M:%S')

        cleaned = text.replace('T', ' ').replace('Z', '')
        cleaned = cleaned.split('+')[0].split('.')[0].strip()
        parsed = None
        for fmt in ('%Y-%m-%d %H:%M:%S', '%Y-%m-%d', '%Y/%m/%d %H:%M:%S', '%Y/%m/%d'):
            try:
                parsed = datetime.strptime(cleaned, fmt)
                break
            except ValueError:
                continue
        if parsed is None:
            try:
                from dateutil import parser as date_parser
                parsed = date_parser.parse(text)
                if getattr(parsed, 'tzinfo', None) is not None:
                    parsed = parsed.astimezone().replace(tzinfo=None)
            except Exception:
                parsed = None

        if parsed is None or parsed.year < 2000 or parsed.year > now.year + 1:
            return now.strftime('%Y-%m-%d %H:%M:%S')
        return parsed.strftime('%Y-%m-%d %H:%M:%S')

    def _to_torrent_info(self, candidate: Any, mediainfo: Any = None) -> Optional[TorrentInfo]:
        """SearchCandidate → TorrentInfo；保留站点 id 盖章与标题黑词过滤。"""
        title = str(getattr(candidate, "title", "") or "")
        link = str(getattr(candidate, "link", "") or "")
        if not link:
            return None
        black = self._split_words(self._black_words)
        lowered = title.lower()
        if any(w.lower() in lowered for w in black):
            return None
        item = {
            "title": title,
            "link": link,
            "password": getattr(candidate, "password", "") or "",
            "source": getattr(candidate, "source", "") or "",
            "datetime": getattr(candidate, "datetime", "") or "",
            "description": getattr(candidate, "description", "") or "",
        }
        return self._build_torrent_info(item=item, title=title, link=link, mtype=mediainfo)

    def _build_torrent_info(
        self,
        item: Dict[str, Any],
        title: str,
        link: str,
        mtype: Any = None,
    ) -> Optional[TorrentInfo]:
        """
        构造可进入资源搜索/订阅匹配的 TorrentInfo。

        订阅筛选规则常检查做种数、体积、FREE 与画质关键词；网盘结果本身没有这些字段，
        默认做兼容填充，避免订阅搜索命中后被规则整批刷掉。
        """
        pubdate = self._normalize_pubdate(item.get("datetime"))
        desc_parts = [
            str(item.get("source") or ""),
            pubdate,
            "点击下载将转存到夸克",
        ]
        if item.get("password"):
            desc_parts.insert(0, f"提取码:{item['password']}")
        description = " | ".join([p for p in desc_parts if p])
        labels = torrent_result_labels(str(item.get("source") or ""))
        size = 0.0
        seeders = 0
        downloadvolumefactor: Optional[float] = None

        if self._subscribe_boost:
            boost_tokens = self._split_words(self._boost_tags.replace(" ", ","))
            for token in boost_tokens:
                if token not in labels:
                    labels.append(token)
            if boost_tokens:
                description = (
                    f"{description} | {' '.join(boost_tokens)}"
                    if description
                    else " ".join(boost_tokens)
                )
            size = self._estimate_size_bytes(title=title, description=description)
            seeders = int(self._assume_seeders or 50)
            # 网盘转存无下载流量计费，按 FREE 处理，便于命中常见优先级规则
            downloadvolumefactor = 0.0

        try:
            return TorrentInfo(
                site=self._site_id,
                site_name=SITE_NAME,
                site_cookie=None,
                site_ua=None,
                site_proxy=False,
                site_order=0,
                site_downloader=None,
                title=title,
                enclosure=link,
                description=description,
                size=size,
                seeders=seeders,
                peers=0,
                grabs=0,
                pubdate=pubdate,
                page_url=link,
                labels=labels,
                category=self._guess_category(mtype),
                downloadvolumefactor=downloadvolumefactor,
            )
        except (TypeError, ValueError) as exc:
            logger.warning(f"【{self.plugin_name}】构造 TorrentInfo 失败: {exc}")
            return None

    def _estimate_size_bytes(self, title: str, description: str = "") -> float:
        """
        估算体积（字节），使订阅规则按「单集体积」判断时仍落在常见区间。

        过滤规则会用 MetaInfo 解析集数再除总大小；全集包若只填单集大小会被误杀。
        """
        mb = float(self._assume_size_mb or 2048)
        episodes = self._guess_episode_count(title) or self._guess_episode_count(description) or 1
        try:
            try:
                from app.domain.metainfo import MetaInfo  # type: ignore
            except ImportError:
                from app.core.metainfo import MetaInfo  # type: ignore

            meta = MetaInfo(title=title or "", subtitle=description or "")
            parsed = int(getattr(meta, "total_episode", 0) or 0)
            if not parsed:
                ep_list = getattr(meta, "episode_list", None) or []
                parsed = len(ep_list) if ep_list else 0
            if parsed > 0:
                episodes = parsed
        except Exception:
            pass
        return float(max(1, episodes) * mb * 1024 * 1024)

    @staticmethod
    def _guess_episode_count(text: str) -> int:
        """从「全219集 / 1-40集」等标题启发式取集数。"""
        raw = text or ""
        match = re.search(r"全\s*(\d{1,4})\s*集", raw)
        if match:
            return max(1, int(match.group(1)))
        match = re.search(r"(\d{1,3})\s*[-~—－到至]\s*(\d{1,4})\s*集", raw)
        if match:
            start, end = int(match.group(1)), int(match.group(2))
            if end >= start:
                return end - start + 1
        return 0

    async def async_search_torrents(
        self,
        site: dict,
        keyword: str,
        mtype: Any = None,
        page: Optional[int] = 0,
    ) -> List[TorrentInfo]:
        """异步入口：放到线程池，避免阻塞事件循环。"""
        import asyncio

        return await asyncio.to_thread(
            self.search_torrents, site, keyword, mtype, page
        )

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
        media = _pick(context, "media_info") if context is not None else None
        options = _pick(data, "options") if data is not None else None
        enclosure = str(_pick(torrent, "enclosure", default="") or "").strip()
        title = str(_pick(torrent, "title", default="") or "").strip() or "夸克转存"
        site_name = str(_pick(torrent, "site_name", default="") or "").strip()

        link = normalize_quark_url(enclosure)
        is_ours = site_name == SITE_NAME or is_quark_share(link)
        if not is_ours or not is_quark_share(link):
            return

        category, resource_name = self._resolve_transfer_meta(
            media=media,
            torrent=torrent,
            fallback_title=title,
            event_options=options,
        )
        ok, message = self._submit_transfer(
            title=title,
            shareurl=link,
            category=category,
            resource_name=resource_name,
        )
        # 始终取消默认下载器；成功时用 PLUGIN_HANDLED: 前缀，避免主程序误报「任务添加失败」
        _set_field(data, "cancel", True)
        _set_field(data, "source", self.plugin_name)
        _set_field(
            data,
            "reason",
            f"PLUGIN_HANDLED:{message}" if ok else message,
        )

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

    @eventmanager.register(EventType.PluginAction)
    def on_plugin_action(self, event: Event) -> None:
        """远程命令 /quarktransfer：参数为链接（可选 ?pwd=）。"""
        data = event.event_data
        action = str(_pick(data, "action", default="") or "").strip()
        if action != "quarktransfer":
            return
        if not self._is_directed_at_us(data):
            return
        text = self._event_text(data)
        self._handle_direct_transfer_text(text, data, command=True)

    @eventmanager.register(EventType.MessageAction)
    def on_message_action(self, event: Event) -> None:
        """插件定向消息：从正文提取夸克链接并串行转存。"""
        data = event.event_data
        if not self._is_directed_at_us(data):
            return
        text = self._event_text(data)
        self._handle_direct_transfer_text(text, data, command=False)

    @eventmanager.register(EventType.UserMessage)
    def on_user_message(self, event: Event) -> None:
        """未被命令消费的用户文本：默认忽略，需打开「用户消息自动转存」。"""
        if not self.get_state():
            return
        if not getattr(self, "_auto_transfer_user_message", False):
            return
        data = event.event_data
        text = self._event_text(data)
        if not text:
            return
        self._handle_direct_transfer_text(text, data, command=False)

    def _is_directed_at_us(self, data: Any) -> bool:
        pid = str(_pick(data, "plugin_id", default="") or "").strip()
        if not pid:
            return True
        names = {self.__class__.__name__.lower(), "quarkpansearch"}
        return pid.lower() in names

    def _event_text(self, data: Any) -> str:
        for name in ("arg_str", "input_text", "text", "message", "content"):
            value = _pick(data, name, default=None)
            if value:
                return str(value)
        return ""

    def _handle_direct_transfer_text(
        self,
        text: str,
        event_data: Any = None,
        *,
        command: bool = False,
    ) -> None:
        if not self.get_state():
            if command:
                self._reply_direct("插件未启用", event_data)
            return
        if not str(self._qas_url or "").strip():
            from .handlers.message import should_reply_qas_unconfigured

            if should_reply_qas_unconfigured(command, text or ""):
                self._reply_direct("未配置 QAS 地址", event_data)
            return
        if getattr(self, "_message_handler", None) is None:
            self._ensure_transfer_service()
        results = self._message_handler.handle_text(text or "")
        if not results:
            if command:
                self._reply_direct("未找到夸克分享链接", event_data)
            return
        lines: List[str] = []
        ok_any = False
        for result in results:
            ok_any = ok_any or bool(result.ok)
            mark = "成功" if result.ok else "失败"
            lines.append(f"{mark}: {result.message}")
        title = (
            f"{self.plugin_name} 转存已提交" if ok_any else f"{self.plugin_name} 转存失败"
        )
        self._reply_direct(title, event_data, body="\n".join(lines))

    def _reply_direct(self, title: str, event_data: Any = None, body: str = "") -> None:
        try:
            self.post_message(
                title=title,
                text=body or title,
                channel=_pick(event_data, "channel"),
                userid=_pick(event_data, "user", "userid"),
                source=_pick(event_data, "source"),
            )
        except Exception:
            try:
                self.post_message(title=title, text=body or title)
            except Exception:
                pass

    def _submit_transfer(
        self,
        title: str,
        shareurl: str,
        category: str = "",
        resource_name: str = "",
    ) -> Tuple[bool, str]:
        """带全局限速地提交转存（委托 TransferService，成功失败均记历史）。"""
        from .handlers.download import TransferRequest

        savepath = self._build_savepath(
            category=category,
            resource_name=resource_name or title,
        )
        taskname = self._safe_taskname(resource_name or title)
        logger.info(
            f"【{self.plugin_name}】QAS提交准备 "
            f"v={self.plugin_version} meta={self._path_with_meta} "
            f"task={taskname!r} savepath={savepath!r} "
            f"category={category!r} name={resource_name!r}"
        )
        result = self._tracked_transfer(
            TransferRequest(
                shareurl=shareurl,
                title=title,
                savepath=savepath,
            )
        )
        return bool(result.ok), str(result.message or "")

    # ----------------------------------------------------------------- API

    def api_test(self) -> Dict[str, Any]:
        """测试 PanSou / QAS 连通性，并可选校验夸克 Cookie。"""
        pansou_ok = False
        pansou_msg = ""
        try:
            import requests as _requests

            health_url = f"{self._pansou_url.rstrip('/')}/api/search"
            headers = {"Accept": "application/json"}
            if self._pansou_token:
                headers["Authorization"] = f"Bearer {self._pansou_token}"
            probe = _requests.get(
                health_url,
                params={"kw": "测试", "cloud_types": "quark", "res": "merge"},
                headers=headers,
                timeout=min(10, self._search_timeout),
            )
            if probe.status_code >= 400:
                pansou_msg = f"HTTP {probe.status_code}"
            else:
                client = PanSouClient(
                    self._pansou_url,
                    token=self._pansou_token,
                    timeout=self._search_timeout,
                )
                sample = client.search("测试")
                pansou_ok = True
                pansou_msg = (
                    f"可达，样例返回 {len(sample)} 条（关键词=测试；"
                    "官方盘搜不需要夸克 Cookie）"
                )
        except Exception as exc:
            pansou_msg = str(exc)

        qas = QuarkAutoSaveClient(self._qas_url, token=self._qas_token)
        qas_ok, qas_msg = qas.health()
        cookie_ok = False
        cookie_msg = "未配置夸克 Cookie"
        if self._quark_cookie:
            cookie_ok, cookie_msg = qas.test_cookie(self._quark_cookie)
        elif qas_ok:
            cookie_ok, cookie_msg = qas.test_cookie()
            if cookie_ok:
                cookie_msg = f"使用 QAS 已有 Cookie 测试通过：{cookie_msg}"
        strm_ok = True
        strm_msg = "未配置 SmartStrm（可选）"
        if self._smartstrm_webhook:
            strm_ok, strm_msg = QuarkAutoSaveClient.probe_smartstrm(self._smartstrm_webhook)
            if strm_ok and self._smartstrm_task:
                strm_msg = f"{strm_msg}；任务={self._smartstrm_task}"
        # 读 QAS 侧云解压实际配置，便于对照
        unzip_ok = True
        unzip_msg = (
            f"本插件转存={'开' if self._auto_unarchive_enable else '关'}；"
            f"插件全局开关={'开' if self._auto_unarchive_global else '关'}；"
            f"并发={self._auto_unarchive_max_concurrent}"
        )
        if qas_ok:
            try:
                ok_cfg, _, data = qas.get_config()
                if ok_cfg:
                    plugins = data.get("plugins") if isinstance(data.get("plugins"), dict) else {}
                    remote = (
                        plugins.get("auto_unarchive")
                        if isinstance(plugins.get("auto_unarchive"), dict)
                        else {}
                    )
                    remote_global = bool(remote.get("global_enable"))
                    unzip_msg = (
                        f"{unzip_msg}；QAS全局={'开' if remote_global else '关'}"
                    )
                    if bool(self._auto_unarchive_global) != remote_global:
                        unzip_ok = False
                        unzip_msg += "（与插件不一致）"
            except Exception as exc:
                unzip_ok = False
                unzip_msg = f"{unzip_msg}；读取QAS失败: {exc}"

        cookie_required = True
        if not self._quark_cookie and not cookie_ok:
            cookie_ok = False
            cookie_msg = cookie_msg or "未配置夸克 Cookie（转存必需）"
        success = (
            pansou_ok
            and qas_ok
            and cookie_ok
            and (strm_ok if self._smartstrm_webhook else True)
            and unzip_ok
        )
        return {
            "success": success,
            "message": "全部正常" if success else "存在不可用依赖",
            "pansou": {"ok": pansou_ok, "message": pansou_msg, "url": self._pansou_url},
            "qas": {"ok": qas_ok, "message": qas_msg, "url": self._qas_url},
            "cookie": {
                "ok": cookie_ok,
                "message": cookie_msg,
                "configured": bool(self._quark_cookie),
                "accounts": len(QuarkAutoSaveClient.normalize_cookies(self._quark_cookie)),
                "required": cookie_required,
            },
            "smartstrm": {
                "ok": strm_ok,
                "message": strm_msg,
                "webhook": self._smartstrm_webhook,
                "task": self._smartstrm_task,
                "path_replace": self._smartstrm_path_replace,
            },
            "auto_unarchive": {
                "ok": unzip_ok,
                "message": unzip_msg,
                "enable": self._auto_unarchive_enable,
                "global_enable": self._auto_unarchive_global,
                "max_concurrent": self._auto_unarchive_max_concurrent,
            },
            "savepath": self._savepath,
        }

    def api_sync_cookie(self) -> Dict[str, Any]:
        """手动把插件 Cookie 推到 QAS。"""
        if not self.get_state():
            return {"success": False, "message": "插件未启用"}
        ok, message = self._sync_quark_cookie(force=True)
        return {"success": ok, "message": message}

    def api_sync_smartstrm(self) -> Dict[str, Any]:
        """手动把 SmartStrm 配置推到 QAS plugins.smartstrm。"""
        if not self.get_state():
            return {"success": False, "message": "插件未启用"}
        ok, message = self._sync_smartstrm_to_qas_config(force=True)
        return {"success": ok, "message": message}

    def api_sync_auto_unarchive(self) -> Dict[str, Any]:
        """手动把云解压配置推到 QAS plugins.auto_unarchive。"""
        if not self.get_state():
            return {"success": False, "message": "插件未启用"}
        ok, message = self._sync_auto_unarchive_to_qas_config(force=True)
        return {"success": ok, "message": message}

    def api_pull_cookie(self) -> Dict[str, Any]:
        """从 QAS 拉取 Cookie 写入本插件（查看数据页 / 手动修复）。"""
        ok, message = self._pull_cookie_from_qas(persist=True)
        return {
            "success": ok,
            "message": message,
            "data": {
                "preview": self._cookie_preview(self._quark_cookie),
                "accounts": len(QuarkAutoSaveClient.normalize_cookies(self._quark_cookie)),
            },
        }

    def api_page_sync_cookie(self) -> Dict[str, Any]:
        """查看数据页按钮：同步 Cookie 到 QAS。"""
        ok, message = self._sync_quark_cookie(force=True)
        return {"success": ok, "message": message or "", "data": {"ok": ok}}

    def api_page_sync_smartstrm(self) -> Dict[str, Any]:
        """查看数据页按钮：同步 SmartStrm 到 QAS。"""
        ok, message = self._sync_smartstrm_to_qas_config(force=True)
        return {"success": ok, "message": message or "", "data": {"ok": ok}}

    def api_page_sync_auto_unarchive(self) -> Dict[str, Any]:
        """查看数据页按钮：同步云解压到 QAS。"""
        ok, message = self._sync_auto_unarchive_to_qas_config(force=True)
        return {"success": ok, "message": message or "", "data": {"ok": ok}}

    def api_page_test(self) -> Dict[str, Any]:
        """查看数据页按钮：连通性测试。"""
        result = self.api_test()
        ok = bool(result.get("success"))
        parts = [
            f"PanSou: {result.get('pansou', {}).get('message')}",
            f"QAS: {result.get('qas', {}).get('message')}",
            f"Cookie: {result.get('cookie', {}).get('message')}",
            f"SmartStrm: {result.get('smartstrm', {}).get('message')}",
            f"云解压: {result.get('auto_unarchive', {}).get('message')}",
        ]
        message = str(result.get("message") or ("通过" if ok else "失败"))
        message = f"{message}｜" + "｜".join(parts)
        return {"success": ok, "message": message, "data": result}

    def api_clear_cookie(self) -> Dict[str, Any]:
        """手动清空本插件 Cookie。"""
        msg = self._clear_quark_cookie(persist=True, reset_flag=True)
        return {"success": True, "message": msg, "data": {"ok": True}}

    def api_page_retry_transfer(
        self,
        shareurl: str = "",
        title: str = "",
        savepath: str = "",
    ) -> Dict[str, Any]:
        """查看数据页：按历史分享链重试转存。"""
        link = normalize_quark_url(shareurl)
        if not is_quark_share(link):
            return {"success": False, "message": "无效的夸克分享链接", "data": {"ok": False}}
        name = (title or "重试转存").strip()
        category = ""
        # 若历史里带完整 savepath，尽量从根目录后拆分类
        root = (self._savepath or "/MoviePilot").rstrip("/")
        sp = (savepath or "").strip()
        if sp.startswith(root + "/") and self._path_with_meta:
            rest = sp[len(root) + 1 :].strip("/")
            parts = [x for x in rest.split("/") if x]
            if len(parts) >= 2:
                category = "/".join(parts[:-1])
                name = parts[-1]
            elif parts:
                name = parts[0]
        ok, message = self._submit_transfer(
            title=title or name,
            shareurl=link,
            category=category,
            resource_name=name,
        )
        return {"success": ok, "message": message or "", "data": {"ok": ok}}

    def api_page_paste_transfer(
        self,
        shareurl: str = "",
        password: str = "",
        title: str = "",
    ) -> Dict[str, Any]:
        """查看数据页：粘贴分享链接 + 提取码转存。"""
        from .handlers.message import run_paste_transfer

        class _Tracked:
            def transfer(_self, req):
                return self._tracked_transfer(req)

        result = run_paste_transfer(
            _Tracked(),
            shareurl,
            password=password,
            title=title or "粘贴转存",
        )
        return {
            "success": bool(result.ok),
            "message": result.message or "",
            "data": {"ok": bool(result.ok)},
        }

    def api_clear_history(self) -> Dict[str, Any]:
        """清空转存历史。"""
        try:
            self.save_data("transfer_history", [])
            return {"success": True, "message": "已清空转存历史", "data": {"count": 0}}
        except Exception as exc:
            return {"success": False, "message": str(exc), "data": None}

    def api_quark_qr_start(self) -> Dict[str, Any]:
        """开始扫码会话，返回二维码 URL / 图片。"""
        try:
            data = qr_manager.start()
            return {"success": True, "message": "请用夸克 App 扫码", **data}
        except Exception as exc:
            return {"success": False, "message": str(exc)}

    def api_quark_qr_poll(self, session_id: str = "") -> Dict[str, Any]:
        """轮询扫码；成功则保存 Cookie 并同步 QAS。"""
        result = qr_manager.poll(session_id)
        status = str(result.get("status") or "")
        if status != "authorized":
            return {
                "success": status == "waiting",
                "message": result.get("message") or status,
                "status": status,
            }
        cookie = str(result.get("cookie") or "").strip() or qr_manager.take_cookie(session_id)
        # 无论 cookie 从哪来，结束会话，避免重复落库
        qr_manager.take_cookie(session_id)
        if not cookie:
            return {"success": False, "message": "未拿到 Cookie", "status": "error"}
        apply_msg = self._apply_quark_cookie(cookie, sync=True)
        return {
            "success": True,
            "message": apply_msg,
            "status": "authorized",
            "cookie_preview": self._cookie_preview(cookie),
        }

    def api_quark_qr_page(self) -> Any:
        """返回可嵌入配置页的扫码 HTML（点按钮出码 → 扫码写 Cookie）。"""
        from fastapi.responses import HTMLResponse

        html = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>夸克盘搜 · 扫码登录</title>
  <style>
    :root{--btn:#1976d2;--btn-h:#1565c0;--bd:#e0e0e0;--ok:#2e7d32;--err:#c62828;--wait:#1565c0;--muted:#666}
    *{box-sizing:border-box}
    body{margin:0;padding:12px 14px 16px;font-family:system-ui,-apple-system,sans-serif;background:transparent;color:#222}
    .box{border:1px solid var(--bd);border-radius:10px;background:#fff;padding:14px;text-align:center}
    .tip{margin:0 0 12px;color:var(--muted);font-size:13px;line-height:1.55}
    #start{display:inline-flex;align-items:center;gap:8px;padding:10px 18px;border:0;border-radius:8px;
      background:var(--btn);color:#fff;font-size:14px;font-weight:600;cursor:pointer}
    #start:hover{background:var(--btn-h)}
    #start:disabled{opacity:.65;cursor:default}
    #start svg{width:18px;height:18px;fill:currentColor}
    #panel{display:none;margin-top:14px}
    #qr{width:240px;height:240px;margin:0 auto;border:1px solid var(--bd);border-radius:10px;
      object-fit:contain;background:#fff;display:block}
    #status{margin:10px 0 0;font-size:13px;line-height:1.5;min-height:1.5em}
    .ok{color:var(--ok)}.err{color:var(--err)}.wait{color:var(--wait)}
    #again{display:none;margin-top:10px;padding:7px 14px;border:1px solid var(--bd);border-radius:8px;
      background:#fafafa;color:#333;cursor:pointer;font-size:13px}
  </style>
</head>
<body>
  <div class="box">
    <p class="tip">使用夸克网盘网页登录扫码。请用 <b>夸克 App</b> 扫一扫（系统相机/微信无效）。<br/>扫码成功后 Cookie 自动写入本插件并同步 QAS（供转存，不是 TV Token）。</p>
    <button id="start" type="button">
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 3h8v8H3V3zm2 2v4h4V5H5zm8-2h8v8h-8V3zm2 2v4h4V5h-4zM3 13h8v8H3v-8zm2 2v4h4v-4H5zm13-2h-3v2h2v2h-2v2h2v-2h2v-2h2v-2h-3zm0 6h2v2h-2v-2z"/></svg>
      获取登录二维码
    </button>
    <div id="panel">
      <img id="qr" alt="登录二维码" />
      <p id="status" class="wait"></p>
      <button id="again" type="button">刷新二维码</button>
    </div>
  </div>
  <script>
    const qs = new URLSearchParams(location.search);
    const key = qs.get('apikey') || qs.get('token') || '';
    const authQ = key ? ('?apikey=' + encodeURIComponent(key)) : '';
    let sessionId = '';
    let timer = null;
    const startBtn = document.getElementById('start');
    const againBtn = document.getElementById('again');
    const panel = document.getElementById('panel');
    const statusEl = document.getElementById('status');
    const qrEl = document.getElementById('qr');
    const fetchOpts = { credentials: 'include', headers: { 'Accept': 'application/json' } };
    function setStatus(cls, text) {
      statusEl.className = cls;
      statusEl.textContent = text || '';
    }
    async function start() {
      startBtn.disabled = true;
      againBtn.style.display = 'none';
      panel.style.display = 'block';
      qrEl.removeAttribute('src');
      setStatus('wait', '正在获取二维码…');
      clearInterval(timer);
      try {
        const r = await fetch('../quark_qr/start' + authQ, fetchOpts);
        const j = await r.json();
        if (!j.success) {
          setStatus('err', j.message || '获取失败');
          startBtn.disabled = false;
          againBtn.style.display = 'inline-block';
          return;
        }
        sessionId = j.session_id;
        if (j.qr_image) {
          qrEl.src = j.qr_image;
          setStatus('wait', j.hint || '请用夸克 App 扫码…');
        } else {
          setStatus('err', '服务器未生成二维码图片（请安装 Python 包 qrcode）。为安全起见已禁用第三方图床。');
          startBtn.disabled = false;
          againBtn.style.display = 'inline-block';
          return;
        }
        againBtn.style.display = 'inline-block';
        startBtn.disabled = false;
        timer = setInterval(poll, 2000);
      } catch (e) {
        setStatus('err', String(e && e.message || e));
        startBtn.disabled = false;
        againBtn.style.display = 'inline-block';
      }
    }
    async function poll() {
      if (!sessionId) return;
      try {
        const sep = authQ ? '&' : '?';
        const r = await fetch('../quark_qr/poll' + authQ + sep + 'session_id=' + encodeURIComponent(sessionId), fetchOpts);
        const j = await r.json();
        if (j.status === 'waiting') {
          setStatus('wait', j.message || '等待扫码确认…');
          return;
        }
        clearInterval(timer);
        if (j.status === 'authorized' && j.success) {
          const preview = j.cookie_preview || '';
          setStatus('ok', (j.message || '登录成功') + (preview ? ('｜' + preview) : '') + '。请刷新或重新打开本插件配置页查看 Cookie。');
          try {
            window.parent.postMessage({
              source: 'quarkpansearch',
              type: 'cookie_saved',
              preview: preview,
              message: j.message || ''
            }, '*');
          } catch (e) {}
          return;
        }
        setStatus('err', j.message || '失败，请刷新二维码');
      } catch (e) {
        clearInterval(timer);
        setStatus('err', String(e && e.message || e));
      }
    }
    startBtn.onclick = start;
    againBtn.onclick = start;
  </script>
</body>
</html>"""
        return HTMLResponse(content=html)

    def api_transfer(
        self,
        shareurl: str,
        title: str = "",
        category: str = "",
        resource_name: str = "",
    ) -> Dict[str, Any]:
        """手动转存接口，便于调试。"""
        if not self.get_state():
            return {"success": False, "message": "插件未启用"}
        link = normalize_quark_url(shareurl)
        if not is_quark_share(link):
            return {"success": False, "message": "不是有效的夸克分享链接"}
        name = (resource_name or title or "手动转存").strip()
        ok, message = self._submit_transfer(
            title=title or name,
            shareurl=link,
            category=category,
            resource_name=name,
        )
        return {
            "success": ok,
            "message": message,
            "shareurl": link,
            "savepath": self._build_savepath(category=category, resource_name=name),
        }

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
                                        "component": "VSwitch",
                                        "props": {
                                            "model": "precheck_share",
                                            "label": "转存前预检分享",
                                            "hint": "先调 QAS /get_share_detail，失效链接直接失败不跑整轮转存",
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
                                        "component": "VSwitch",
                                        "props": {
                                            "model": "auto_transfer_user_message",
                                            "label": "用户消息自动转存",
                                            "hint": "默认关。仅命令 /quarktransfer 与定向消息会转存；打开后未定向的用户消息里的夸克链接也会转存",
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
                                            "model": "subscribe_boost",
                                            "label": "订阅兼容增强",
                                            "hint": "补齐做种/体积/FREE/画质标签，避免订阅筛选规则刷掉网盘结果",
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
                                            "model": "boost_tags",
                                            "label": "订阅兼容标签",
                                            "hint": "写入副标题与标签，默认 WEB-DL 1080p",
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
                                            "model": "assume_size_mb",
                                            "label": "估算单集体积(MB)",
                                            "type": "number",
                                            "hint": "网盘无真实体积时用于过订阅大小规则，默认 2048",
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
                                        "component": "VTextField",
                                        "props": {
                                            "model": "max_results",
                                            "label": "最多返回条数",
                                            "type": "number",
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
                                            "model": "assume_seeders",
                                            "label": "估算做种数",
                                            "type": "number",
                                            "hint": "网盘无做种时用于过订阅规则，默认 50",
                                        },
                                    }
                                ],
                            },
                        ],
                    },
                    *self._search_source_form_rows(),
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
                                "props": {"cols": 12},
                                "content": [
                                    {
                                        "component": "VAlert",
                                        "props": {
                                            "type": "info",
                                            "variant": "tonal",
                                            "text": (
                                                "点下方「获取登录二维码」→ 用夸克 App 扫码 → Cookie 自动写入并同步 QAS。"
                                                "拿到的是网页 Cookie（供转存），不是 SmartStrm「夸克网盘TV」Token。"
                                                "也可在下方文本框手动粘贴。"
                                            ),
                                        },
                                    }
                                ],
                            }
                        ],
                    },
                    *self._cookie_qr_form_rows(),
                    {
                        "component": "VRow",
                        "content": [
                            {
                                "component": "VCol",
                                "props": {"cols": 12},
                                "content": [
                                    {
                                        "component": "VTextarea",
                                        "props": {
                                            "model": "quark_cookie",
                                            "label": "夸克 Cookie（扫码自动填 / 可手贴）",
                                            "hint": (
                                                "扫码成功后会自动写入；重新打开配置可见。"
                                                "也可浏览器登录 pan.quark.cn 后粘贴；多账号换行分隔（第一行用于转存）。"
                                            ),
                                            "rows": 3,
                                            "auto-grow": True,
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
                                "props": {"cols": 12, "md": 6},
                                "content": [
                                    {
                                        "component": "VSwitch",
                                        "props": {
                                            "model": "sync_cookie_to_qas",
                                            "label": "保存时同步 Cookie 到 QAS",
                                            "hint": "调用 QAS /update 只更新 cookie，不动任务列表",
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
                                            "model": "clear_quark_cookie",
                                            "label": "保存时清空 Cookie",
                                            "hint": "开一次并保存即清空，含备份",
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
                                                "SmartStrm（方案 A）：本插件只把配置写入 QAS 的 smartstrm 插件；"
                                                "转存成功后由 QAS 触发 STRM，不会在本插件里直接调 Webhook。"
                                                "请保证 SmartStrm 任务扫描路径覆盖下方转存根目录。"
                                            ),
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
                                "props": {"cols": 12, "md": 8},
                                "content": [
                                    {
                                        "component": "VTextField",
                                        "props": {
                                            "model": "smartstrm_webhook",
                                            "label": "SmartStrm Webhook",
                                            "placeholder": "http://smartstrm:8024/webhook/xxxx",
                                            "hint": "SmartStrm 系统设置 → Webhook",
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
                                            "model": "sync_smartstrm_to_qas",
                                            "label": "保存时同步到 QAS",
                                            "hint": "写入 plugins.smartstrm",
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
                                            "model": "smartstrm_task",
                                            "label": "SmartStrm 任务名",
                                            "placeholder": "tv,movie",
                                            "hint": "对应 SmartStrm 里已建任务，多个逗号分隔",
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
                                            "model": "smartstrm_path_replace",
                                            "label": "路径映射(可选)",
                                            "placeholder": "/quark:/",
                                            "hint": "OpenList 挂夸克时填 /挂载路径:/夸克根；夸克驱动可留空",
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
                                        "component": "VAlert",
                                        "props": {
                                            "type": "info",
                                            "variant": "tonal",
                                            "text": (
                                                "云解压（QAS auto_unarchive）：分享若是 zip/rar/7z，"
                                                "转存后由 QAS 自动云解压到保存目录（需夸克 SVIP）。"
                                                "默认只作用于本插件提交的任务；打开「全局」才会影响 QAS 里其它任务。"
                                            ),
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
                                "props": {"cols": 12, "md": 3},
                                "content": [
                                    {
                                        "component": "VSwitch",
                                        "props": {
                                            "model": "auto_unarchive_enable",
                                            "label": "转存后自动解压",
                                            "hint": "写入任务 addition",
                                        },
                                    }
                                ],
                            },
                            {
                                "component": "VCol",
                                "props": {"cols": 12, "md": 3},
                                "content": [
                                    {
                                        "component": "VSwitch",
                                        "props": {
                                            "model": "auto_unarchive_auto_clean",
                                            "label": "解压后删压缩包",
                                            "hint": "auto_clean",
                                        },
                                    }
                                ],
                            },
                            {
                                "component": "VCol",
                                "props": {"cols": 12, "md": 3},
                                "content": [
                                    {
                                        "component": "VSwitch",
                                        "props": {
                                            "model": "auto_unarchive_auto_clean_zipdir",
                                            "label": "清理解压占位目录",
                                            "hint": "一次性任务建议开",
                                        },
                                    }
                                ],
                            },
                            {
                                "component": "VCol",
                                "props": {"cols": 12, "md": 3},
                                "content": [
                                    {
                                        "component": "VSwitch",
                                        "props": {
                                            "model": "sync_auto_unarchive_to_qas",
                                            "label": "保存时同步到 QAS",
                                            "hint": "写入 plugins.auto_unarchive",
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
                                            "model": "auto_unarchive_global",
                                            "label": "QAS 全局云解压",
                                            "hint": "影响全部 QAS 任务",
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
                                            "model": "auto_unarchive_max_concurrent",
                                            "label": "解压并发数",
                                            "type": "number",
                                            "hint": "1-10，默认 3",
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
                                            "label": "夸克转存根目录",
                                            "placeholder": "/MoviePilot",
                                            "hint": "实际路径为 根目录/分类/资源名（可下方关闭）",
                                        },
                                    }
                                ],
                            },
                            {
                                "component": "VCol",
                                "props": {"cols": 12, "md": 6},
                                "content": [
                                    {
                                        "component": "VSwitch",
                                        "props": {
                                            "model": "path_with_meta",
                                            "label": "目录含分类与片名",
                                            "hint": "例：/MoviePilot/电视剧/斗破苍穹",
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
                                                "使用方式：1) 填夸克 Cookie 并同步到 QAS；"
                                                "2) 填 SmartStrm Webhook/任务名并同步到 QAS smartstrm（转存成功后由 QAS 生成 STRM）；"
                                                "3) 分享是压缩包时开启「转存后自动解压」（需 SVIP），保存时同步到 QAS；"
                                                "4) 官方 PanSou 只搜链接，一般不需要 Cookie；"
                                                "5) 建议开启「订阅兼容增强」。测试："
                                                "/api/v1/plugin/quarkpansearch/test"
                                            ),
                                        },
                                    }
                                ],
                            }
                        ],
                    },
                ],
            }
        ], self._form_model()

    def get_page(self) -> List[dict]:
        """查看数据：运行状态、Cookie、操作按钮、最近转存。"""
        cookie_n = len(QuarkAutoSaveClient.normalize_cookies(self._quark_cookie))
        cookie_preview = self._cookie_preview(self._quark_cookie) if self._quark_cookie else "未配置"
        status = "已启用" if self._enabled else "未启用"
        page: List[dict] = [
            {
                "component": "VAlert",
                "props": {
                    "type": "success" if self._enabled else "warning",
                    "variant": "tonal",
                    "text": (
                        f"{status}｜v{self.plugin_version}｜"
                        f"PanSou: {self._pansou_url}｜QAS: {self._qas_url}｜"
                        f"转存根目录: {self._savepath}"
                    ),
                },
            },
            {
                "component": "VRow",
                "content": [
                    {
                        "component": "VCol",
                        "props": {"cols": 12, "md": 6},
                        "content": [
                            {
                                "component": "VCard",
                                "props": {"variant": "tonal", "class": "pa-3"},
                                "content": [
                                    {
                                        "component": "div",
                                        "props": {"class": "text-subtitle-1 mb-1"},
                                        "text": "夸克 Cookie",
                                    },
                                    {
                                        "component": "div",
                                        "props": {"class": "text-body-2"},
                                        "text": (
                                            f"账号数: {cookie_n or 0}｜"
                                            f"预览: {cookie_preview}｜"
                                            f"同步QAS: {'开' if self._sync_cookie_to_qas else '关'}"
                                        ),
                                    },
                                    {
                                        "component": "div",
                                        "props": {"class": "text-caption text-medium-emphasis mt-1"},
                                        "text": "若此处为空但 QAS 已有 Cookie，点「从 QAS 拉取」。扫码请回配置页。",
                                    },
                                ],
                            }
                        ],
                    },
                    {
                        "component": "VCol",
                        "props": {"cols": 12, "md": 6},
                        "content": [
                            {
                                "component": "VCard",
                                "props": {"variant": "tonal", "class": "pa-3"},
                                "content": [
                                    {
                                        "component": "div",
                                        "props": {"class": "text-subtitle-1 mb-1"},
                                        "text": "SmartStrm / 云解压 / 转存",
                                    },
                                    {
                                        "component": "div",
                                        "props": {"class": "text-body-2"},
                                        "text": (
                                            f"任务: {self._smartstrm_task or '未配置'}｜"
                                            f"同步SmartStrm: {'开' if self._sync_smartstrm_to_qas else '关'}｜"
                                            f"云解压: {'开' if self._auto_unarchive_enable else '关'}"
                                            f"（全局{'开' if self._auto_unarchive_global else '关'}）｜"
                                            f"立即执行: {'开' if self._run_now else '关'}｜"
                                            f"预检: {'开' if self._precheck_share else '关'}｜"
                                            f"分类路径: {'开' if self._path_with_meta else '关'}"
                                        ),
                                    },
                                ],
                            }
                        ],
                    },
                ],
            },
            {
                "component": "VRow",
                "props": {"class": "mt-1"},
                "content": [
                    {
                        "component": "VCol",
                        "props": {"cols": 12},
                        "content": [
                            {
                                "component": "div",
                                "props": {"class": "d-flex flex-wrap ga-2"},
                                "content": [
                                    {
                                        "component": "VBtn",
                                        "props": {
                                            "color": "primary",
                                            "variant": "elevated",
                                            "class": "ma-1",
                                        },
                                        "content": [
                                            {
                                                "component": "span",
                                                "text": "从 QAS 拉取 Cookie",
                                            }
                                        ],
                                        "events": {
                                            "click": {
                                                "api": "plugin/quarkpansearch/pull_cookie",
                                                "method": "get",
                                            }
                                        },
                                    },
                                    {
                                        "component": "VBtn",
                                        "props": {
                                            "color": "secondary",
                                            "variant": "tonal",
                                            "class": "ma-1",
                                        },
                                        "content": [
                                            {
                                                "component": "span",
                                                "text": "同步 Cookie 到 QAS",
                                            }
                                        ],
                                        "events": {
                                            "click": {
                                                "api": "plugin/quarkpansearch/page_sync_cookie",
                                                "method": "get",
                                            }
                                        },
                                    },
                                    {
                                        "component": "VBtn",
                                        "props": {
                                            "color": "secondary",
                                            "variant": "tonal",
                                            "class": "ma-1",
                                        },
                                        "content": [
                                            {
                                                "component": "span",
                                                "text": "同步 SmartStrm 到 QAS",
                                            }
                                        ],
                                        "events": {
                                            "click": {
                                                "api": "plugin/quarkpansearch/page_sync_smartstrm",
                                                "method": "get",
                                            }
                                        },
                                    },
                                    {
                                        "component": "VBtn",
                                        "props": {
                                            "color": "secondary",
                                            "variant": "tonal",
                                            "class": "ma-1",
                                        },
                                        "content": [
                                            {
                                                "component": "span",
                                                "text": "同步云解压到 QAS",
                                            }
                                        ],
                                        "events": {
                                            "click": {
                                                "api": "plugin/quarkpansearch/page_sync_auto_unarchive",
                                                "method": "get",
                                            }
                                        },
                                    },
                                    {
                                        "component": "VBtn",
                                        "props": {
                                            "color": "info",
                                            "variant": "tonal",
                                            "class": "ma-1",
                                        },
                                        "content": [
                                            {
                                                "component": "span",
                                                "text": "连通性测试",
                                            }
                                        ],
                                        "events": {
                                            "click": {
                                                "api": "plugin/quarkpansearch/page_test",
                                                "method": "get",
                                            }
                                        },
                                    },
                                    {
                                        "component": "VBtn",
                                        "props": {
                                            "color": "error",
                                            "variant": "outlined",
                                            "class": "ma-1",
                                        },
                                        "content": [
                                            {
                                                "component": "span",
                                                "text": "清空转存历史",
                                            }
                                        ],
                                        "events": {
                                            "click": {
                                                "api": "plugin/quarkpansearch/clear_history",
                                                "method": "get",
                                            }
                                        },
                                    },
                                ],
                            }
                        ],
                    }
                ],
            },
        ]
        page.extend(self._paste_transfer_page_rows())
        page.extend(self._source_status_page_rows())
        page.extend(self._blacklist_page_rows())
        page.extend(self._history_page_rows())
        return page

    # -------------------------------------------------------------- helpers

    def _search_source_form_rows(self) -> List[dict]:
        """配置页「搜索源」分区：多源、熔断、PanSou / SeedHub。"""
        return [
            {
                "component": "VRow",
                "content": [
                    {
                        "component": "VCol",
                        "props": {"cols": 12},
                        "content": [
                            {
                                "component": "div",
                                "props": {"class": "text-subtitle-1 mt-2"},
                                "text": "搜索源",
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
                        "props": {"cols": 12, "md": 6},
                        "content": [
                            {
                                "component": "VSelect",
                                "props": {
                                    "model": "enabled_sources",
                                    "label": "启用搜索源",
                                    "items": [
                                        {"title": "PanSou", "value": "pansou"},
                                        {"title": "SeedHub", "value": "seedhub"},
                                    ],
                                    "multiple": True,
                                    "chips": True,
                                    "closable-chips": True,
                                    "hint": "未勾选的源不参与检索",
                                },
                            }
                        ],
                    },
                    {
                        "component": "VCol",
                        "props": {"cols": 12, "md": 3},
                        "content": [
                            {
                                "component": "VTextField",
                                "props": {
                                    "model": "search_concurrency",
                                    "label": "搜索并发",
                                    "type": "number",
                                    "hint": "默认 2",
                                },
                            }
                        ],
                    },
                    {
                        "component": "VCol",
                        "props": {"cols": 12, "md": 3},
                        "content": [
                            {
                                "component": "VTextField",
                                "props": {
                                    "model": "search_retries",
                                    "label": "搜索重试",
                                    "type": "number",
                                    "hint": "默认 1",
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
                        "props": {"cols": 12, "md": 3},
                        "content": [
                            {
                                "component": "VTextField",
                                "props": {
                                    "model": "search_timeout",
                                    "label": "搜索超时(秒)",
                                    "type": "number",
                                    "hint": "单源超时，默认 20",
                                },
                            }
                        ],
                    },
                    {
                        "component": "VCol",
                        "props": {"cols": 12, "md": 3},
                        "content": [
                            {
                                "component": "VTextField",
                                "props": {
                                    "model": "circuit_threshold",
                                    "label": "熔断失败次数",
                                    "type": "number",
                                    "hint": "连续失败达到后冷却，默认 3",
                                },
                            }
                        ],
                    },
                    {
                        "component": "VCol",
                        "props": {"cols": 12, "md": 3},
                        "content": [
                            {
                                "component": "VTextField",
                                "props": {
                                    "model": "circuit_cooldown",
                                    "label": "熔断冷却(秒)",
                                    "type": "number",
                                    "hint": "默认 60",
                                },
                            }
                        ],
                    },
                    {
                        "component": "VCol",
                        "props": {"cols": 12, "md": 3},
                        "content": [
                            {
                                "component": "VTextField",
                                "props": {
                                    "model": "blacklist_ttl_hours",
                                    "label": "失效拉黑(小时)",
                                    "type": "number",
                                    "hint": "默认 24，保存时换算为秒",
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
                        "props": {"cols": 12, "md": 4},
                        "content": [
                            {
                                "component": "VSwitch",
                                "props": {
                                    "model": "pansou_refresh",
                                    "label": "搜索强制刷新",
                                    "hint": "跳过 PanSou 缓存",
                                },
                            }
                        ],
                    },
                    {
                        "component": "VCol",
                        "props": {"cols": 12, "md": 5},
                        "content": [
                            {
                                "component": "VTextField",
                                "props": {
                                    "model": "seedhub_base_url",
                                    "label": "SeedHub 地址",
                                    "placeholder": "https://seedhub.cc",
                                },
                            }
                        ],
                    },
                    {
                        "component": "VCol",
                        "props": {"cols": 12, "md": 3},
                        "content": [
                            {
                                "component": "VSwitch",
                                "props": {
                                    "model": "drop_tv_titles_for_movie",
                                    "label": "电影丢弃剧集标题",
                                    "hint": "电影搜索时丢弃明显剧集向标题，默认开",
                                },
                            }
                        ],
                    },
                ],
            },
        ]

    @staticmethod
    def _clip_page_text(value: str, n: int) -> str:
        s = (value or "").strip() or "-"
        return s if len(s) <= n else (s[: n - 1] + "…")

    def _paste_transfer_page_rows(self) -> List[dict]:
        """数据页：粘贴分享链接 + 提取码转存。"""
        return [
            {
                "component": "div",
                "props": {"class": "text-subtitle-1 mt-4 mb-2"},
                "text": "粘贴转存",
            },
            {
                "component": "VCard",
                "props": {"variant": "outlined", "class": "pa-3"},
                "content": [
                    {
                        "component": "VRow",
                        "content": [
                            {
                                "component": "VCol",
                                "props": {"cols": 12, "md": 7},
                                "content": [
                                    {
                                        "component": "VTextField",
                                        "props": {
                                            "model": "shareurl",
                                            "label": "分享链接",
                                            "placeholder": "https://pan.quark.cn/s/xxxx",
                                            "hint": "提取码也可写在链接 ?pwd= 后",
                                        },
                                    }
                                ],
                            },
                            {
                                "component": "VCol",
                                "props": {"cols": 12, "md": 3},
                                "content": [
                                    {
                                        "component": "VTextField",
                                        "props": {
                                            "model": "password",
                                            "label": "提取码",
                                            "placeholder": "可选",
                                        },
                                    }
                                ],
                            },
                            {
                                "component": "VCol",
                                "props": {"cols": 12, "md": 2, "class": "d-flex align-center"},
                                "content": [
                                    {
                                        "component": "VBtn",
                                        "props": {
                                            "color": "primary",
                                            "variant": "elevated",
                                            "block": True,
                                        },
                                        "content": [{"component": "span", "text": "转存"}],
                                        "events": {
                                            "click": {
                                                "api": "plugin/quarkpansearch/page_paste_transfer",
                                                "method": "get",
                                                "params": {
                                                    "shareurl": "{{shareurl}}",
                                                    "password": "{{password}}",
                                                },
                                            }
                                        },
                                    }
                                ],
                            },
                        ],
                    }
                ],
            },
        ]

    def _source_status_page_rows(self) -> List[dict]:
        """数据页：各搜索源启用 / 熔断状态。"""
        from .core.circuit import describe_source_status

        cfg = getattr(self, "_search_config", None)
        enabled = list(getattr(cfg, "enabled_sources", None) or ["pansou", "seedhub"])
        source_ids: List[str] = []
        registry = getattr(self, "_search_registry", None)
        sources = getattr(registry, "_sources", None) if registry is not None else None
        if sources:
            for src in sources:
                sid = str(getattr(src, "id", "") or "")
                if sid and sid not in source_ids:
                    source_ids.append(sid)
        for sid in ("pansou", "seedhub"):
            if sid not in source_ids:
                source_ids.append(sid)
        rows = describe_source_status(
            source_ids,
            enabled_sources=enabled,
            circuit=getattr(self, "_circuit", None),
        )
        now = time.time()
        lines: List[str] = []
        for row in rows:
            state = "启用" if row.get("enabled") else "关闭"
            if row.get("cooling"):
                remain = max(0, int(float(row.get("open_until") or 0) - now))
                circuit = f"冷却中 {remain}s"
            else:
                circuit = "允许"
            lines.append(
                f"{row.get('id')}｜{state}｜{circuit}｜失败{int(row.get('failures') or 0)}"
            )
        return [
            {
                "component": "div",
                "props": {"class": "text-subtitle-1 mt-4 mb-2"},
                "text": "搜索源 / 熔断",
            },
            {
                "component": "VCard",
                "props": {"variant": "tonal", "class": "pa-3"},
                "content": [
                    {
                        "component": "div",
                        "props": {"class": "text-body-2"},
                        "text": "；".join(lines) if lines else "暂无搜索源",
                    }
                ],
            },
        ]

    def _blacklist_page_rows(self) -> List[dict]:
        """数据页：拉黑数量与最近条目。"""
        store = getattr(self, "_plugin_store", None)
        items: List[dict] = []
        if store is not None:
            try:
                items = list(store.list_blacklist(limit=500) or [])
            except Exception:
                items = []
        count = len(items)
        items = items[:5]
        if not items:
            body = "当前没有生效的拉黑记录。"
        else:
            parts = []
            for item in items:
                until = float(item.get("until") or 0)
                until_txt = (
                    time.strftime("%m-%d %H:%M", time.localtime(until)) if until else "-"
                )
                parts.append(
                    f"{self._clip_page_text(str(item.get('url') or ''), 48)}"
                    f"（{item.get('reason') or '-'} / {until_txt}）"
                )
            body = f"生效 {count} 条｜最近：{'；'.join(parts)}"
        return [
            {
                "component": "div",
                "props": {"class": "text-subtitle-1 mt-4 mb-2"},
                "text": f"失效拉黑（{count}）",
            },
            {
                "component": "VCard",
                "props": {"variant": "tonal", "class": "pa-3"},
                "content": [
                    {
                        "component": "div",
                        "props": {"class": "text-body-2"},
                        "text": body,
                    }
                ],
            },
        ]

    def _form_model(self) -> Dict[str, Any]:
        """配置表单模型：默认值 + 已存配置 + 内存 Cookie。"""
        model = dict(self._defaults())
        try:
            stored = self.get_config() or {}
            if isinstance(stored, dict):
                model.update(stored)
        except Exception:
            pass
        if self._quark_cookie:
            model["quark_cookie"] = self._quark_cookie
        return model

    def _resolve_cookie_on_init(self, config: Dict[str, Any]) -> str:
        """解析 Cookie：表单值 > 内存 > 已存配置 > 插件数据备份 > QAS。"""
        incoming = str(config.get("quark_cookie") or "").strip()
        if incoming:
            self._backup_cookie(incoming)
            return incoming

        candidates: List[str] = []
        mem = str(getattr(self, "_quark_cookie", "") or "").strip()
        if mem:
            candidates.append(mem)
        try:
            stored = self.get_config() or {}
            if isinstance(stored, dict):
                prev = str(stored.get("quark_cookie") or "").strip()
                if prev:
                    candidates.append(prev)
        except Exception:
            pass
        try:
            backup = self.get_data("quark_cookie_backup")
            if isinstance(backup, str) and backup.strip():
                candidates.append(backup.strip())
        except Exception:
            pass

        cookie = next((c for c in candidates if c), "")
        if not cookie:
            qas_url = str(config.get("qas_url") or self._qas_url or "").rstrip("/")
            qas_token = str(config.get("qas_token") or getattr(self, "_qas_token", "") or "").strip()
            cookie = self._fetch_cookie_text_from_qas(qas_url, qas_token)

        if cookie:
            # 表单空保存时把 Cookie 写回，避免下次打开仍空白
            try:
                cfg = dict(config) if isinstance(config, dict) else {}
                try:
                    stored = self.get_config() or {}
                    if isinstance(stored, dict):
                        merged = dict(stored)
                        merged.update(cfg)
                        cfg = merged
                except Exception:
                    pass
                cfg["quark_cookie"] = cookie
                self.update_config(cfg)
            except Exception as exc:
                logger.warning(f"【{self.plugin_name}】回写 Cookie 到配置失败: {exc}")
            self._backup_cookie(cookie)
            logger.info(
                f"【{self.plugin_name}】已恢复 Cookie（预览: {self._cookie_preview(cookie)}）"
            )
        return cookie

    def _backup_cookie(self, cookie: str) -> None:
        """额外备份，防止配置被空表单覆盖后丢失。"""
        cookie = (cookie or "").strip()
        if not cookie:
            return
        try:
            self.save_data("quark_cookie_backup", cookie)
        except Exception:
            pass

    def _fetch_cookie_text_from_qas(self, qas_url: str = "", qas_token: str = "") -> str:
        """从 QAS /data 读取 cookie 并拼成多行文本。"""
        url = (qas_url or self._qas_url or "").rstrip("/")
        token = (qas_token or self._qas_token or "").strip()
        if not url:
            return ""
        try:
            client = QuarkAutoSaveClient(url, token=token)
            ok, _, data = client.get_config()
            if not ok:
                return ""
            cookies = QuarkAutoSaveClient.normalize_cookies(data.get("cookie"))
            return "\n".join(cookies)
        except Exception as exc:
            logger.warning(f"【{self.plugin_name}】从 QAS 读取 Cookie 失败: {exc}")
            return ""

    def _pull_cookie_from_qas(self, persist: bool = True) -> Tuple[bool, str]:
        """从 QAS 拉取 Cookie 到本插件。"""
        cookie = self._fetch_cookie_text_from_qas()
        if not cookie:
            return False, "QAS 中没有可用的夸克 Cookie"
        if persist:
            msg = self._apply_quark_cookie(cookie, sync=False)
            return True, f"已从 QAS 拉取并写入插件；{msg}"
        self._quark_cookie = cookie
        self._backup_cookie(cookie)
        return True, f"已拉取 Cookie（预览: {self._cookie_preview(cookie)}）"

    def _record_transfer(
        self,
        *,
        ok: bool,
        title: str,
        shareurl: str,
        savepath: str,
        message: str,
    ) -> None:
        """记录最近转存，供查看数据页展示。"""
        try:
            history = self.get_data("transfer_history") or []
            if not isinstance(history, list):
                history = []
            item = {
                "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                "ok": bool(ok),
                "title": (title or "")[:80],
                "shareurl": (shareurl or "")[:200],
                "savepath": (savepath or "")[:120],
                "message": self._short_history_message(message),
            }
            history.insert(0, item)
            self.save_data("transfer_history", history[:20])
        except Exception as exc:
            logger.debug(f"【{self.plugin_name}】记录转存历史失败: {exc}")

    @staticmethod
    def _short_history_message(message: str) -> str:
        """历史摘要：去掉 QAS SSE 长日志，只留关键结论。"""
        raw = (message or "").strip()
        if not raw:
            return ""
        parts = []
        for seg in re.split(r"[\n；;]+", raw):
            s = seg.strip()
            if not s:
                continue
            if set(s) <= {"=", "-", " "} or "程序结束" in s or "插件收尾" in s:
                continue
            if "无推送渠道" in s:
                continue
            parts.append(s)
        if not parts:
            return raw[:80]
        preferred = [
            p for p in parts
            if any(k in p for k in ("预检", "立即执行", "写入任务", "云解压", "失败", "成功", "触发"))
        ]
        chosen = preferred or parts
        tip = "；".join(chosen[:3])
        return tip[:120]

    def _history_page_rows(self) -> List[dict]:
        """拼装转存历史：每行末尾带重试按钮（仅最近 10 条，磁盘最多 20）。"""
        from urllib.parse import quote

        history: List[dict] = []
        try:
            raw = self.get_data("transfer_history") or []
            if isinstance(raw, list):
                history = raw[:10]
        except Exception:
            history = []
        if not history:
            return [
                {
                    "component": "VAlert",
                    "props": {
                        "type": "info",
                        "variant": "tonal",
                        "class": "mt-3",
                        "text": "暂无转存记录。搜索下载夸克资源后，成功/失败都会出现在这里（仅保留最近 20 条）。",
                    },
                }
            ]

        def _clip(value: str, n: int) -> str:
            s = (value or "").strip() or "-"
            return s if len(s) <= n else (s[: n - 1] + "…")

        rows: List[dict] = [
            {
                "component": "VRow",
                "props": {"class": "text-caption text-medium-emphasis px-1 py-1", "dense": True},
                "content": [
                    {"component": "VCol", "props": {"cols": 1}, "text": "状态"},
                    {"component": "VCol", "props": {"cols": 2}, "text": "时间"},
                    {"component": "VCol", "props": {"cols": 3}, "text": "标题"},
                    {"component": "VCol", "props": {"cols": 4}, "text": "目录 / 摘要"},
                    {"component": "VCol", "props": {"cols": 2}, "text": "操作"},
                ],
            }
        ]
        for item in history:
            ok = bool(item.get("ok"))
            share = str(item.get("shareurl") or "").strip()
            title = str(item.get("title") or "未命名")
            savepath = str(item.get("savepath") or "-")
            summary = self._short_history_message(str(item.get("message") or ""))
            status = "成功" if ok else "失败"
            detail = f"{_clip(savepath, 42)}｜{_clip(summary, 42)}"
            if share:
                action_content: List[dict] = [
                    {
                        "component": "VBtn",
                        "props": {
                            "size": "small",
                            "color": "primary",
                            "variant": "tonal",
                            "class": "ma-0",
                        },
                        "content": [{"component": "span", "text": "重试"}],
                        "events": {
                            "click": {
                                "api": (
                                    "plugin/quarkpansearch/page_retry_transfer"
                                    f"?shareurl={quote(share, safe='')}"
                                    f"&title={quote(title, safe='')}"
                                    f"&savepath={quote(savepath, safe='')}"
                                ),
                                "method": "get",
                            }
                        },
                    }
                ]
            else:
                action_content = [
                    {
                        "component": "span",
                        "props": {"class": "text-caption text-medium-emphasis"},
                        "text": "-",
                    }
                ]
            rows.append(
                {
                    "component": "VRow",
                    "props": {
                        "class": "align-center px-1 py-1",
                        "dense": True,
                        "style": "border-top:1px solid #eee",
                    },
                    "content": [
                        {
                            "component": "VCol",
                            "props": {
                                "cols": 1,
                                "class": "text-body-2 font-weight-medium",
                                "style": f"color:{'#2e7d32' if ok else '#c62828'}",
                            },
                            "text": status,
                        },
                        {
                            "component": "VCol",
                            "props": {"cols": 2, "class": "text-caption"},
                            "text": str(item.get("time") or ""),
                        },
                        {
                            "component": "VCol",
                            "props": {"cols": 3, "class": "text-body-2"},
                            "text": _clip(title, 36),
                        },
                        {
                            "component": "VCol",
                            "props": {"cols": 4, "class": "text-caption text-medium-emphasis"},
                            "text": detail,
                        },
                        {
                            "component": "VCol",
                            "props": {"cols": 2, "class": "d-flex align-center"},
                            "content": action_content,
                        },
                    ],
                }
            )

        return [
            {
                "component": "div",
                "props": {"class": "text-subtitle-1 mt-4 mb-2"},
                "text": f"最近转存（{len(history)}）",
            },
            {
                "component": "VCard",
                "props": {"variant": "outlined", "class": "pa-2"},
                "content": rows,
            },
            {
                "component": "div",
                "props": {"class": "text-caption text-medium-emphasis mt-1"},
                "text": "仅展示最近 10 条，最多保留 20 条；长日志已压缩为摘要。",
            },
        ]

    @staticmethod
    def _mp_api_token() -> str:
        """读取 MoviePilot API_TOKEN，供配置页嵌入扫码 iframe。"""
        try:
            from app.core.config import settings  # type: ignore

            token = str(getattr(settings, "API_TOKEN", None) or "").strip()
            if token:
                return token
        except Exception:
            pass
        try:
            from app.runtime.settings import get_runtime_setting

            return str(get_runtime_setting("API_TOKEN") or "").strip()
        except Exception:
            return ""

    def _cookie_qr_form_rows(self) -> List[dict]:
        """配置页内嵌扫码：iframe 只能走 apikey（无法带 JWT），二维码仍本机生成。"""
        token = self._mp_api_token()
        if not token:
            return [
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
                                        "type": "warning",
                                        "variant": "tonal",
                                        "text": (
                                            "未读取到 MoviePilot API_TOKEN，无法嵌入扫码组件。"
                                            "请在系统设置中配置 API_TOKEN，或手动粘贴 Cookie。"
                                        ),
                                    },
                                }
                            ],
                        }
                    ],
                }
            ]
        from urllib.parse import quote

        src = (
            "/api/v1/plugin/quarkpansearch/quark_qr/page"
            f"?apikey={quote(token, safe='')}&embed=1"
        )
        return [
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
                                    "class": "mb-2",
                                    "text": (
                                        "请用夸克 App 扫码；二维码由本机生成，不外传第三方。"
                                        "成功后请刷新本页查看 Cookie。"
                                    ),
                                },
                            },
                            {
                                "component": "iframe",
                                "props": {
                                    "src": src,
                                    "title": "夸克扫码登录",
                                    "style": (
                                        "width:100%;height:420px;border:0;"
                                        "border-radius:12px;background:transparent;"
                                        "display:block;"
                                    ),
                                    "loading": "lazy",
                                },
                            }
                        ],
                    }
                ],
            }
        ]

    def _apply_quark_cookie(self, cookie: str, sync: bool = True) -> str:
        """扫码成功后写入插件配置，并按需同步 QAS。"""
        cookie = (cookie or "").strip()
        if not cookie:
            return "Cookie 为空"
        self._quark_cookie = cookie
        self._backup_cookie(cookie)
        cfg = self.get_config() or {}
        if not isinstance(cfg, dict):
            cfg = {}
        cfg = dict(cfg)
        cfg["quark_cookie"] = cookie
        if self._enabled:
            cfg["enabled"] = True
        try:
            saved = self.update_config(cfg)
            logger.info(
                f"【{self.plugin_name}】Cookie 已落库 "
                f"saved={saved} preview={self._cookie_preview(cookie)}"
            )
        except Exception as exc:
            logger.warning(f"【{self.plugin_name}】写入 Cookie 配置失败: {exc}")
            return f"Cookie 已在内存，但写入配置失败: {exc}"
        # 确认落库，避免下次打开配置仍空白
        try:
            stored = self.get_config() or {}
            if isinstance(stored, dict) and not str(stored.get("quark_cookie") or "").strip():
                self.update_config(cfg)
        except Exception:
            pass
        messages = [f"Cookie 已写入插件（预览: {self._cookie_preview(cookie)}）"]
        if sync and self._sync_cookie_to_qas:
            ok, msg = self._sync_quark_cookie(force=True)
            messages.append(msg if ok else f"同步 QAS 失败: {msg}")
        return "；".join(messages)

    @staticmethod
    def _cookie_preview(cookie: str) -> str:
        text = (cookie or "").strip()
        if len(text) <= 24:
            return text or "(空)"
        return f"{text[:12]}…{text[-8:]}（{len(text)}字）"

    def _sync_quark_cookie(self, force: bool = False) -> Tuple[bool, str]:
        """
        把插件内夸克 Cookie 推送到 QAS。

        :param force: True 时强制写入；False 时若与 QAS 当前 Cookie 一致则跳过
        """
        if not self._sync_cookie_to_qas and not force:
            return False, "未开启同步到 QAS"
        cookies = QuarkAutoSaveClient.normalize_cookies(self._quark_cookie)
        if not cookies:
            return False, "未配置夸克 Cookie"
        client = QuarkAutoSaveClient(self._qas_url, token=self._qas_token)
        if not force:
            ok, _, data = client.get_config()
            if ok:
                remote = QuarkAutoSaveClient.normalize_cookies(data.get("cookie"))
                if remote == cookies:
                    return True, "QAS Cookie 已是最新，无需重复同步"
        return client.update_cookie(cookies)

    def _sync_smartstrm_to_qas_config(self, force: bool = False) -> Tuple[bool, str]:
        """把 SmartStrm 参数写入 QAS（走合并写入）。"""
        return self._sync_qas_plugins(force=force, only="smartstrm")

    def _sync_auto_unarchive_to_qas_config(self, force: bool = False) -> Tuple[bool, str]:
        """把云解压全局参数写入 QAS（走合并写入；关闭时也会同步）。"""
        return self._sync_qas_plugins(force=force, only="auto_unarchive")

    def _sync_qas_plugins(
        self,
        force: bool = False,
        only: str = "",
    ) -> Tuple[bool, str]:
        """一次合并写入 SmartStrm + auto_unarchive，避免两次 /update 互盖。"""
        patch: Dict[str, Dict[str, Any]] = {}
        want_strm = (not only or only == "smartstrm") and (
            self._sync_smartstrm_to_qas or force
        )
        want_unzip = (not only or only == "auto_unarchive") and (
            self._sync_auto_unarchive_to_qas or force
        )
        if want_strm:
            if self._smartstrm_webhook and self._smartstrm_task:
                patch["smartstrm"] = {
                    "webhook": self._smartstrm_webhook,
                    "strmtask": self._smartstrm_task,
                    "xlist_path_replace": self._smartstrm_path_replace,
                }
            elif force and only == "smartstrm":
                return False, "请先填写 SmartStrm Webhook 与任务名"
        if want_unzip:
            patch["auto_unarchive"] = {
                "global_enable": bool(self._auto_unarchive_global),
                "max_concurrent": int(self._auto_unarchive_max_concurrent or 3),
            }
        if not patch:
            if only == "smartstrm" and not (self._smartstrm_webhook and self._smartstrm_task):
                return False, "请先填写 SmartStrm Webhook 与任务名"
            return True, "无插件配置需要同步"
        client = QuarkAutoSaveClient(self._qas_url, token=self._qas_token)
        return client.update_plugins_patch(patch)

    def _clear_quark_cookie(
        self,
        persist: bool = True,
        reset_flag: bool = False,
        config: Optional[dict] = None,
    ) -> str:
        """清空内存/配置/备份中的夸克 Cookie。"""
        self._quark_cookie = ""
        try:
            self.save_data("quark_cookie_backup", "")
        except Exception:
            pass
        if persist:
            try:
                cfg = dict(config) if isinstance(config, dict) else {}
                try:
                    stored = self.get_config() or {}
                    if isinstance(stored, dict):
                        merged = dict(stored)
                        merged.update(cfg)
                        cfg = merged
                except Exception:
                    pass
                cfg["quark_cookie"] = ""
                if reset_flag:
                    cfg["clear_quark_cookie"] = False
                self.update_config(cfg)
            except Exception as exc:
                logger.warning(f"【{self.plugin_name}】清空 Cookie 落库失败: {exc}")
        return "已清空本插件夸克 Cookie"

    def _auto_unarchive_addition(self) -> Optional[Dict[str, Any]]:
        """本插件转存任务附带的 QAS addition（仅任务级启用时返回）。"""
        if not self._auto_unarchive_enable:
            return None
        return {
            "auto_unarchive": {
                "enable": True,
                "auto_clean": bool(self._auto_unarchive_auto_clean),
                "auto_clean_zipdir": bool(self._auto_unarchive_auto_clean_zipdir),
            }
        }

    @staticmethod
    def _as_bool(value: Any, default: bool = False) -> bool:
        """兼容旧调用，统一走 util.as_bool。"""
        return as_bool(value, default=default)

    @staticmethod
    def _defaults() -> Dict[str, Any]:
        return {
            "enabled": False,
            "notify": True,
            "pansou_url": "http://pansou:8085",
            "pansou_token": "",
            "qas_url": "http://quark-auto-save:5005",
            "qas_token": "",
            "quark_cookie": "",
            "sync_cookie_to_qas": True,
            "smartstrm_webhook": "",
            "smartstrm_task": "",
            "smartstrm_path_replace": "",
            "sync_smartstrm_to_qas": True,
            "clear_quark_cookie": False,
            "pansou_refresh": False,
            "auto_unarchive_enable": False,
            "auto_unarchive_auto_clean": True,
            "auto_unarchive_auto_clean_zipdir": True,
            "auto_unarchive_global": False,
            "auto_unarchive_max_concurrent": 3,
            "sync_auto_unarchive_to_qas": True,
            "savepath": "/MoviePilot",
            "path_with_meta": True,
            "pattern": "",
            "replace": "",
            "run_now": True,
            "persist_task": False,
            "precheck_share": True,
            "subscribe_boost": True,
            "boost_tags": "WEB-DL 1080p",
            "assume_size_mb": 2048,
            "assume_seeders": 50,
            "global_interval": 10,
            "black_words": BLACK_WORDS_DEFAULT,
            "max_results": 50,
            "search_timeout": 20,
            "enabled_sources": ["pansou", "seedhub"],
            "search_concurrency": 2,
            "search_retries": 1,
            "circuit_threshold": 3,
            "circuit_cooldown": 60,
            "seedhub_base_url": "https://seedhub.cc",
            "blacklist_ttl_hours": 24,
            "drop_tv_titles_for_movie": True,
            "auto_transfer_user_message": False,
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
    def _safe_path_segment(text: str, max_len: int = 80) -> str:
        """清理目录名中的非法字符。"""
        name = re.sub(r'[\\/:*?"<>|\x00-\x1f]+', "_", (text or "").strip())
        name = re.sub(r"\s+", " ", name).strip(" ._")
        return (name[:max_len] or "").strip()

    def _build_savepath(self, category: str = "", resource_name: str = "") -> str:
        """根目录 + 「分类(可多级)/资源名」。默认强制带子目录，避免落到根目录。"""
        base = (self._savepath or "/MoviePilot").rstrip("/") or "/MoviePilot"
        if not getattr(self, "_path_with_meta", True):
            return base
        parts = [base]
        cat_text = (category or "").replace("\\", "/").strip("/")
        cat_segs = [self._safe_path_segment(s, max_len=40) for s in cat_text.split("/") if s.strip()]
        cat_segs = [s for s in cat_segs if s] or ["未分类"]
        parts.extend(cat_segs)
        name = self._safe_path_segment(resource_name, max_len=80) or "未命名"
        parts.append(name)
        return "/".join(parts)

    def _resolve_transfer_meta(
        self,
        media: Any = None,
        torrent: Any = None,
        fallback_title: str = "",
        event_options: Any = None,
    ) -> Tuple[str, str]:
        """优先走 MoviePilot 识别分类，再回退到标题启发式。"""
        media_obj = self._apply_mp_classification(media)
        type_label = self._guess_category(_pick(media_obj, "type", default=None)) or ""
        category_segments = self._mp_category_segments(media_obj)

        # 事件里宿主已写入的 media_category
        if not category_segments:
            opt_cat = _pick(event_options, "media_category", default="")
            if opt_cat:
                category_segments = [
                    p.strip()
                    for p in str(opt_cat).replace("\\", "/").split("/")
                    if p.strip()
                ]

        # 媒体对象上的 category 字段
        if not category_segments:
            raw_cat = str(_pick(media_obj, "category", default="") or "").strip()
            if raw_cat:
                guessed = self._guess_category(raw_cat)
                category_segments = [guessed or raw_cat]

        if not type_label:
            type_label = self._guess_category(_pick(torrent, "category", default=None)) or ""

        # 资源名：识别结果 title_year > title > 盘搜标题清洗
        resource_name = ""
        for key in ("title_year", "title"):
            raw = _pick(media_obj, key, default="")
            if raw:
                resource_name = str(raw).strip()
                break
        if not resource_name:
            year = str(_pick(media_obj, "year", default="") or "").strip()
            title_only = str(_pick(media_obj, "title", default="") or "").strip()
            if title_only and year and year not in title_only:
                resource_name = f"{title_only} ({year})"
            elif title_only:
                resource_name = title_only

        raw_title = (
            resource_name
            or str(_pick(torrent, "title", default="") or "").strip()
            or (fallback_title or "").strip()
            or "夸克转存"
        )
        if not type_label and not category_segments:
            type_label = self._infer_category_from_title(raw_title) or "影视"

        # 识别名已是干净片名时不再过度清洗；盘搜长标题才清洗
        if resource_name and resource_name == str(_pick(media_obj, "title_year", default="") or "").strip():
            pass
        elif resource_name and resource_name == str(_pick(media_obj, "title", default="") or "").strip():
            year = str(_pick(media_obj, "year", default="") or "").strip()
            if year and year not in resource_name:
                resource_name = f"{resource_name} ({year})"
        else:
            resource_name = self._clean_resource_name(raw_title)

        parts: List[str] = []
        if type_label:
            parts.append(type_label)
        for seg in category_segments:
            seg = str(seg).strip()
            if not seg or seg == type_label:
                continue
            if seg not in parts:
                parts.append(seg)
        category = "/".join(parts) if parts else "未分类"

        logger.info(
            f"【{self.plugin_name}】识别路径元数据 "
            f"type={type_label!r} category={category!r} name={resource_name!r}"
        )
        return category, resource_name

    def _apply_mp_classification(self, media: Any) -> Any:
        """调用宿主 classify_media，沿用 MoviePilot 分类策略。"""
        if media is None:
            return None
        try:
            from app.sdk.classification import classify_media

            return classify_media(media)
        except Exception as exc:
            logger.debug(f"【{self.plugin_name}】classify_media 跳过: {exc}")
            return media

    def _mp_category_segments(self, media: Any) -> List[str]:
        """用 DirectoryHelper 解析分类相对路径（与媒体库规则一致）。"""
        if media is None:
            return []
        try:
            from app.application.classification.reference import (
                category_path_below_media_type,
            )
            from app.application.directory import DirectoryHelper

            resolution = DirectoryHelper().resolve_media_category(media)
            segs = tuple(resolution.path or ())
            if not segs:
                return []
            segs = category_path_below_media_type(
                segs,
                _pick(media, "type", default=None),
                type_folder_enabled=True,
            )
            return [str(s).strip() for s in segs if str(s).strip()]
        except Exception as exc:
            logger.debug(f"【{self.plugin_name}】resolve_media_category 跳过: {exc}")
            return []

    @staticmethod
    def _guess_category(mtype: Any) -> Optional[str]:
        name = getattr(mtype, "name", "")
        value = getattr(mtype, "value", mtype)
        text = str(value or "")
        if name == "MOVIE" or text in ("电影", "Movie", "movie", "MOVIE"):
            return "电影"
        if name == "TV" or text in ("电视剧", "TV", "tv", "TV", "动漫", "动画", "综艺"):
            if text in ("动漫", "动画"):
                return "动漫"
            if text == "综艺":
                return "综艺"
            return "电视剧"
        return None

    @staticmethod
    def _infer_category_from_title(title: str) -> str:
        """盘搜标题启发式分类。"""
        text = title or ""
        lower = text.lower()
        if re.search(r"[sS]\d{1,2}[eE]\d{1,3}", text) or any(
            k in text for k in ("全集", "年番", "季", "更新至", "第", "集)", "集】")
        ):
            if any(k in text for k in ("动漫", "动画", "番剧", "OVA")):
                return "动漫"
            return "电视剧"
        if any(k in text for k in ("剧场版", "电影", "Cinema")) or re.search(
            r"(?i)\b(bluray|remux|web-?dl)\b", lower
        ):
            if not any(k in text for k in ("全集", "年番", "季")):
                return "电影"
        if any(k in text for k in ("综艺", "晚会")):
            return "综艺"
        return "影视"

    @staticmethod
    def _clean_resource_name(title: str) -> str:
        """去掉盘搜画质/全集尾巴，尽量保留短片名。"""
        name = re.sub(r"\s*[\[【(（].*?[\]】)）]\s*", " ", title or "")
        stop = {
            "年番",
            "全集",
            "更至",
            "更新",
            " Remux",
            "4K",
            "4k",
            "2160P",
            "2160p",
            "1080P",
            "1080p",
            "720P",
            "720p",
            "HDR",
            "WEB-DL",
            "WEBDL",
            "BluRay",
            "REMUX",
            "DDP",
            "AAC",
            "HEVC",
            "H265",
            "H264",
            "臻彩",
            "MAX",
            "Max",
        }
        parts: List[str] = []
        for token in re.split(r"\s+", name.strip()):
            if not token:
                continue
            if token in stop or token.upper() in {s.upper() for s in stop}:
                break
            if re.match(r"(?i)^\d{3,4}p$", token):
                break
            if "臻彩" in token or re.match(r"(?i)^ddp", token):
                break
            parts.append(token)
        cleaned = " ".join(parts).strip() or (title or "").strip() or "夸克转存"
        cleaned = re.sub(r"\s+", " ", cleaned)
        return cleaned[:80]

# Compat alias if a host still loads the lowercase identity.
quarkpansearch = QuarkPanSearch
