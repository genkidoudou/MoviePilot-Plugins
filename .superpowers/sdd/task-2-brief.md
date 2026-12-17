# Task 2 Brief

**Repo:** E:/workspace/luyanan/MoviePilot-Plugins
**Branch:** feat/quarkpansearch-site-shell
**Work dir:** E:/workspace/luyanan/MoviePilot-Plugins

## Global Constraints
- Domain: quarkpansearch.local; URL: http://quarkpansearch.local/; name: 夸克盘搜; indexer id: quarkpansearch
- No host core changes; no auto-write IndexerSites/RssSites on enable
- No _site_id => do not search (later task); Prefer UTF-8
- If __init__.py is locked/garbled, edit via copy then replace

## Prior task interfaces (use these)
- from .site_shell import SITE_DOMAIN, SITE_URL, build_indexer_dict, build_site_row
- Existing plugin SITE_NAME constant (must be 夸克盘搜)

## Dirty working tree note
plugins.v3/quarkpansearch/__init__.py may have uncommitted local edits unrelated to this feature. Integrate carefully: keep those edits if they are UTF-8 fixes; do not revert unrelated work. Only commit Task 2 related changes if possible, or include necessary UTF-8 restoration of the same file in the Task 2 commit with a clear message.

## Task text from plan

### Task 2: Register / unregister site shell in plugin lifecycle

**Files:**
- Modify: `plugins.v3/quarkpansearch/__init__.py` (class fields, `init_plugin`, `stop_service`; add private methods `_ensure_site_shell`, `_teardown_site_shell`, `_read_indexer_site_ids`)
- Optionally extend: `tests/v3/quarkpansearch/test_site_shell.py` only if extracting more pure logic 鈥?host calls stay in plugin and are verified manually on NAS

**Interfaces:**
- Consumes: `site_shell.build_indexer_dict`, `build_site_row`, `SITE_DOMAIN`, `SITE_NAME` (existing)
- Produces: instance `_site_id: Optional[int]`; methods below

- [ ] **Step 1: Add instance field**

Near other class attributes (`_pansou_refresh = False` area), add:

```python
    _site_id = None  # Optional[int]: 绔欑偣搴撴暣鍨?id
```

- [ ] **Step 2: Implement host helpers on the plugin class**

Add methods (place above `search_torrents`):

