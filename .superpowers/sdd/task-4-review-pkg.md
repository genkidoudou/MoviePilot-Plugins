BASE: c0b85f7d1cc95b11c50dda78d249a8a930f6f45d
HEAD: 936fd5c6a5e32ceefa5e0c128d57e1f3887791d6
936fd5c chore(quarkpansearch): bump 1.3.0 for site-shell selectable indexer
 package.v3.json                       |  3 ++-
 plugins.v3/quarkpansearch/README.md   | 13 ++++++++++++-
 plugins.v3/quarkpansearch/__init__.py |  2 +-
 3 files changed, 15 insertions(+), 3 deletions(-)
package.v3.json:6:    "version": "1.3.0",
package.v3.json:11:      "v1.3.0": "注册夸克盘搜站点壳：可在搜索站点/订阅站点中勾选；结果带站点 ID。",
plugins.v3/quarkpansearch/README.md:35:## 站点壳（搜索 / 订阅勾选）
plugins.v3/quarkpansearch/README.md:37:启用插件后会注册虚拟站点 **夸克盘搜**（`quarkpansearch.local`）：
plugins.v3/quarkpansearch/__init__.py:65:    plugin_version = "1.3.0"
plugins.v3/quarkpansearch/__init__.py:339:        """停用时拆除站点壳。"""
plugins.v3/quarkpansearch/__init__.py:378:                logger.warning(f"【{self.plugin_name}】无法导入 SiteOper，站点壳未落库")
plugins.v3/quarkpansearch/__init__.py:402:                    f"【{self.plugin_name}】站点壳就绪 id={self._site_id} domain={SITE_DOMAIN}"
plugins.v3/quarkpansearch/__init__.py:405:                logger.warning(f"【{self.plugin_name}】站点壳无 id，搜索将不参与")
plugins.v3/quarkpansearch/__init__.py:459:                logger.info(f"【{self.plugin_name}】已删除站点壳 id={sid}")
plugins.v3/quarkpansearch/__init__.py:463:            logger.warning(f"【{self.plugin_name}】删除站点壳失败: {exc}")
