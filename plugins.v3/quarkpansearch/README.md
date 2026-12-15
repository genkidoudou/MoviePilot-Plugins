# 夸克盘搜 (QuarkPanSearch)

## 做什么

1. 作为 MoviePilot **资源搜索源**，通过 PanSou 返回夸克分享列表（可与 BT/PT 混排，或只选本源）。
2. 监听 `ResourceDownload`：当结果是夸克链接时，**取消默认下载器**，改为调用 quark-auto-save 转存。

## 配置要点

- **PanSou 地址**：容器网络内如 `http://pansou:8085`
- **QAS 地址 / Token**：如 `http://quark-auto-save:5005`，Token 必填（query 参数）
- **夸克转存目录**：对应 QAS `savepath`，例如 `/MoviePilot`
- **立即执行转存**：默认开，走 `/run_script_now`
- **同时写入任务列表**：可选，走 `/api/add_task`
- **提交间隔**：默认 10 秒，防连续点击风控

## 注意

- 安装/更新后需重启 MoviePilot。
- PanSou 通常不返回体积，列表里大小多为 0。
- 只拦截夸克分享链接；普通 BT/PT 下载不受影响。
