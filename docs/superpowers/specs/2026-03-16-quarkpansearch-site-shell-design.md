# QuarkPanSearch 站点壳（A+B）设计

日期：2026-03-16  
状态：待用户确认规格后进入实现计划  
范围：`plugins.v3/quarkpansearch`（MoviePilot V3）

## 背景与目标

当前「夸克盘搜」只作为插件资源源：宿主搜索链全局调用一次 `search_torrents(site={})`，结果无法出现在「搜索站点 / 订阅站点」勾选列表里，也无法按站点 ID 被订阅过滤。

目标（A+B）：

1. 在 **搜索站点** 中可选「夸克盘搜」。
2. 在 **订阅站点** 中可选「夸克盘搜」。
3. 实际检索仍走插件 PanSou；下载仍拦截为 QAS 转存。
4. 不改造 MoviePilot 宿主核心。

## 约束（V3 宿主行为）

- `search_plugin_torrents`：对插件只调用一次，且 `site={}`。
- `search_site_torrents`：只跑系统索引模块（内建爬虫），不调用插件。
- `IndexerSites` / `RssSites`：存的是站点表整型 `id`。
- 订阅匹配会检查 `torrent_info.site in sub_sites`；插件结果若只有 `site_name`、没有 `site`，在限定订阅站点时会被丢弃。

因此：仅 `add_indexer` 不够；必须有站点库记录（整型 id），插件在全局入口里按站点勾选自过滤，并在 `TorrentInfo` 上写入该 id。

## 方案选择

采用 **薄壳站点 + 插件检索自过滤**（已否决：假 HTML 爬虫；插件内单独开关但不进站点列表）。

## 架构

```text
启用插件
  → SitesHelper.add_indexer(domain, 最小 indexer)
  → SiteOper 确保站点库有一条「夸克盘搜」记录，缓存 site.id

资源搜索 / 订阅搜索
  → 宿主调用插件 search_torrents(site={})
  → 插件判断「夸克盘搜」site.id 是否在本次 IndexerSites（或入参 sites）范围内
      ├─ 是 / 全选（空配置）→ PanSou → TorrentInfo(site=id, site_name=夸克盘搜, ...)
      └─ 否 → []

用户勾选下载夸克结果
  → 现有 ResourceDownload 拦截 → QAS 转存（不变）
```

内建索引器若被调度到该虚拟站，可能空结果或连接失败——可接受；真正结果只来自插件源。

## 组件与接口

### 常量

| 项 | 值 |
| --- | --- |
| 展示名 | `夸克盘搜`（与现有 `SITE_NAME` 一致） |
| 规范 domain | `quarkpansearch.local` |
| 站点 url | `http://quarkpansearch.local/` |
| indexer `id` | `quarkpansearch`（字符串，仅 indexer 配置用） |

### 站点壳注册

启用 / 保存配置且插件开启时：

1. `SitesHelper().add_indexer("quarkpansearch.local", indexer_dict)`  
   - `indexer_dict` 最小字段：`id`、`name`、`domain`、`encoding`、`public: true`  
   - `search` / `torrents`：提供空或占位结构即可，不依赖内建解析出结果  
2. 若站点库不存在 `domain == quarkpansearch.local`：`SiteOper().add(...)`  
   - `name=夸克盘搜`，`domain=quarkpansearch.local`，`url=http://quarkpansearch.local/`，`public=1`，`is_active=True`  
3. 读取并缓存整型 `site.id`（插件实例字段，如 `_site_id`）

停用 / 卸载时：

- 从 indexer 扩展中移除该 domain（若 API 仅有覆盖无删除，则以停用后不再 `add_indexer`、并尽量清理为准；实现时按宿主可用 API 选择）
- **删除** 本插件创建的站点库记录（避免残留脏站），并清理 IndexerSites / RssSites 中对该 id 的引用（若宿主已有协调逻辑则复用，否则插件内尽力清理）

