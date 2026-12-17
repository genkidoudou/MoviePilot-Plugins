# Task 5 核对清单 — 夸克盘搜站点壳（MoviePilot NAS UI）

在运行中的 MoviePilot 上按下列步骤验证。本清单不依赖自动化；勾选后请把结果记入 `task-5-report.md` 或自行留存。

插件源码：`MoviePilot-Plugins/plugins.v3/quarkpansearch/`  
目标：主机 `app/plugins/quarkpansearch/`（必须是真实文件，不要用 junction/软链接）  
期望版本：**1.3.0**

---

## Step 1：部署

- [ ] 将 `plugins.v3/quarkpansearch/` 下源文件复制到主机 `app/plugins/quarkpansearch/`（覆盖同名文件；不要删除该目录外的无关主机文件）。
- [ ] 确认目标目录内是普通文件（`__init__.py`、`site_shell.py`、`pansou.py`、`qas.py`、`quark_qr.py`、`util.py`、`README.md`），不是指向仓库的 junction。
- [ ] 重启 MoviePilot，或在插件页重新加载插件。
- [ ] 在插件市场 / 插件详情确认运行时版本为 **1.3.0**。

---

## Step 2：启用并找到站点

- [ ] 启用 **夸克盘搜（QuarkPanSearch）** 插件。
- [ ] 打开 **设置 → 站点**。
- [ ] 确认站点列表中存在 **「夸克盘搜」**。
- [ ] 将该站点勾选进 **搜索站点**。
- [ ] 将该站点勾选进 **订阅站点**。

---

## Step 3：搜索矩阵

| 操作 | 期望 | 实测（通过 / 失败 / 未测） |
| --- | --- | --- |
| 仅勾选「夸克盘搜」后搜索 | 有夸克结果；结果站点名为「夸克盘搜」 | 未测 |
| 取消勾选夸克，且仍有其它站点 | 无夸克结果 | 未测 |
| 搜索站点配置为空（全选） | 有夸克结果 | 未测 |
| 下载一条夸克结果 | 走 QAS 转存，不进默认下载器 | 未测 |
| 停用插件 | 站点列表中夸克壳消失（或已删除） | 未测 |

操作细节：

1. **仅勾选夸克盘搜后搜索**  
   搜索站点只保留「夸克盘搜」。用任意关键词搜索。结果应出现夸克分享；每条结果的站点名应为「夸克盘搜」（`TorrentInfo.site`）。

2. **取消勾选夸克且仍有其它站点**  
   搜索站点去掉「夸克盘搜」，至少保留一个其它站点。再搜索：结果中不应出现夸克盘搜站点。

3. **搜索站点配置为空（全选）**  
   将搜索站点配置清空（系统视为全选）。再搜索：应仍有夸克结果。

4. **下载一条夸克结果**  
   在搜索结果中点下载/保存一条夸克链接。应走 quark-auto-save（QAS）转存，而不是进入 MoviePilot 默认下载器。

5. **停用插件**  
   停用夸克盘搜插件。设置 → 站点中「夸克盘搜」应消失或已被删除；搜索/订阅站点勾选中不应再残留该壳。

---

## Step 4：修复提交

- [ ] 若发现 bug：在 `feat/quarkpansearch-site-shell` 上修代码后提交；无 bug 则不必为 Task 5 单独提交。

---

## 本机代理执行情况（无 NAS UI）

| 项 | 状态 |
| --- | --- |
| 核对清单文件 | 已写本文件 |
| 复制到 `E:/workspace/luyanan/MoviePilot/app/plugins/quarkpansearch` | 见 `task-5-report.md` |
| 单元测试 `test_helpers` + `test_site_shell` | 见 `task-5-report.md` |
| NAS 上 Step 1–3 UI 矩阵 | **未执行**（无实机登录） |
