# QuarkPanSearch Vue Federation UI (1.5.0) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace VForm/JSON pages with Vue module-federation Config, Page, and sidebar AppPage for QuarkPanSearch, while keeping 1.4.0 backend search/transfer behavior.

**Architecture:** Scaffold `frontend/quarkpansearch` from MoviePilot-Frontend plugin-component example (federation name `QuarkPanSearch`). Build into `plugins.v3/quarkpansearch/dist/assets`. Backend switches `get_render_mode` to vue, returns empty form/page trees, registers sidebar nav, and adds thin `/vue/*` bear-auth APIs wrapping existing config/TransferService/store.

**Tech Stack:** Vue 3, Vite 5, `@module-federation/vite`, Vuetify 3 (shared from host), MoviePilot V3 plugin APIs.

**Spec:** `docs/superpowers/specs/2026-12-17-quarkpansearch-vue-ui-design.md`

## Global Constraints

- Version **1.5.0**; package key **`QuarkPanSearch`**; `release: true`
- `get_render_mode()` → `("vue", "dist/assets")`
- Federation exposes: `./Config`, `./Page`, `./AppPage` (no Dashboard required this release)
- Do **not** ship `vuetify/styles` generated CSS into plugin assets; filter `.v-` / `.mdi-` rules; styles under `.plugin-root` or scoped only
- Frontend calls `props.api` + `props.pluginId` only
- Do not rewrite search/transfer core; only add Vue API façades
- Sidebar: one entry `nav_key=main`, `section=discovery`, title `夸克盘搜`
- Prefer UTF-8; surgical edits to large `__init__.py` or extract `handlers/vue_api.py` if cleaner
- Test: `python -m unittest discover -s tests/v3/quarkpansearch -v` must stay green; add API unit tests with fakes

## File Structure

| File | Responsibility |
| --- | --- |
| `frontend/quarkpansearch/package.json` | Frontend deps + scripts |
| `frontend/quarkpansearch/vite.config.js` | Federation + CSS filter; `outDir` → plugin `dist` |
| `frontend/quarkpansearch/src/components/Config.vue` | Partitioned config UI |
| `frontend/quarkpansearch/src/components/Page.vue` | Plugin detail UI |
| `frontend/quarkpansearch/src/components/AppPage.vue` | Sidebar full page |
| `frontend/quarkpansearch/src/api/client.js` | Thin wrappers around `props.api` |
| `frontend/quarkpansearch/src/composables/usePluginApi.js` | Shared load/save/overview helpers |
| `plugins.v3/quarkpansearch/dist/assets/*` | Built remoteEntry + chunks (committed or CI-produced; must exist for runtime) |
| `plugins.v3/quarkpansearch/handlers/vue_api.py` | Overview/config/history façades (optional extract) |
| `plugins.v3/quarkpansearch/__init__.py` | render_mode, sidebar, register `/vue/*` |
| `tests/v3/quarkpansearch/test_vue_api.py` | Host-free tests for vue façades |
| `package.v3.json` / `README.md` | 1.5.0 + Vue notes |

**Build outDir note:** Configure Vite so build lands in `plugins.v3/quarkpansearch/dist` with `assets/remoteEntry.js` path matching host expectation (`dist/assets/remoteEntry.js` relative to plugin root). Align `filename: 'assets/remoteEntry.js'` with official example.

---

### Task 1: Frontend scaffold + federation build smoke

**Files:**
- Create: `frontend/quarkpansearch/package.json`
- Create: `frontend/quarkpansearch/vite.config.js`
- Create: `frontend/quarkpansearch/index.html`, `src/main.js`, `src/App.vue` (local dev only)
- Create: stub `src/components/{Config,Page,AppPage}.vue` (minimal `.plugin-root` shell)
- Create: `plugins.v3/quarkpansearch/dist/assets/.gitkeep` until first build

**Interfaces:**
- Produces: `npm run build` emits `plugins.v3/quarkpansearch/dist/assets/remoteEntry.js`

- [ ] **Step 1: Create package.json** based on official example, name `quarkpansearch-frontend`, scripts `dev`/`build`. Dependencies: `vue`, `vuetify@3.7.x`; dev: `vite@5`, `@vitejs/plugin-vue`, `@module-federation/vite`. No echarts unless needed.

- [ ] **Step 2: Create vite.config.js**

