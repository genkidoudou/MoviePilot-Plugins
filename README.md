# MoviePilot-Plugins（夸克盘搜）

个人维护的 MoviePilot V3 插件仓库。当前插件：

| 插件 | ID | 说明 |
| --- | --- | --- |
| 夸克盘搜 | `QuarkPanSearch` | 搜夸克 → QAS 转存；可同步 Cookie/SmartStrm，转存后由 QAS 生成 STRM |

## 安装

1. MoviePilot 设置 → 插件市场仓库，加入：`https://github.com/genkidoudou/MoviePilot-Plugins`（宿主固定读 **`main`** 分支上的 `package.v3.json`，不要只用 `master`）。
2. 建议填写 GitHub Token，避免匿名限流导致索引拉取失败。
3. 插件市场点刷新/等缓存过期后，搜索「夸克盘搜」安装并启用。插件 ID 必须是 **`QuarkPanSearch`**（与类名一致）；若曾装成小写 `quarkpansearch`，请先卸载再重装，否则点配置会提示「配置加载失败」。
4. **重启 MoviePilot**（搜索源模块与 API 需重启后注册）。

说明：仅把代码 push 到 GitHub **不会**自动出现在市场里；仓库地址要在 `PLUGIN_MARKET` 中，且 `main` 分支要能访问到 `package.v3.json`。当前 MP 默认 `PLUGIN_INSTALL_FROM_RELEASE=true` 时优先装 Release 包；本插件索引未标 `release` 时仍可按源码目录安装。

本地开发可把本仓库路径加入宿主 `PLUGIN_LOCAL_REPO_PATHS`。

## 依赖服务

| 服务 | 用途 | 插件配置项 |
| --- | --- | --- |
| [PanSou](https://github.com/fish2018/pansou) | 搜夸克分享 | `pansou_url` / 可选 Token |
| [quark-auto-save](https://github.com/Cp0204/quark-auto-save) | 执行转存 | `qas_url` + `qas_token` + `savepath` |

quark-auto-save Token：登录 QAS 网页 → 系统配置 → API。  
接口使用方式见 [QAS Wiki](https://github.com/Cp0204/quark-auto-save/wiki/API%E6%8E%A5%E5%8F%A3)：`POST /api/add_task?token=...`、`POST /run_script_now?token=...`。

## 使用

1. 打开 **资源搜索**，关键词搜索；或依赖 **订阅搜索** 自动补全。
2. 结果里会出现站点为「夸克盘搜」的条目（与 BT/PT 混排）。
3. 若界面支持按搜索源筛选，只勾选「夸克盘搜」即可只搜网盘。
4. 点 **下载/保存**（或订阅自动下载）：插件拦截默认下载器，改为提交 QAS 转存到配置的 `savepath`。
5. 订阅场景建议开启插件内「订阅兼容增强」，并让过滤规则能匹配 `WEB-DL` 等兼容标签。

连通性测试：

```text
GET /api/v1/plugin/QuarkPanSearch/test
```

手动转存：

```text
POST /api/v1/plugin/QuarkPanSearch/transfer
{"shareurl":"https://pan.quark.cn/s/xxxx","title":"片名"}
```

## 目录

```text
plugins.v3/quarkpansearch/   # V3 插件
package.v3.json              # 市场索引
tests/v3/quarkpansearch/     # 单测
```
