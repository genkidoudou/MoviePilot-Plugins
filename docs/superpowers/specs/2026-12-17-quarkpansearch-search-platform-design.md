# QuarkPanSearch 搜索平台化与转存增强设计

日期：2026-12-17  
状态：待用户确认规格后进入实现计划  
范围：`plugins.v3/quarkpansearch`（MoviePilot V3）  
版本目标：`1.4.0`

## 背景与目标

在站点壳（A+B）已落地的前提下，参考 odomu/CloudSubscribe 的可取部分，将「夸克盘搜」从薄 PanSou 客户端升级为可插拔搜索平台，并增强预检、订阅匹配与消息直达转存；配置仍用 VForm，不做完整 Vue 模块联邦。

本版目标：

1. **分层重构**：按 `core` / `search` / `drive` / `handlers` 拆分，`__init__.py` 只保留元数据、生命周期与事件转调。
2. **搜索源**：加固 PanSou；接入 SeedHub；可插拔 registry 骨架（未实现源可占位、默认关闭）。
3. **熔断 / 并发**：单源超时、并发度、连续失败熔断与冷却。
4. **夸克预检增强**：失效短时拉黑、轻量快照跳过重复预检；转存执行仍走 QAS。
5. **订阅匹配（策略 B）**：有媒体信息时按标题强相关 + 季/集冲突过滤；再做现有订阅兼容增强。
6. **直达转存**：插件命令 + 消息正文识别夸克链接；数据页粘贴转存。
7. **发布与 ID**：类名/市场键 `QuarkPanSearch`，目录 `quarkpansearch`，`package.v3.json` 与 `plugin_version` 同步。

明确不做（本版）：

- 完整 Vue 模块联邦配置/资源大厅。
- 独立 SQLite / Alembic。
- 自建夸克转存协议替代 QAS；多网盘驱动全家桶。
- `SearchChain` / `SubscribeChain` 猴子补丁接管。
- 磁力源、HDHive/HDHaven、在线文档等渠道实现（仅允许 registry 占位）。
- 渐进迁移/双轨兼容旧模块布局（按新结构直接落盘）。

## 方案选择

采用 **方案 2：先分层重构再装功能**（用户选定）。  
否决：方案 1 最小侵入（长期目录仍糊在 `__init__`）；方案 3 拆成两个插件（安装/配置成本不符合产品形态）。

站点壳路线不变：继续 `SitesHelper` + `SiteOper` 虚拟站，搜索入口自过滤。

## 架构

```text
plugins.v3/quarkpansearch/
├── __init__.py                 # QuarkPanSearch：元数据、init/stop、事件注册、转调
├── requirements.txt            # 仅在确有新依赖时增加
├── core/
│   ├── config.py               # 配置解析与默认值
│   ├── circuit.py              # 按 source_id 的熔断账本（默认内存）
│   ├── matching.py             # 订阅匹配策略 B
│   └── storage.py              # 插件 get_data/save_data：拉黑、历史、源状态
├── search/
│   ├── types.py                # SearchCandidate
│   ├── registry.py             # 源注册与启用列表
│   ├── pansou/                 # 加固客户端（超时/重试/去重/归一）
│   └── seedhub/                # SeedHub，仅保留夸克分享
├── drive/
│   └── quark/
│       ├── precheck.py         # QAS get_share_detail 封装与错误分类
│       └── blacklist.py        # URL 归一化键 + TTL 拉黑
├── handlers/
│   ├── search.py               # 并发搜源 → 匹配 → TorrentInfo
│   ├── download.py             # ResourceDownload 拦截 → 预检 → QAS
│   ├── message.py              # 命令 + MessageAction 直达转存
│   └── sync.py                 # Cookie / SmartStrm / auto_unarchive 同步
├── site_shell.py               # 虚拟站点（保持现行为）
├── qas.py                      # QAS HTTP 客户端
├── quark_qr.py                 # 扫码登录
└── util.py
```

硬边界：

| 层 | 允许 | 禁止 |
|---|---|---|
| `search/` | 检索、归一、去重 | 调用 QAS、写拉黑 |
| `drive/quark` | 预检、拉黑、轻量快照 | 自建夸克转存 API 替代 QAS |
| `handlers/` | 编排 MP 事件与用户入口 | 内嵌具体 HTTP 爬虫细节 |
| `core/` | 纯逻辑与存储门面 | UI 组件树 |

## 数据流

### 资源 / 订阅搜索

```text
宿主 search_torrents(site={})
  → site_shell.should_participate_search
  → handlers.search：并发调用启用源（经 circuit）
  → 合并按 link 去重
  → （订阅场景）matching 过滤
  → 构造 TorrentInfo（含 site id、订阅兼容增强）
```

### 下载拦截 / 直达转存

```text
ResourceDownload | 命令 | 消息链接 | 数据页粘贴
  → 归一化夸克 URL
  → blacklist 检查
  → precheck（可命中快照跳过）
  → 失效则拉黑并失败
  → QAS 转存（现有间隔、路径、云解压、SmartStrm 同步逻辑）
  → 写历史；成功则 cancel 默认下载器（下载拦截路径）
```

## 搜索源与熔断

### SearchCandidate

必填：`title`、`link`、`password`、`source`、`datetime`、`description`。  
可选：`media_hints`。  
仅夸克分享；非夸克在各 provider 内丢弃。

### Registry

每个源：`id`、`enabled(config)`、`search(keyword, ctx) -> list[SearchCandidate]`。  
本版实现：`pansou`、`seedhub`。  
占位源：可注册、`enabled=False`，配置区可显示「预留」。

