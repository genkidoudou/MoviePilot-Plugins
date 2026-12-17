# 云盘搜 (CloudPanSearch)

展示名 **云盘搜**；运行类名 **`CloudPanSearch`**（目录 `cloudpansearch`，市场键 **`CloudPanSearch`**）。兼容别名 `QuarkPanSearch` / `quarkpansearch` / `cloudpansearch` 仍指向同一类。版本 **1.5.15**。当前以夸克 + QAS 为主，命名留出多网盘扩展空间。

> **大小写**：宿主 `form`/`page` 按**类名精确匹配**。安装清单与打开配置时必须用 **`CloudPanSearch`**，不要用小写 `cloudpansearch`，否则会报「插件不存在或未加载」。

## 前端

前端源码：`frontend/cloudpansearch/`。本地构建：

```bash
cd frontend/cloudpansearch
npm install
npm run build
```

产物写入 `plugins.v3/cloudpansearch/dist/assets/remoteEntry.js`（Release ZIP 需包含该目录）。同步到本地 MoviePilot 后请重载插件。

**更新后仍像旧 UI？** 宿主可能缓存 `remoteEntry.js`。请确认插件版本为 **1.5.15+**，并对页面 **硬刷新（Ctrl+F5）**；必要时清站点 Service Worker / 缓存后再开。

## 站点壳

启用插件后会注册虚拟站点 **云盘搜**（`cloudpansearch.local`；旧域 `quarkpansearch.local` 会自动迁移）。**未勾选该站时，本插件不参与资源搜索 / 订阅搜索**（搜索站点列表为空表示全选，仍会参与）。

## API

手动同步 Cookie：`POST /api/v1/plugin/CloudPanSearch/sync_cookie`  
手动同步 SmartStrm：`POST /api/v1/plugin/CloudPanSearch/sync_smartstrm`  
手动同步云解压：`POST /api/v1/plugin/CloudPanSearch/sync_auto_unarchive`

## 本地开发注意

- **运行时目录**：MoviePilot 真正加载的是宿主 `app/plugins/cloudpansearch`（安装后也可能有 `config/plugins/` 副本）。改本仓库 `plugins.v3` 后需复制到 `app/plugins` 并重启，仅改仓库或 junction 往往不生效。
- 从旧版 `quarkpansearch` / `QuarkPanSearch` 升级：卸载旧插件后安装 **CloudPanSearch**，或把安装清单 ID 改成 **`CloudPanSearch`** 并换目录为 `cloudpansearch`。

## 身份约定

- 目录名：`plugins.v3/cloudpansearch/`
- 运行类名：**`CloudPanSearch`**；别名 `QuarkPanSearch` / `quarkpansearch` / `cloudpansearch` 仍指向同一类
- 市场索引键：`CloudPanSearch`（`package.v3.json` 顶层键）
- 索引 `"release": true`：宿主优先下载 GitHub Release 包 `cloudpansearch_v*.zip`（zip 内含 `cloudpansearch/` 目录）

日常更新：发布后在 MoviePilot → 插件市场对「云盘搜」点 **更新** 或 **卸载后重装**。不要同时保留本地旧副本。
若更新后仍是旧行为：多半是代理缓存了旧 GitHub 包，请清 Clash/代理对 `github.com` / `githubusercontent.com` 的缓存后再从市场重装。
