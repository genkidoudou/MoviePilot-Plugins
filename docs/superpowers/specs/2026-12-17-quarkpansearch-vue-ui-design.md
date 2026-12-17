# QuarkPanSearch Vue 联邦 UI 设计

日期：2026-12-17  
状态：待用户确认规格后进入实现计划  
范围：`plugins.v3/quarkpansearch` + `frontend/quarkpansearch`（MoviePilot V3）  
版本目标：`1.5.0`

## 背景与目标

1.4.0 已完成后端搜索平台化，但配置/详情仍为 VForm + JSON 数据页，观感明显弱于 CloudSubscribe 一类 Vue 联邦插件。用户要求配置页与数据页都提升，并增加左侧侧栏入口，技术选型为完整 Vue 模块联邦（方案 1：精简自研，不移植 CloudSubscribe 全量前端）。

本版目标：

1. `get_render_mode()` 切换为 Vue；配置 / 详情 / 侧栏全页均由联邦组件渲染。
2. 配置页分区卡片化（基础、搜索源、账号/QAS、入库联动、匹配与安全）。
3. 详情页：快捷转存、源/熔断/拉黑状态、转存历史。
4. 侧栏「夸克盘搜」全页工作台（粘贴转存 + 历史 + 状态摘要）。
5. 构建产物进入 `dist/assets`，Release 打进 ZIP；遵守宿主联邦 CSS 不污染主程序的强制规则。

明确不做（本版）：

- CloudSubscribe 多盘 / 洗版 / 签到 / 资源搜片大厅。
- 独立主题皮肤、仪表盘小组件。
- 配置双轨 VForm（切 Vue 后以 Config 为准）。
- 变更后端搜索/转存核心逻辑（仅加 Vue 所需 API 封装）。

## 方案选择

采用 **精简自研 Vue 联邦**（用户选定方案 1）。  
否决：大面积移植 CloudSubscribe 前端；配置 Vue + 详情仍用旧 Page。

## 宿主合同（§1）

### 后端

- `get_render_mode()` → `("vue", "dist/assets")`
- `get_form()` → `([], 默认配置模型)`（不再返回 VForm JSON 树）
- `get_page()` → `[]`（详情由远程 `Page` 渲染）
- `get_sidebar_nav()`（仅启用时）：

```python
[{
    "nav_key": "main",
    "title": "夸克盘搜",
    "icon": "mdi-cloud-search-outline",
    "section": "discovery",
    "permission": "discovery",
    "order": 35,
}]
```

- API：现有接口可保留；Vue 默认走 `/vue/*` 且 `auth: "bear"`。
- 前端通过宿主传入的 `api`、`pluginId`（及侧栏的 `navKey`）发请求；不依赖全局自建客户端绕过实例命名空间。

### 前端

- 源码：`frontend/quarkpansearch/`（Vite + Vue3 + 模块联邦）
- 运行产物：`plugins.v3/quarkpansearch/dist/assets/`（含 `remoteEntry.js`）
- 联邦名：`QuarkPanSearch`
- 暴露：`./Config`、`./Page`、`./AppPage`
- 共享：`vue`、`vuetify`、`vuetify/styles` 均为宿主单例，`generate: false` / `requiredVersion: false`
- **强制 CSS 门禁**：不打包 Vuetify/MDI 全局样式；插件样式挂在 `.plugin-root` 或 scoped；构建后按官方规则检查联邦 CSS

参考：MoviePilot-Frontend `examples/plugin-component`、官方 Plugin Development §8.2、侧栏 FAQ。

## 页面信息架构（§2）

### Config（插件配置）

分区导航 + 卡片表单：

1. **基础**：启用、通知、提交间隔、转存路径、路径含分类片名  
2. **搜索源**：PanSou / SeedHub、地址、并发、超时、重试、熔断  
3. **账号 / QAS**：QAS 地址·Token、夸克 Cookie、扫码、同步 Cookie  
4. **入库联动**：SmartStrm、云解压、预检、立即执行 / 写任务列表  
5. **匹配与安全**：订阅兼容增强、电影丢剧集标题、拉黑 TTL、UserMessage 自动转存  

底部：保存；次要：连通性测试、从 QAS 拉 Cookie。

### Page（插件详情）

- 快捷转存（链接 + 提取码）  
- 运行态（源启用/熔断、拉黑摘要）  
- 历史表（重试 / 清空）

### AppPage（侧栏全页）

- 顶栏：粘贴转存 + 测试  
- 主区：历史（可筛成功/失败）  
- 辅助区：源状态、拉黑最近条目、关键配置只读摘要（改配置回插件配置页）

视觉：跟随宿主 Vuetify 主题；不做独立紫/暗色品牌皮。

## API 与发布（§3）

### Vue API（`auth: "bear"`）

| 路径 | 方法 | 用途 |
| --- | --- | --- |
| `/vue/config` | GET | 读配置模型 |
| `/vue/config` | POST | 保存配置并刷新运行态 |
| `/vue/overview` | GET | 源状态 + 熔断 + 拉黑摘要 + 历史摘要 |
| `/vue/history` | GET | 转存历史（可与现 20 条上限一致） |
| `/vue/transfer` | POST | 快捷/粘贴转存 |
| `/vue/test` | POST | 连通性测试 |
| `/vue/sync_cookie` 等 | POST | 包装现有 sync |
| 扫码 | — | 包装现有 `/quark_qr/*` |

业务仍调用已有 `TransferService`、配置解析、PluginStore；本版不重写搜索/转存内核。

### 发布

1. 构建 frontend → `plugins.v3/quarkpansearch/dist/assets`  
2. 联邦 CSS 检查通过  
3. Release：`quarkpansearch_v1.5.0.zip`（Python + dist）  
4. `package.v3.json`：`QuarkPanSearch` / `1.5.0` / `release: true` + history  

## 成功标准

- 启用插件后：配置页为 Vue Config（分区卡片），详情为 Vue Page，左侧出现「夸克盘搜」。  
- 配置保存、粘贴转存、历史、扫码、测试在 Vue 页可用。  
- 主程序全局样式不被插件联邦 CSS 污染。  
- 市场键仍为 `QuarkPanSearch`；安装后 `remoteEntry.js` 可被宿主加载。

## 实现分期（同一 1.5.0）

1. Scaffold `frontend/quarkpansearch` + vite federation（对齐官方示例）  
2. 后端：`get_render_mode` / 空 form·page / sidebar_nav + `/vue/*` API  
3. Config 五分区 + 保存/测试  
4. Page + AppPage（转存/状态/历史）  
5. 构建产物入库、CSS 门禁、README、package 1.5.0、Release 说明  
