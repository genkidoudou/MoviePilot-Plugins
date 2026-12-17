BASE: 7ce4eec224360c273adcff02a84a6018b5a9e4cd
HEAD: c0b85f7d1cc95b11c50dda78d249a8a930f6f45d

## Commits
c0b85f7 feat(quarkpansearch): filter search by site shell and set TorrentInfo.site

## Diffstat
 plugins.v3/quarkpansearch/__init__.py | 13 ++++++++++++-
 1 file changed, 12 insertions(+), 1 deletion(-)

## Spot
479:        from .site_shell import should_participate_search
482:        if not should_participate_search(
620:                site=self._site_id,

## Diff
diff --git a/plugins.v3/quarkpansearch/__init__.py b/plugins.v3/quarkpansearch/__init__.py
index e996267..967d65e 100644
--- a/plugins.v3/quarkpansearch/__init__.py
+++ b/plugins.v3/quarkpansearch/__init__.py
@@ -471,17 +471,27 @@ class QuarkPanSearch(_PluginBase):
         mtype: Any = None,
         page: Optional[int] = 0,
     ) -> List[TorrentInfo]:
         """
         插件资源源入口。
 
         宿主在聚合搜索时会以空 site 调用；普通站点搜索不会走这里。
         """
-        if site or not keyword or not self.get_state():
+        from .site_shell import should_participate_search
+
+        selected_ids = self._read_indexer_site_ids()
+        if not should_participate_search(
+            enabled=self.get_state(),
+            keyword=keyword or "",
+            site=site if isinstance(site, dict) else None,
+            site_id=self._site_id,
+            selected_site_ids=selected_ids,
+            site_name=SITE_NAME,
+        ):
             return []
         # 分页：PanSou 无真实分页，仅第一页返回
         try:
             page_no = int(page or 0)
         except (TypeError, ValueError):
             page_no = 0
         if page_no > 0:
             return []
@@ -602,16 +612,17 @@ class QuarkPanSearch(_PluginBase):
                 )
             size = self._estimate_size_bytes(title=title, description=description)
             seeders = int(self._assume_seeders or 50)
             # 网盘转存无下载流量计费，按 FREE 处理，便于命中常见优先级规则
             downloadvolumefactor = 0.0
 
         try:
             return TorrentInfo(
+                site=self._site_id,
                 site_name=SITE_NAME,
                 site_cookie=None,
                 site_ua=None,
                 site_proxy=False,
                 site_order=0,
                 site_downloader=None,
                 title=title,
                 enclosure=link,
