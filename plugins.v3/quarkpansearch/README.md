# 夸克盘搜 (QuarkPanSearch)

## 做什么

1. 作为 MoviePilot **资源搜索源**，通过 PanSou 返回夸克分享列表。需在 **搜索站点** 中勾选「夸克盘搜」才会参与（可与 BT/PT 混排，或只选本源）。
2. **订阅搜索**同样会调用本插件；命中后自动下载走同一套转存逻辑。
3. 监听 `ResourceDownload`：当结果是夸克链接时，**取消默认下载器**，改为调用 quark-auto-save 转存。

## 配置要点

- **PanSou 地址**：容器网络内如 `http://pansou:8085`
- **QAS 地址 / Token**：如 `http://quark-auto-save:5005`，Token 必填（query 参数）
- **夸克 Cookie**：配置页内点「获取登录二维码」→ 用**夸克 App**扫一扫 → 自动写入并同步 QAS。  
  扫码后若配置框仍空：到「查看数据」点 **从 QAS 拉取 Cookie**（也会在空保存时自动从 QAS/备份恢复）。  
  也可手动粘贴；多账号换行，第一行用于转存。  
  说明：这里拿的是**网页 Cookie（QAS 转存用）**，不是 SmartStrm「夸克网盘 TV」驱动的 Token。
- **SmartStrm（方案 A）**：填 Webhook + 任务名（可选路径映射），开启同步后写入 QAS `plugins.smartstrm`。**本插件不直接调 Webhook**；转存成功后由 QAS 的 smartstrm 插件触发 STRM。
- **云解压（auto_unarchive）**：分享是 zip/rar/7z 时开启「转存后自动解压」。本插件会：① 保存时把全局参数写入 QAS `plugins.auto_unarchive`；② 每次转存在任务 `addition` 里启用解压（默认只影响本插件提交的任务；「QAS 全局云解压」才会波及其它任务）。**需夸克 SVIP**。
- **夸克转存根目录**：对应 QAS `savepath` 前缀，例如 `/MoviePilot`；SmartStrm 任务扫描路径需覆盖该目录。
- **目录含分类与片名**：默认开；优先用 MoviePilot `classify_media` + 目录分类规则，路径形如 `/MoviePilot/电视剧/动漫/斗破苍穹 (2017)`；无识别时再按标题推断
- **订阅兼容增强**：默认开；为网盘结果补齐估算做种数、体积、FREE 与画质标签（默认 `WEB-DL 1080p`），避免订阅优先级/筛选规则因 `size=0`/`seeders=0`/缺画质词整批刷掉
- **立即执行转存**：默认开，走 `/run_script_now`
- **同时写入任务列表**：可选，走 `/api/add_task`
- **转存前预检分享**：默认开，先调 `/get_share_detail`；失效/不存在直接失败，不跑整轮转存
- **提交间隔**：默认 10 秒，防连续点击风控

## 订阅怎么用

1. 插件启用且 PanSou / QAS 配置可用。
2. MoviePilot 开启订阅搜索（定时或手动补全）。
3. 订阅过滤规则建议包含 `WEB-DL` 或你在「订阅兼容标签」里填的词；若规则只认 `BluRay/Remux`，网盘结果仍会被刷掉，可给该订阅换更宽松的规则组。
4. 命中后自动下载 → 插件拦截 → QAS 转存到「根目录/分类/片名」。
5. 订阅站点恢复搜索（`pending_site_ids`）时，宿主可能暂时跳过插件源；新一轮完整搜索会再次包含本插件。

## 站点壳（搜索 / 订阅勾选）

启用插件后会注册虚拟站点 **夸克盘搜**（`quarkpansearch.local`）：

1. 打开 **设置 → 站点**，应能看到该站（连接测试失败可忽略）。
2. 在 **搜索站点** / **订阅站点** 中勾选「夸克盘搜」后才会参与对应搜索。
3. 未勾选且搜索站点列表非空时，本插件不返回结果；搜索站点为空表示全选，仍会参与。
4. 在插件配置中关闭启用（或卸载）会删除该虚拟站点记录；仅重载/`stop_service` 不会拆除站点，勾选会保留。

真正检索仍走 PanSou；下载仍拦截为 QAS 转存。内建索引器对该虚拟站的爬取结果可忽略。

## Cookie 说明

| 组件 | 是否需要夸克 Cookie | 本插件如何处理 |
| --- | --- | --- |
| **QAS** | 需要（转存/预检） | 插件保存后自动 `POST /update` 写入 |
| **官方 PanSou** | 不需要（只搜公开分享） | 无需同步；若用第三方「失效过滤/一键转存」扩展，仍以该扩展自己的 Cookie 为准 |

手动同步 Cookie：`POST /api/v1/plugin/quarkpansearch/sync_cookie`  
手动同步 SmartStrm：`POST /api/v1/plugin/quarkpansearch/sync_smartstrm`  
手动同步云解压：`POST /api/v1/plugin/quarkpansearch/sync_auto_unarchive`

## SmartStrm 方案 A（推荐）

```text
PanSou 搜链 → 本插件转存到 QAS →（可选云解压）→ QAS smartstrm 插件 → SmartStrm 生成 .strm → Emby 入库
```

1. SmartStrm 建好存储与任务（任务扫描根路径要盖住本插件转存目录，如 `/MoviePilot`）。
2. 复制 SmartStrm「系统设置 → Webhook」地址。
3. 在本插件填写 Webhook、任务名（如 `tv,movie`）；OpenList 挂夸克时再填路径映射（如 `/quark:/`）。
4. 保存配置 → 自动写入 QAS；之后每次转存成功，QAS 会按本次 `savepath` 触发 STRM。

## 注意

- **运行时目录**：MoviePilot 真正加载的是宿主 `app/plugins/quarkpansearch`（安装后也可能有 `config/plugins/` 副本）。改本仓库 `plugins.v3` 后需复制到 `app/plugins` 并重启，仅改仓库或 junction 往往不生效。
- 安装/更新后需重启 MoviePilot（或确保热重载到最新版本）。
- Cookie 等同网盘登录态，请勿泄漏；插件配置与 QAS Token 都要保管好。
- PanSou 通常不返回真实体积；开启订阅增强后列表里会显示估算大小，仅用于过规则，不代表网盘实际容量。
- 只拦截夸克分享链接；普通 BT/PT 下载不受影响。
- 预检失败时下载结果会提示「分享预检失败」，可换一条有效链接再下。
- 转存成功后插件会 `cancel` 默认下载器，并在 `reason` 写入 `PLUGIN_HANDLED:` 前缀；需配合主程序识别该前缀，否则界面会误报「任务添加失败」（本地 MoviePilot 已打补丁）。

## 插件 ID（重要）

- 目录名：`plugins.v3/quarkpansearch/`
- 运行类名 / 市场索引键 / 安装身份：统一为 **`quarkpansearch`**（与本机 PluginIdentity 一致，配置页才能打开）
- 索引 `"release": true`：宿主优先下载 GitHub Release 包 `quarkpansearch_v*.zip`（zip 内含 `quarkpansearch/` 目录）
日常更新：发布后在 MoviePilot → 插件市场对「夸克盘搜」点 **更新** 或 **卸载后重装**。不要同时保留本地旧副本。
若更新后仍是旧行为：多半是代理缓存了旧 GitHub 包，请清 Clash/代理对 `github.com` / `githubusercontent.com` 的缓存后再从市场重装。
