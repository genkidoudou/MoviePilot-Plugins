# Task 5 Brief — Manual verification checklist

### Task 5: Manual verification on running MoviePilot (NAS)

**Files:** none (deploy + UI)

- [ ] **Step 1: Deploy**

Copy `plugins.v3/quarkpansearch/*` to host `app/plugins/quarkpansearch/` (real files, not junction). Restart MoviePilot or reload plugins. Confirm market/runtime version shows **1.3.0**.

- [ ] **Step 2: Enable + find site**

Enable QuarkPanSearch 鈫?璁剧疆 鈫?绔欑偣 鈫?纭銆屽じ鍏嬬洏鎼溿€嶅瓨鍦ㄣ€傚嬀閫夎繘鎼滅储绔欑偣涓庤闃呯珯鐐广€?

- [ ] **Step 3: Search matrix**

| 鎿嶄綔 | 鏈熸湜 |
| --- | --- |
| 浠呭嬀閫夊じ鍏嬬洏鎼滃悗鎼滅储 | 鏈夊じ鍏嬬粨鏋滐紱缁撴灉绔欑偣鍚嶄负澶稿厠鐩樻悳 |
| 鍙栨秷鍕鹃€夊じ鍏嬩笖浠嶆湁鍏跺畠绔欑偣 | 鏃犲じ鍏嬬粨鏋?|
| 鎼滅储绔欑偣閰嶇疆涓虹┖锛堝叏閫夛級 | 鏈夊じ鍏嬬粨鏋?|
| 涓嬭浇涓€鏉″じ鍏嬬粨鏋?| 璧?QAS 杞瓨锛屼笉杩涢粯璁や笅杞藉櫒 |
| 鍋滅敤鎻掍欢 | 绔欑偣鍒楄〃涓じ鍏嬪３娑堝け锛堟垨宸插垹闄わ級 |

- [ ] **Step 4: Commit any fixups** only if bugs found; otherwise done.

---

## Spec coverage (self-review)

| Spec requirement | Task |
| --- | --- |
| add_indexer + SiteOper row + cache id | Task 2 |
| Search self-filter / empty=all / no id 鈬?no search | Task 1 + 3 |
| `TorrentInfo.site` set | Task 3 |
| Teardown delete site + clean configs | Task 2 |
| Reuse existing domain conflict | Task 2 `_ensure_site_shell` |
| README + no auto IndexerSites write | Task 4 |
| QAS / download unchanged | (no task 鈥?leave code) |
| Manual selectable UI check | Task 5 |

No placeholders remaining. Types consistent: `_site_id: Optional[int]`, `selected_site_ids: List[int]`.


## Session note
Controller cannot assume NAS UI access. Produce:
1. A deploy/verify checklist markdown under .superpowers/sdd/task-5-checklist.md
2. Copy plugin files to local MoviePilot app/plugins/quarkpansearch if that path exists (E:/workspace/luyanan/MoviePilot/app/plugins/quarkpansearch) for local deploy readiness
3. Re-run unit tests
4. Do NOT push to remote
5. Report status DONE_WITH_CONCERNS if NAS UI matrix not executed, listing exact steps for the user

Commit only if you add a tracked file (prefer not committing checklist under .superpowers). Optional: add nothing to git if only .superpowers artifacts.
