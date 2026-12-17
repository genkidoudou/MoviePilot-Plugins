BASE: 2a9ef6d7d23eb28133d6be0be5a9bd1ec190b65e
HEAD: dd7d12bef4debbba5f8a9f19d3e598e4445bf2e1

## Commits
dd7d12b fix(quarkpansearch): restore QuarkPanSearch id and pubdate normalize after site-shell wire
c41654b feat(quarkpansearch): register virtual site shell on enable

## Diffstat
 plugins.v3/quarkpansearch/__init__.py | 145 ++++++++++++++++++++++++++++++++--
 1 file changed, 138 insertions(+), 7 deletions(-)

## Spot checks
59:class QuarkPanSearch(_PluginBase):
65:    plugin_version = "1.1.9"
106:    _site_id = None  # Optional[int]: 站点库整型 id
178:                f"【{self.plugin_name}】已启用：v{self.plugin_version} "
203:            self._ensure_site_shell()
205:            self._teardown_site_shell()
340:        self._teardown_site_shell()
342:    def _read_indexer_site_ids(self) -> List[int]:
360:    def _ensure_site_shell(self) -> None:
361:        """注册 indexer + 确保站点库有记录，缓存 _site_id。"""
364:        self._site_id = None
400:                self._site_id = int(existing.id)
402:                    f"【{self.plugin_name}】站点壳就绪 id={self._site_id} domain={SITE_DOMAIN}"
409:    def _remove_site_id_from_configs(self, site_id: int) -> None:
427:    def _teardown_site_shell(self) -> None:
431:        site_id = self._site_id
432:        self._site_id = None
458:                self._remove_site_id_from_configs(sid)
461:                self._remove_site_id_from_configs(int(site_id))
530:    def _normalize_pubdate(raw: Any) -> str:
578:        pubdate = self._normalize_pubdate(item.get("datetime"))
781:            f"v={self.plugin_version} meta={self._path_with_meta} "
1973:                                                "/api/v1/plugin/QuarkPanSearch/test"
1997:                        f"{status}｜v{self.plugin_version}｜"
2096:                                                "api": "plugin/QuarkPanSearch/pull_cookie",
2116:                                                "api": "plugin/QuarkPanSearch/page_sync_cookie",
2136:                                                "api": "plugin/QuarkPanSearch/page_sync_smartstrm",
2156:                                                "api": "plugin/QuarkPanSearch/page_sync_auto_unarchive",
2176:                                                "api": "plugin/QuarkPanSearch/page_test",
2196:                                                "api": "plugin/QuarkPanSearch/clear_history",
2435:                                    "plugin/QuarkPanSearch/page_retry_transfer"
2562:            "/api/v1/plugin/QuarkPanSearch/quark_qr/page"

## Diff U3 (lifecycle + class + pubdate regions only via full file diff first 250 lines of interesting)
Full diff at: .superpowers/sdd/task-2-full.diff (10731 bytes)
diff --git a/plugins.v3/quarkpansearch/__init__.py b/plugins.v3/quarkpansearch/__init__.py
index 8632993..1655081 100644
--- a/plugins.v3/quarkpansearch/__init__.py
+++ b/plugins.v3/quarkpansearch/__init__.py
@@ -59,13 +59,13 @@ def _set_field(obj: Any, name: str, value: Any) -> None:
 class QuarkPanSearch(_PluginBase):
     """PanSou 夸克搜索源 + 下载拦截转存到 quark-auto-save。"""
 
     plugin_name = "夸克盘搜"
     plugin_desc = "资源搜索/订阅搜索出夸克结果；扫码获取 Cookie 并同步到 QAS；转存后由 QAS 触发 SmartStrm"
     plugin_icon = "Cloud.png"
-    plugin_version = "1.2.1"
+    plugin_version = "1.1.9"
     plugin_author = "luyanan"
     author_url = "https://github.com/luyanan"
     plugin_config_prefix = "quarkpansearch_"
     plugin_order = 28
     auth_level = 1
 
