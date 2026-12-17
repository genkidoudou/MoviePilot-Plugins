# Task 4 Brief

**Repo:** E:/workspace/luyanan/MoviePilot-Plugins
**Branch:** feat/quarkpansearch-site-shell

## Constraints
- Bump to 1.3.0 in plugin_version AND package.v3.json
- README site-shell section as in plan (UTF-8 夸克盘搜 / quarkpansearch.local)
- Keep class QuarkPanSearch

## Task text

### Task 4: Docs + version bump 1.3.0

**Files:**
- Modify: `plugins.v3/quarkpansearch/__init__.py` (`plugin_version = "1.3.0"`)
- Modify: `plugins.v3/quarkpansearch/README.md`
- Modify: `package.v3.json`

**Interfaces:** none

- [ ] **Step 1: Bump `plugin_version`**

In `__init__.py`:

```python
    plugin_version = "1.3.0"
```

- [ ] **Step 2: Update README**

After銆岃闃呮€庝箞鐢ㄣ€峴ection (or under 娉ㄦ剰), add:

```markdown
## 绔欑偣澹筹紙鎼滅储 / 璁㈤槄鍕鹃€夛級

鍚敤鎻掍欢鍚庝細娉ㄥ唽铏氭嫙绔欑偣 **澶稿厠鐩樻悳**锛坄quarkpansearch.local`锛夛細

1. 鎵撳紑 **璁剧疆 鈫?绔欑偣**锛屽簲鑳界湅鍒拌绔欙紙杩炴帴娴嬭瘯澶辫触鍙拷鐣ワ級銆?
2. 鍦?**鎼滅储绔欑偣** / **璁㈤槄绔欑偣** 涓嬀閫夈€屽じ鍏嬬洏鎼溿€嶅悗鎵嶄細鍙備笌瀵瑰簲鎼滅储銆?
3. 鏈嬀閫変笖鎼滅储绔欑偣鍒楄〃闈炵┖鏃讹紝鏈彃浠朵笉杩斿洖缁撴灉锛涙悳绱㈢珯鐐逛负绌鸿〃绀哄叏閫夛紝浠嶄細鍙備笌銆?
4. 鍋滅敤鎴栧嵏杞芥彃浠舵椂浼氬垹闄よ铏氭嫙绔欑偣璁板綍銆?

鐪熸妫€绱粛璧?PanSou锛涗笅杞戒粛鎷︽埅涓?QAS 杞瓨銆傚唴寤虹储寮曞櫒瀵硅铏氭嫙绔欑殑鐖彇缁撴灉鍙拷鐣ャ€?
```

Also tweak the opening bullet if it still implies 鈥渁lways mixed in without site selection鈥?

- [ ] **Step 3: Update `package.v3.json`**

Set `"version": "1.3.0"` and add history:

```json
"v1.3.0": "娉ㄥ唽澶稿厠鐩樻悳绔欑偣澹筹細鍙湪鎼滅储绔欑偣/璁㈤槄绔欑偣涓嬀閫夛紱缁撴灉甯︾珯鐐?ID銆?
```

Keep existing history keys.

- [ ] **Step 4: Commit**

```bash
git add plugins.v3/quarkpansearch/__init__.py plugins.v3/quarkpansearch/README.md package.v3.json
git commit -m "chore(quarkpansearch): bump 1.3.0 for site-shell selectable indexer"
```

---