```python
    def _read_indexer_site_ids(self) -> List[int]:
        """璇诲彇绯荤粺鎼滅储绔欑偣鍕鹃€夛紱澶辫触瑙嗕负鍏ㄩ€夛紙绌哄垪琛級銆?""
        try:
            from app.application.configuration import get_configured_system_config
            from app.schemas.types import SystemConfigKey

            raw = get_configured_system_config().get(SystemConfigKey.IndexerSites) or []
            out: List[int] = []
            for item in raw:
                try:
                    out.append(int(item))
                except (TypeError, ValueError):
                    continue
            return out
        except Exception as exc:
            logger.warning(f"銆恵self.plugin_name}銆戣鍙?IndexerSites 澶辫触锛屾寜鍏ㄩ€夊鐞? {exc}")
            return []

    def _ensure_site_shell(self) -> None:
        """娉ㄥ唽 indexer + 纭繚绔欑偣搴撴湁璁板綍锛岀紦瀛?_site_id銆?""
        from .site_shell import SITE_DOMAIN, build_indexer_dict, build_site_row

        self._site_id = None
        try:
            from app.sdk.network import SitesHelper

            SitesHelper().add_indexer(SITE_DOMAIN, build_indexer_dict(SITE_NAME))
        except Exception as exc:
            logger.warning(f"銆恵self.plugin_name}銆慳dd_indexer 澶辫触: {exc}")

        try:
            from app.sdk._legacy.site import SiteOper
        except ImportError:
            try:
                from app.db.oper.site import SiteOper  # type: ignore
            except ImportError:
                logger.warning(f"銆恵self.plugin_name}銆戞棤娉曞鍏?SiteOper锛岀珯鐐瑰３鏈惤搴?)
                return

        try:
            oper = SiteOper()
            existing = oper.get_by_domain(SITE_DOMAIN)
            if existing is None:
                ok, msg = oper.add(**build_site_row(SITE_NAME))
                if not ok:
                    logger.warning(f"銆恵self.plugin_name}銆戞柊澧炵珯鐐瑰け璐? {msg}")
                existing = oper.get_by_domain(SITE_DOMAIN)
            else:
                # 澶嶇敤宸叉湁璁板綍锛岀籂姝ｅ睍绀哄悕 / url
                try:
                    oper.update(
                        int(existing.id),
                        {"name": SITE_NAME, "url": build_site_row(SITE_NAME)["url"], "is_active": True},
                    )
                    existing = oper.get_by_domain(SITE_DOMAIN) or existing
                except Exception as exc:
                    logger.debug(f"銆恵self.plugin_name}銆戝埛鏂扮珯鐐硅澶辫触锛堝彲蹇界暐锛? {exc}")
            if existing is not None and getattr(existing, "id", None) is not None:
                self._site_id = int(existing.id)
                logger.info(
                    f"銆恵self.plugin_name}銆戠珯鐐瑰３灏辩华 id={self._site_id} domain={SITE_DOMAIN}"
                )
            else:
                logger.warning(f"銆恵self.plugin_name}銆戠珯鐐瑰３鏃?id锛屾悳绱㈠皢涓嶅弬涓?)
        except Exception as exc:
            logger.warning(f"銆恵self.plugin_name}銆戠珯鐐瑰簱鎿嶄綔澶辫触: {exc}")

    def _remove_site_id_from_configs(self, site_id: int) -> None:
        try:
            from app.application.configuration import get_configured_system_config
            from app.schemas.types import SystemConfigKey

            config = get_configured_system_config()
            for key in (
                SystemConfigKey.IndexerSites,
                SystemConfigKey.MusicIndexerSites,
                SystemConfigKey.RssSites,
                SystemConfigKey.MusicRssSites,
            ):
                selected = list(config.get(key) or [])
                if site_id in selected:
                    config.set(key, [x for x in selected if x != site_id])
        except Exception as exc:
            logger.warning(f"銆恵self.plugin_name}銆戞竻鐞嗙珯鐐瑰嬀閫夐厤缃け璐? {exc}")

    def _teardown_site_shell(self) -> None:
        """鍋滅敤鏃跺垹闄ょ珯鐐瑰簱璁板綍骞舵竻鐞嗗嬀閫夛紱indexer 鏃犲垹闄?API 鍒欎粎涓嶅啀娉ㄥ唽銆?""
        from .site_shell import SITE_DOMAIN

        site_id = self._site_id
        self._site_id = None
        try:
            from app.sdk.network import SitesHelper

            helper = SitesHelper()
            remover = getattr(helper, "remove_indexer", None) or getattr(
                helper, "delete_indexer", None
            )
            if callable(remover):
                remover(SITE_DOMAIN)
        except Exception as exc:
            logger.debug(f"銆恵self.plugin_name}銆戠Щ闄?indexer 閰嶇疆澶辫触锛堝彲蹇界暐锛? {exc}")

        try:
            from app.sdk._legacy.site import SiteOper
        except ImportError:
            try:
                from app.db.oper.site import SiteOper  # type: ignore
            except ImportError:
                return
        try:
            oper = SiteOper()
            row = oper.get_by_domain(SITE_DOMAIN)
            if row is not None and getattr(row, "id", None) is not None:
                sid = int(row.id)
                oper.delete(sid)
                self._remove_site_id_from_configs(sid)
                logger.info(f"銆恵self.plugin_name}銆戝凡鍒犻櫎绔欑偣澹?id={sid}")
            elif site_id is not None:
                self._remove_site_id_from_configs(int(site_id))
        except Exception as exc:
            logger.warning(f"銆恵self.plugin_name}銆戝垹闄ょ珯鐐瑰３澶辫触: {exc}")
```

If the working tree鈥檚 `__init__.py` is mojibake/locked: copy to a temp file, apply patches, then replace the locked file (same approach used previously with `__init__.py.fixed`).

- [ ] **Step 3: Call ensure/teardown from lifecycle**

At end of `init_plugin`, after other sync work when enabled 鈥?and always clear when disabled:

```python
        if self._enabled:
            self._ensure_site_shell()
        else:
            self._teardown_site_shell()
```

Replace `stop_service`:

```python
    def stop_service(self) -> None:
        """鍋滅敤鏃舵媶闄ょ珯鐐瑰３銆?""
        self._teardown_site_shell()
```

- [ ] **Step 4: Smoke-check imports (syntax)**

Run:

```bash
python -c "import ast; ast.parse(open('plugins.v3/quarkpansearch/__init__.py', encoding='utf-8').read()); print('ok')"
python -m unittest tests.v3.quarkpansearch.test_site_shell -v
```

Expected: `ok` and tests PASS.

- [ ] **Step 5: Commit**

```bash
git add plugins.v3/quarkpansearch/__init__.py
git commit -m "feat(quarkpansearch): register virtual site shell on enable"
```

---