### 搜索过滤规则

在现有 `search_torrents` 中，将：

```text
if site or not keyword or not self.get_state(): return []
```

调整为：

1. 未启用或无 keyword → `[]`
2. 若 `site` 非空：仅当该 site 属于本壳（domain / name / id 匹配）时继续；否则 `[]`（兼容将来按站调用）
3. 若 `site` 为空（V3 全局插件入口）：  
   - 解析当前应搜索的站点 id 列表（系统 `IndexerSites`；若宿主本次传入了限定 sites，以实现时能读到的上下文为准）  
   - **空列表 = 全选** → 参与搜索  
   - 非空且不含本站 `_site_id` → `[]`  
4. 其余逻辑（PanSou、黑词、订阅增强、分页仅第一页）保持不变  
5. `_build_torrent_info` 增加 `site=self._site_id`（及已有 `site_name`）

异步入口继续委托同步实现。

### 下载 / 转存

不变：`ResourceDownload` 仍以 `site_name == SITE_NAME` 或夸克分享链判断；不依赖站点壳是否勾选。

### 配置与 UI

- 插件配置项不新增「是否注册站点」开关；启用插件即注册壳。
- README 补充：启用后出现在站点管理 / 搜索站点 / 订阅站点；「测试连接」失败可忽略。

## 数据流（成功路径）

1. 用户启用插件 → 站点列表出现「夸克盘搜」→ 用户勾选进搜索站点与订阅站点。  
2. 搜索：插件确认 id 在范围内 → PanSou → 结果带 `site` / `site_name`。  
3. 订阅：同搜索链拿到结果；匹配时 `torrent_info.site` 落在订阅站点集合内。  
4. 下载：拦截转存 QAS。

## 错误处理

| 情况 | 行为 |
| --- | --- |
| `add_indexer` / 落库失败 | 打日志；插件仍可作纯资源源（无法按站过滤时降级策略：记录警告，搜索行为保持「全局参与」或「不参与」二选一——实现定为：**无 `_site_id` 时不参与搜索**，避免无法取消） |
| 站点 domain 冲突（用户已手动加过） | 复用已有记录，只刷新 name/url 必要字段，写入缓存 id |
| 内建索引器搜该站失败 | 忽略；不以系统站结果为准 |
| 停用后站点删除失败 | 日志警告；不阻塞停用 |

## 测试要点

- 启用后站点库存在 `quarkpansearch.local`，能在搜索/订阅站点 UI 勾选。  
- 勾选本站：搜索有夸克结果，且 `TorrentInfo.site` 为该 id。  
- 不勾选本站且 IndexerSites 非空：插件返回空。  
- IndexerSites 为空（全选）：插件仍返回结果。  
- 订阅仅含本站：夸克结果可匹配；下载仍走 QAS。  
- 停用/卸载后站点记录清理，无残留勾选脏 id（尽力）。

## 非目标

- 不为 PanSou 实现真 HTML 爬虫配置。  
- 不修改 MoviePilot 宿主搜索链。  
- 不改变 QAS / SmartStrm / 云解压 / 扫码流程。  
- 不自动把本站写入用户的 IndexerSites/RssSites（由用户勾选，避免强行改全局默认）。

## 实现落点（预览，非本规格步骤）

- `plugins.v3/quarkpansearch/__init__.py`：注册/清理、搜索过滤、`TorrentInfo.site`  
- 可选小模块 `site_shell.py` 隔离 SitesHelper/SiteOper 调用，便于单测  
- `README.md`、版本号与 `package.v3.json` 随实现计划 bump

## 规格自检

- 无 TBD/TODO 占位。  
- 与 V3「插件全局一次、站点勾选不自动过滤插件」一致：由插件自过滤。  
- 范围单插件、单功能，可进一份实现计划。  
- 「无 site id 时不参与搜索」已写死，避免歧义。