### PanSou 加固

- 沿用 POST 优先、GET 回退。
- 超时：配置 `search_timeout`（可分源覆盖）。
- 失败重试 1～2 次（可配，默认 1）。
- 结果去重（归一化 URL）与字段归一（title/link/password/source/datetime）。

### SeedHub

- 公开免密接口；可选 `seedhub_base_url` 覆盖。
- 响应中过滤夸克链接，映射为 `SearchCandidate`。

### 并发与熔断

- 默认并发度 `2`（可配）。
- 单源超时后记失败；连续失败 ≥ `N`（默认 3）进入冷却 `T` 秒（默认 60），冷却期内跳过该源。
- 成功一次清零失败计数。
- 熔断状态默认**进程内存**（重启清空）。
- 转存提交间隔继续用现有 `global_interval`。

### 配置（VForm「搜索源」分区）

- 启用源多选、顺序/优先级。
- 并发度、单源超时、重试次数、熔断阈值、冷却秒数。
- SeedHub 可选 Base URL。
- PanSou URL/Token/refresh 归入「搜索源」分区（不再散落在无关分组）。

## 夸克预检与拉黑

错误分类：`expired` | `forbidden` | `risk` | `other`。

- `expired` 与明确「分享不存在」→ 拉黑默认 **24 小时**（可配），键为归一化分享 URL。
- 拉黑期内：搜索候选可丢弃或标记后丢弃；转存入口直接拒绝并提示。
- `risk` / 超时 / `other`：不拉黑；可参与源级或转存侧重试/提示。
- 轻量快照：预检成功记录 `file_count`、标题、时间；同一 URL 在快照有效期内转存前可跳过重复预检。
- **不做**完整分享目录树遍历与网盘侧快照 diff（避免重做 QAS）。

## 订阅匹配（策略 B）

1. 若有标准片名/媒体信息：候选标题须与作品名强相关（包含或去噪相似）；明显无关丢弃。
2. 剧集：解析候选中的 `SxxExx` / `第x集`；与目标季/集冲突则丢弃；解析不出则保留（避免误杀合集）。
3. 电影：默认丢弃明显「第x季」等剧集向标题（可配开关，默认开）。
4. 通过后再应用现有订阅兼容增强（估算 size/seeders、FREE、画质标签）。

无媒体上下文的手工/全局搜索：不做季集强过滤，仅源检索 + 去重。

## 消息直达与数据页

### 命令

- `get_command` 注册「夸克转存」（或同等文案），参数为链接，可选提取码。
- 插件未启用则不处理。

### 消息

- 注册 `EventType.MessageAction`（若宿主另有文本消息事件且能拿到正文，实现时一并挂上；以能读到原始文本为准）。
- 从正文正则提取 `pan.quark.cn/s/...`；多条按 `global_interval` 串行。
- 非夸克忽略；插件未启用或无 Cookie/QAS 时回复失败原因。

### 数据页（`get_page()` 增强）

- 粘贴链接 + 提取码 → 一键转存。
- 展示：各搜索源启用/熔断状态、拉黑数量与最近条目、最近转存历史。
- 不做 Vue MF；配置继续 VForm。

## 发布与 ID

- 运行类名 / `package.v3.json` 键：`QuarkPanSearch`。
- 目录名：`quarkpansearch`。
- `plugin_version` = `1.4.0`，与清单 `version`、`history.v1.4.0` 同步。
- Release 资产：`quarkpansearch_v1.4.0.zip`，包内根前缀 `quarkpansearch/`。
- 保留小写别名 `quarkpansearch = QuarkPanSearch`（兼容曾以小写身份安装的宿主），但官方键以 PascalCase 为准。

## 错误处理

- 单源异常：记日志 + 熔断计数，不阻断其他源。
- 全部源失败/熔断：返回空列表，不抛垮搜索链。
- 预检/转存失败：下载拦截路径返回明确 `reason`；消息/命令路径回复可读错误。
- QAS 不可用：直达转存与拦截均失败提示，不回退到 BT 下载夸克链。

## 测试要点

- Registry：仅启用源被调用；占位源永不请求网络。
- PanSou/SeedHub：归一化、去重、非夸克过滤。
- Circuit：连续失败触发冷却，成功清零。
- Matching：剧集冲突丢弃、无集数信息保留、电影剧集向标题过滤。
- Blacklist：失效写入、TTL 内拒绝、非失效不写入。
- Message/命令：提取多链接串行；非夸克忽略。
- 站点壳：勾选行为与 `TorrentInfo.site` 写入回归。
- 包清单：版本与 history、类名键一致。

## 实现分期（同一 1.4.0 交付内）

1. 目录骨架 + 把现有行为迁入 handlers（无迁移兼容包，直接新布局）。
2. search registry + PanSou 加固 + SeedHub + circuit。
3. matching + blacklist/precheck 轻量快照。
4. message/命令 + 数据页增强 + VForm 搜索源区。
5. 版本号 / `package.v3.json` / README / Release 说明。

## 成功标准

- 本地启用后：勾选站点壳可搜到 PanSou + SeedHub 夸克结果；熔断可配置并生效。
- 失效分享进入拉黑后，TTL 内不再重复撞预检。
- 订阅搜索对明显错季/错集候选有过滤；兼容增强仍生效。
- 聊天命令与消息中的夸克链接、数据页粘贴均可走同一转存链路。
- 配置页仍可加载（`QuarkPanSearch` 身份）；无 Vue MF 回归问题。