```javascript
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { federation } from '@module-federation/vite'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const pluginDist = path.resolve(__dirname, '../../plugins.v3/quarkpansearch/dist')

export default defineConfig({
  plugins: [
    vue(),
    federation({
      name: 'QuarkPanSearch',
      filename: 'assets/remoteEntry.js',
      exposes: {
        './Config': './src/components/Config.vue',
        './Page': './src/components/Page.vue',
        './AppPage': './src/components/AppPage.vue',
      },
      dts: false,
      shared: {
        vue: { requiredVersion: false, import: false },
        vuetify: { requiredVersion: false, import: false, singleton: true },
        'vuetify/styles': { requiredVersion: false, import: false, singleton: true },
      },
    }),
  ],
  build: {
    target: 'esnext',
    minify: false,
    cssCodeSplit: true,
    outDir: pluginDist,
    emptyOutDir: true,
  },
  css: {
    postcss: {
      plugins: [
        {
          postcssPlugin: 'vuetify-filter',
          Root(root) {
            const sourcePath = root.source?.input?.file?.replaceAll('\\', '/') || ''
            if (
              sourcePath.includes('/node_modules/vuetify/') ||
              sourcePath.includes('/node_modules/@mdi/')
            ) {
              root.nodes = []
              return
            }
            root.walkRules((rule) => {
              if (
                rule.selector &&
                (rule.selector.includes('.v-') || rule.selector.includes('.mdi-'))
              ) {
                rule.remove()
              }
            })
          },
        },
      ],
    },
  },
  server: { port: 5002, cors: true, origin: 'http://localhost:5002' },
})
```

- [ ] **Step 3: Stub components** each render:

```vue
<template>
  <div class="plugin-root pa-4">
    <div class="text-h6">QuarkPanSearch {{ label }}</div>
    <div class="text-caption">pluginId={{ pluginId }}</div>
  </div>
</template>
<script setup>
defineProps({
  api: { type: Object, default: () => ({}) },
  pluginId: { type: String, default: '' },
  navKey: { type: String, default: 'main' },
})
const label = '...' // Config | Page | AppPage
</script>
```

- [ ] **Step 4: npm install && npm run build** in `frontend/quarkpansearch`

Expected: `plugins.v3/quarkpansearch/dist/assets/remoteEntry.js` exists.

- [ ] **Step 5: Commit**

```bash
git add frontend/quarkpansearch plugins.v3/quarkpansearch/dist
git commit -m "feat(quarkpansearch): scaffold Vue federation frontend"
```

---

### Task 2: Backend render_mode + sidebar + vue API façades

**Files:**
- Create: `plugins.v3/quarkpansearch/handlers/vue_api.py` (or methods on plugin)
- Modify: `plugins.v3/quarkpansearch/__init__.py`
- Test: `tests/v3/quarkpansearch/test_vue_api.py`

**Interfaces:**
- Produces:
  - `get_render_mode() -> ("vue", "dist/assets")`
  - `get_form() -> ([], defaults_dict)`
  - `get_page() -> []`
  - `get_sidebar_nav() -> list[dict]` as spec
  - Pure helpers testable without FastAPI:
    - `build_vue_overview(*, circuit, store, enabled_sources, history) -> dict`
    - `normalize_vue_config_payload(raw: dict) -> dict` (whitelist known keys)

API routes to register (`auth: "bear"`):

- `GET /vue/config` → current config model  
- `POST /vue/config` → update_config + init_plugin refresh  
- `GET /vue/overview` → sources/circuit/blacklist/history summary  
- `GET /vue/history` → history list  
- `POST /vue/transfer` → TransferService  
- `POST /vue/test` → existing test  
- `POST /vue/sync_cookie`, `POST /vue/pull_cookie` → existing  

- [ ] **Step 1: Write failing tests** for `build_vue_overview` (cooling source marked; blacklist count) and sidebar dict shape helper.

- [ ] **Step 2: Run — expect FAIL**

- [ ] **Step 3: Implement façades + wire `__init__.py`** (`get_render_mode` staticmethod/classmethod as host expects; mirror other V3 vue plugins).

- [ ] **Step 4: Run discover — expect PASS**

- [ ] **Step 5: Commit** `feat(quarkpansearch): add vue render mode, sidebar, and vue APIs`

---

### Task 3: Config.vue five sections + save/test

**Files:**
- Modify: `frontend/quarkpansearch/src/components/Config.vue`
- Create: `frontend/quarkpansearch/src/composables/usePluginApi.js`
- Create: `frontend/quarkpansearch/src/config/sections.js` (section meta + field lists)