@@ -100,12 +100,13 @@ class QuarkPanSearch(_PluginBase):
     _assume_seeders = 50
     _global_interval = 10
     _black_words = BLACK_WORDS_DEFAULT
     _max_results = 50
     _search_timeout = 20
     _pansou_refresh = False
+    _site_id = None  # Optional[int]: 站点库整型 id
     _last_submit_at = 0.0
     _lock = threading.Lock()
 
     def init_plugin(self, config: Optional[dict] = None) -> None:
         """读取配置并建立运行状态。"""
         config = config or {}
@@ -195,12 +196,17 @@ class QuarkPanSearch(_PluginBase):
             if ok:
                 if msg and "无需" not in msg and "无插件" not in msg:
                     logger.info(f"【{self.plugin_name}】{msg}")
             else:
                 logger.warning(f"【{self.plugin_name}】同步 QAS 插件配置失败: {msg}")
 
+        if self._enabled:
+            self._ensure_site_shell()
+        else:
+            self._teardown_site_shell()
+
     def get_state(self) -> bool:
         """插件是否启用。"""
         return bool(self._enabled)
 
     @staticmethod
     def get_command() -> List[Dict[str, Any]]:
@@ -327,14 +333,137 @@ class QuarkPanSearch(_PluginBase):
                 "auth": "apikey",
                 "summary": "扫码登录页面（打开后用夸克 App 扫一扫）",
             },
         ]
 
     def stop_service(self) -> None:
