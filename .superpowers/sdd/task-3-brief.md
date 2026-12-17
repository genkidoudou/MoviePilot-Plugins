# Task 3 Brief

**Repo:** E:/workspace/luyanan/MoviePilot-Plugins
**Branch:** feat/quarkpansearch-site-shell
**Work dir:** E:/workspace/luyanan/MoviePilot-Plugins

## Global Constraints
- Empty IndexerSites => all; no _site_id => do not search
- Domain quarkpansearch.local; display 夸克盘搜
- Do not bump to 1.3.0 in this task
- Keep QuarkPanSearch class name, _normalize_pubdate, QR without enable gate

## Prior interfaces
- should_participate_search from .site_shell
- self._site_id, self._read_indexer_site_ids() already exist from Task 2
- SITE_NAME constant

## Task text from plan

### Task 3: Wire search filter + `TorrentInfo.site`

**Files:**
- Modify: `plugins.v3/quarkpansearch/__init__.py` (`search_torrents`, `_build_torrent_info`)

**Interfaces:**
- Consumes: `should_participate_search`, `_read_indexer_site_ids`, `_site_id`, `SITE_NAME`
- Produces: search respects site selection; torrents carry integer `site`

- [ ] **Step 1: Update `search_torrents` gate**

Replace the early return:

```python
        if site or not keyword or not self.get_state():
            return []
```

with:

```python
        from .site_shell import should_participate_search

        selected_ids = self._read_indexer_site_ids()
        if not should_participate_search(
            enabled=self.get_state(),
            keyword=keyword or "",
            site=site if isinstance(site, dict) else None,
            site_id=self._site_id,
            selected_site_ids=selected_ids,
            site_name=SITE_NAME,
        ):
            return []
```

Keep page>0 early return and PanSou body unchanged.

- [ ] **Step 2: Stamp `site` on `TorrentInfo`**

In `_build_torrent_info`, add `site=self._site_id` to the `TorrentInfo(...)` constructor (alongside existing `site_name=SITE_NAME`).

Example fragment:

```python
            return TorrentInfo(
                site=self._site_id,
                site_name=SITE_NAME,
                site_cookie=None,
                # ... remainder unchanged ...
            )
```

- [ ] **Step 3: Re-run unit tests + parse check**

```bash
python -m unittest tests.v3.quarkpansearch.test_helpers tests.v3.quarkpansearch.test_site_shell -v
python -c "import ast; ast.parse(open('plugins.v3/quarkpansearch/__init__.py', encoding='utf-8').read()); print('ok')"
```

Expected: PASS / `ok`.

- [ ] **Step 4: Commit**

```bash
git add plugins.v3/quarkpansearch/__init__.py
git commit -m "feat(quarkpansearch): filter search by site shell and set TorrentInfo.site"
```

---