**UI requirements (exact sections from spec):**
1. 基础  
2. 搜索源  
3. 账号 / QAS  
4. 入库联动  
5. 匹配与安全  

- Load on mount: `GET plugin/${pluginId}/vue/config`  
- Save: `POST .../vue/config` with full model  
- Actions: test, pull_cookie, sync_cookie  
- Use Vuetify `v-tabs` or `v-list` + `v-window` for sections; wrap in `.plugin-root`  
- Do not import `vuetify/styles`

- [ ] **Step 1: Implement sections.js field map** keyed to existing backend config keys (`enabled`, `pansou_url`, `enabled_sources`, …).

- [ ] **Step 2: Implement Config.vue** with load/save snackbar feedback.

- [ ] **Step 3: Rebuild** `npm run build`

- [ ] **Step 4: Manual checklist note** in report: open plugin config in MP after copying dist.

- [ ] **Step 5: Commit** `feat(quarkpansearch): implement Vue Config partitions`

---

### Task 4: Page.vue + AppPage.vue

**Files:**
- Modify: `frontend/quarkpansearch/src/components/Page.vue`
- Modify: `frontend/quarkpansearch/src/components/AppPage.vue`
- Optionally: `src/components/parts/{TransferForm,HistoryTable,SourceStatus}.vue` shared

**Page:** transfer form → overview status → history table (retry via existing page_retry or vue/transfer).  
**AppPage:** wider layout; same data; filter chips for ok/fail; link text “去插件配置” is informational only.

- [ ] **Step 1: Shared parts** for transfer + history + status.

- [ ] **Step 2: Wire Page + AppPage to `/vue/overview`, `/vue/history`, `/vue/transfer`.

- [ ] **Step 3: Rebuild**

- [ ] **Step 4: Commit** `feat(quarkpansearch): implement Vue Page and AppPage`

---

### Task 5: QR login in Config + polish + CSS gate

**Files:**
- Modify: Config.vue account section — embed QR flow calling existing `/quark_qr/start` + poll (or vue wrappers)
- Add: `frontend/quarkpansearch/scripts/check-federation-css.mjs` (or call repo script if present) that fails if built CSS contains global `.v-` rules from node_modules patterns / forbids `__federation_shared_vuetify/styles`

- [ ] **Step 1: QR dialog** in account section (start/poll/apply cookie).

- [ ] **Step 2: Run CSS check on `dist/assets/*.css`**

- [ ] **Step 3: Rebuild + commit** `feat(quarkpansearch): vue QR login and federation css check`

---

### Task 6: Docs, package 1.5.0, remove dead VForm tree if safe

**Files:**
- Modify: `plugins.v3/quarkpansearch/__init__.py` — `plugin_version = "1.5.0"`; delete or stop registering massive VForm in `get_form` (already returns `[]`)
- Modify: `package.v3.json` — version 1.5.0 + history  
- Modify: `README.md` — Vue UI, sidebar, build instructions (`cd frontend/quarkpansearch && npm i && npm run build`)

History line:

`v1.5.0`: `Vue 联邦 UI：分区配置页、详情页与侧栏「夸克盘搜」全页；构建产物进入 dist/assets。`

- [ ] **Step 1: Bump versions + README**

- [ ] **Step 2: Run** `python -m unittest discover -s tests/v3/quarkpansearch -v` → all PASS

- [ ] **Step 3: Ensure dist/assets/remoteEntry.js is tracked** (or document CI must build before release)

- [ ] **Step 4: Commit** `feat(quarkpansearch): 1.5.0 Vue UI release prep`

---

## Spec coverage

| Spec item | Task |
| --- | --- |
| vue render_mode + empty form/page | 2 |
| Config / Page / AppPage exposes | 1, 3, 4 |
| Sidebar nav | 2 |
| Five config sections | 3 |
| Transfer / status / history | 4 |
| /vue/* APIs | 2 |
| Federation CSS rules | 1, 5 |
| 1.5.0 package + README | 6 |
| No CloudSubscribe feature clone | Global |

## Self-review notes

- Official example uses `filename: 'assets/remoteEntry.js'` and `outDir` must yield `dist/assets/remoteEntry.js` under plugin root.  
- `get_form` returning `([], model)` vs `(None, model)` — match host V3 expectation used by other vue plugins in-tree if any; otherwise follow create-moviepilot-plugin skill (`[], model`).  
- Do not leave VForm JSON registered after switch — users would never see it, but dead code confuses; remove in Task 6 if still present as unused methods.  