-        """无常驻后台服务。"""
-        return None
+        """停用时拆除站点壳。"""
+        self._teardown_site_shell()
+
+    def _read_indexer_site_ids(self) -> List[int]:
+        """读取系统搜索站点勾选；失败视为全选（空列表）。"""
+        try:
+            from app.application.configuration import get_configured_system_config
+            from app.schemas.types import SystemConfigKey
+
+            raw = get_configured_system_config().get(SystemConfigKey.IndexerSites) or []
+            out: List[int] = []
+            for item in raw:
+                try:
+                    out.append(int(item))
+                except (TypeError, ValueError):
+                    continue
+            return out
+        except Exception as exc:
+            logger.warning(f"【{self.plugin_name}】读取 IndexerSites 失败，按全选处理: {exc}")
+            return []
+
+    def _ensure_site_shell(self) -> None:
+        """注册 indexer + 确保站点库有记录，缓存 _site_id。"""
+        from .site_shell import SITE_DOMAIN, build_indexer_dict, build_site_row
+
+        self._site_id = None
+        try:
+            from app.sdk.network import SitesHelper
+
+            SitesHelper().add_indexer(SITE_DOMAIN, build_indexer_dict(SITE_NAME))
+        except Exception as exc:
+            logger.warning(f"【{self.plugin_name}】add_indexer 失败: {exc}")
+
+        try:
+            from app.sdk._legacy.site import SiteOper
+        except ImportError:
+            try:
+                from app.db.oper.site import SiteOper  # type: ignore
+            except ImportError:
+                logger.warning(f"【{self.plugin_name}】无法导入 SiteOper，站点壳未落库")
+                return
+
+        try:
+            oper = SiteOper()
+            existing = oper.get_by_domain(SITE_DOMAIN)
+            if existing is None:
+                ok, msg = oper.add(**build_site_row(SITE_NAME))
+                if not ok:
+                    logger.warning(f"【{self.plugin_name}】新增站点失败: {msg}")
+                existing = oper.get_by_domain(SITE_DOMAIN)
+            else:
+                # 复用已有记录，纠正展示名 / url
+                try:
+                    oper.update(
+                        int(existing.id),
+                        {"name": SITE_NAME, "url": build_site_row(SITE_NAME)["url"], "is_active": True},
+                    )
+                    existing = oper.get_by_domain(SITE_DOMAIN) or existing
+                except Exception as exc:
+                    logger.debug(f"【{self.plugin_name}】刷新站点行失败（可忽略）: {exc}")
+            if existing is not None and getattr(existing, "id", None) is not None:
+                self._site_id = int(existing.id)
+                logger.info(
+                    f"【{self.plugin_name}】站点壳就绪 id={self._site_id} domain={SITE_DOMAIN}"
+                )
+            else:
+                logger.warning(f"【{self.plugin_name}】站点壳无 id，搜索将不参与")
+        except Exception as exc:
+            logger.warning(f"【{self.plugin_name}】站点库操作失败: {exc}")
+
+    def _remove_site_id_from_configs(self, site_id: int) -> None:
+        try:
+            from app.application.configuration import get_configured_system_config
+            from app.schemas.types import SystemConfigKey
+
+            config = get_configured_system_config()
+            for key in (
+                SystemConfigKey.IndexerSites,
+                SystemConfigKey.MusicIndexerSites,
+                SystemConfigKey.RssSites,
+                SystemConfigKey.MusicRssSites,
+            ):
+                selected = list(config.get(key) or [])
+                if site_id in selected:
+                    config.set(key, [x for x in selected if x != site_id])
+        except Exception as exc:
+            logger.warning(f"【{self.plugin_name}】清理站点勾选配置失败: {exc}")
+
+    def _teardown_site_shell(self) -> None:
+        """停用时删除站点库记录并清理勾选；indexer 无删除 API 则仅不再注册。"""
+        from .site_shell import SITE_DOMAIN
+
+        site_id = self._site_id
+        self._site_id = None
+        try:
+            from app.sdk.network import SitesHelper
+
+            helper = SitesHelper()
+            remover = getattr(helper, "remove_indexer", None) or getattr(
+                helper, "delete_indexer", None
+            )
+            if callable(remover):
+                remover(SITE_DOMAIN)
+        except Exception as exc:
+            logger.debug(f"【{self.plugin_name}】移除 indexer 配置失败（可忽略）: {exc}")
+
+        try:
+            from app.sdk._legacy.site import SiteOper
+        except ImportError:
+            try:
+                from app.db.oper.site import SiteOper  # type: ignore
+            except ImportError:
+                return
+        try:
+            oper = SiteOper()
+            row = oper.get_by_domain(SITE_DOMAIN)
+            if row is not None and getattr(row, "id", None) is not None:
+                sid = int(row.id)
+                oper.delete(sid)
+                self._remove_site_id_from_configs(sid)
+                logger.info(f"【{self.plugin_name}】已删除站点壳 id={sid}")
+            elif site_id is not None:
+                self._remove_site_id_from_configs(int(site_id))
+        except Exception as exc:
+            logger.warning(f"【{self.plugin_name}】删除站点壳失败: {exc}")
 
     # ------------------------------------------------------------------ search
 
     def search_torrents(
         self,
         site: dict,
@@ -394,13 +523,12 @@ class QuarkPanSearch(_PluginBase):
         logger.info(
             f"【{self.plugin_name}】搜索完成 keyword={keyword!r} 返回 {len(torrents)} 条"
             f"（订阅增强={'开' if self._subscribe_boost else '关'}）"
         )
         return torrents
 
-
     @staticmethod
     def _normalize_pubdate(raw: Any) -> str:
         """把 PanSou 时间规范成 MoviePilot 可用的本地时间；无效则用当前时间。
 
         PanSou 常返回 0001-01-01T00:00:00Z 等占位值。空/非法 pubdate 会让
         pub_minutes()=0，宿主按发布时间筛选时把结果整批刷掉，表现为搜索中可见、结束后消失。
@@ -968,21 +1096,25 @@ class QuarkPanSearch(_PluginBase):
             self.save_data("transfer_history", [])
             return {"success": True, "message": "已清空转存历史", "data": {"count": 0}}
         except Exception as exc:
             return {"success": False, "message": str(exc), "data": None}
 
     def api_quark_qr_start(self) -> Dict[str, Any]:
-        """开始扫码会话，返回二维码 URL / 图片（配置阶段无需先启用）。"""
+        """开始扫码会话，返回二维码 URL / 图片。"""
+        if not self.get_state():
+            return {"success": False, "message": "插件未启用"}
         try:
             data = qr_manager.start()
             return {"success": True, "message": "请用夸克 App 扫码", **data}
         except Exception as exc:
