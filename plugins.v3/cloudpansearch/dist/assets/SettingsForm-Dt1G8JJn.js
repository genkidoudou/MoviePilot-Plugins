const __mfPromiseGlobalKey = "__mf_init__virtual:mf:__mfe_internal__CloudPanSearch__mf_owner__70849062094814__mf_v__runtimeInit__mf_v__.js__";
let __mfPromiseState = globalThis[__mfPromiseGlobalKey];
if (!__mfPromiseState) {
  let initResolve, initReject;
  const initPromise = new Promise((re, rj) => {
    initResolve = re;
    initReject = rj;
  });
  __mfPromiseState = globalThis[__mfPromiseGlobalKey] = {
    initPromise,
    initResolve,
    initReject,
  };
  
}
const initPromise = __mfPromiseState.initPromise;

    
const __mfCacheGlobalKey = "__mf_module_cache__";
globalThis[__mfCacheGlobalKey] ||= { share: {}, remote: {} };
globalThis[__mfCacheGlobalKey].share ||= {};
globalThis[__mfCacheGlobalKey].remote ||= {};
const __mfModuleCache = globalThis[__mfCacheGlobalKey];
const __mfTrackPendingShareLoad = (promise) => {
  const pendingShareLoads = (__mfModuleCache.pendingShareLoads ||= []);
  pendingShareLoads.push(promise);
  const cleanup = () => {
    const index = pendingShareLoads.indexOf(promise);
    if (index !== -1) pendingShareLoads.splice(index, 1);
  };
  void promise.then(cleanup, cleanup);
  return promise;
};
for (const __mfShareKey of Object.keys(__mfModuleCache.share)) {
  if (__mfShareKey.startsWith("default:")) {
    const __mfLegacyShareKey = __mfShareKey.slice("default:".length);
    if (__mfModuleCache.share[__mfLegacyShareKey] === undefined) {
      __mfModuleCache.share[__mfLegacyShareKey] = __mfModuleCache.share[__mfShareKey];
    }
  } else if (!__mfShareKey.includes(":")) {
    const __mfDefaultShareKey = "default:" + __mfShareKey;
    if (__mfModuleCache.share[__mfDefaultShareKey] === undefined) {
      __mfModuleCache.share[__mfDefaultShareKey] = __mfModuleCache.share[__mfShareKey];
    }
  }
}
          const __mfReadSharedCache = (cache, descriptor) => {
            const value = cache[descriptor.canonical];
            if (value !== undefined) return value;
            const aliases = descriptor.aliases || [];
            for (const alias of aliases) {
              if (!Object.prototype.hasOwnProperty.call(cache, alias)) continue;
              const aliasValue = cache[alias];
              if (aliasValue !== undefined) {
                cache[descriptor.canonical] = aliasValue;
                return aliasValue;
              }
            }
            return undefined;
          };
          const __mfSharedCacheListenersKey = Symbol.for("module-federation.shared-cache-listeners");
          const __mfGetSharedCacheListeners = (cache) => {
            let listeners = cache[__mfSharedCacheListenersKey];
            if (listeners === undefined) {
              listeners = Object.create(null);
              Object.defineProperty(cache, __mfSharedCacheListenersKey, {
                value: listeners,
                enumerable: false,
                configurable: false,
                writable: false
              });
            }
            return listeners;
          };
          const __mfSubscribeSharedCache = (cache, descriptor, listener) => {
            const listeners = __mfGetSharedCacheListeners(cache);
            (listeners[descriptor.canonical] ||= new Set()).add(listener);
          };
    let __mf_0;
    let __mf_1;
    let __mf_2;
    let __mf_3;
    let __mf_4;
    let __mf_5;
    let __mf_6;
    let __mf_7;
    let __mf_8;
    let __mf_9;
    let __mf_10;
    let __mf_11;
    let __mf_12;
    let __mf_13;
    let __mf_14;
    let __mf_15;
    let __mf_16;
    let __mf_17;
    let __mf_18;
    let __mf_19;
    let __mf_20;
    let __mf_21;
    let __mf_22;
    let __mf_23;
    let __mf_24;
    const __mfApplyHostProvidedExports = (exportModule) => {
      __mf_0 = exportModule["createApp"];
      __mf_1 = exportModule["withKeys"];
      __mf_2 = exportModule["withModifiers"];
      __mf_3 = exportModule["isRef"];
      __mf_4 = exportModule["reactive"];
      __mf_5 = exportModule["ref"];
      __mf_6 = exportModule["unref"];
      __mf_7 = exportModule["normalizeClass"];
      __mf_8 = exportModule["toDisplayString"];
      __mf_9 = exportModule["Fragment"];
      __mf_10 = exportModule["computed"];
      __mf_11 = exportModule["createBlock"];
      __mf_12 = exportModule["createCommentVNode"];
      __mf_13 = exportModule["createElementBlock"];
      __mf_14 = exportModule["createElementVNode"];
      __mf_15 = exportModule["createTextVNode"];
      __mf_16 = exportModule["createVNode"];
      __mf_17 = exportModule["onBeforeUnmount"];
      __mf_18 = exportModule["onMounted"];
      __mf_19 = exportModule["openBlock"];
      __mf_20 = exportModule["renderList"];
      __mf_21 = exportModule["renderSlot"];
      __mf_22 = exportModule["resolveComponent"];
      __mf_23 = exportModule["watch"];
      __mf_24 = exportModule["withCtx"];
      exportModule.default ?? exportModule;
    };
    let exportModule = __mfReadSharedCache(__mfModuleCache.share, {"canonical":"default:vue@3.5.47","aliases":["vue@3.5.47"]});
    if (exportModule === undefined) {
      __mfSubscribeSharedCache(__mfModuleCache.share, {"canonical":"default:vue@3.5.47"}, (mod) => {
        exportModule = mod;
        __mfApplyHostProvidedExports(mod);
      });
      __mfTrackPendingShareLoad(initPromise.then(() => {
        exportModule = __mfReadSharedCache(__mfModuleCache.share, {"canonical":"default:vue@3.5.47","aliases":["vue@3.5.47"]});
        // A share init() left to its dynamic import is normally bridged before that import runs;
        // bridge it here when this wrapper is reached another way.
        if (exportModule === undefined && typeof __mfPromiseState.loadLazyShares === "function") {
          return __mfPromiseState.loadLazyShares(["vue"]).then(() => {
            exportModule = __mfReadSharedCache(__mfModuleCache.share, {"canonical":"default:vue@3.5.47","aliases":["vue@3.5.47"]});
          });
        }
      }).then(() => {
        if (exportModule === undefined) {
          throw new Error("[Module Federation] Shared module vue was imported before federation bootstrap finished.");
        }
        __mfApplyHostProvidedExports(exportModule);
      }));
    } else {
      __mfApplyHostProvidedExports(exportModule);
    }

/** Config section meta + field descriptors keyed to backend config keys. */

const SOURCE_OPTIONS = [
  { title: 'PanSou', value: 'pansou' },
  { title: 'SeedHub', value: 'seedhub' },
];

/**
 * @typedef {'switch'|'text'|'password'|'number'|'textarea'|'select'} FieldType
 * @typedef {{ key: string, label: string, type: FieldType, hint?: string, min?: number, max?: number, items?: {title:string,value:any}[], cols?: number, multiple?: boolean }} FieldDef
 * @typedef {{ id: string, title: string, fields: FieldDef[] }} SectionDef
 */

/** @type {SectionDef[]} */
const CONFIG_SECTIONS = [
  {
    id: 'basic',
    title: '基础',
    fields: [
      { key: 'enabled', label: '启用插件', type: 'switch', cols: 6 },
      { key: 'notify', label: '消息通知', type: 'switch', cols: 6 },
      {
        key: 'show_sidebar_nav',
        label: '侧栏入口',
        type: 'switch',
        cols: 6,
        hint: '启用后在发现分区显示「云盘搜」',
      },
      { key: 'global_interval', label: '提交间隔（秒）', type: 'number', min: 0, max: 3600, cols: 6 },
      { key: 'savepath', label: '转存路径', type: 'text', cols: 12, hint: 'QAS 目标目录，如 /MoviePilot' },
      { key: 'path_with_meta', label: '路径含分类/片名', type: 'switch', cols: 6 },
    ],
  },
  {
    id: 'sources',
    title: '搜索源',
    fields: [
      {
        key: 'enabled_sources',
        label: '启用的搜索源',
        type: 'select',
        items: SOURCE_OPTIONS,
        cols: 12,
        hint: '可多选',
        multiple: true,
      },
      { key: 'search_concurrency', label: '并发数', type: 'number', min: 1, max: 8, cols: 4 },
      { key: 'search_timeout', label: '超时（秒）', type: 'number', min: 5, max: 120, cols: 4 },
      { key: 'search_retries', label: '重试次数', type: 'number', min: 0, max: 5, cols: 4 },
      { key: 'circuit_threshold', label: '熔断阈值', type: 'number', min: 1, max: 20, cols: 6 },
      { key: 'circuit_cooldown', label: '熔断冷却（秒）', type: 'number', min: 10, max: 3600, cols: 6 },
      { key: 'pansou_url', label: 'PanSou 地址', type: 'text', cols: 8 },
      { key: 'pansou_token', label: 'PanSou Token', type: 'password', cols: 4 },
      { key: 'pansou_refresh', label: 'PanSou 强制刷新', type: 'switch', cols: 6 },
      { key: 'seedhub_base_url', label: 'SeedHub 地址', type: 'text', cols: 8 },
      { key: 'seedhub_movie_limit', label: 'SeedHub 影片数', type: 'number', min: 1, max: 50, cols: 4 },
      { key: 'seedhub_link_limit', label: 'SeedHub 链接数', type: 'number', min: 1, max: 20, cols: 4 },
      { key: 'max_results', label: '最大结果数', type: 'number', min: 1, max: 200, cols: 4 },
    ],
  },
  {
    id: 'account',
    title: '账号 / QAS',
    fields: [
      { key: 'qas_url', label: 'QAS 地址', type: 'text', cols: 8 },
      { key: 'qas_token', label: 'QAS Token', type: 'password', cols: 4 },
      {
        key: 'quark_cookie',
        label: '夸克 Cookie',
        type: 'textarea',
        cols: 12,
        hint: '也可手动粘贴网页 Cookie；推荐用下方「扫码登录」',
      },
      { key: 'sync_cookie_to_qas', label: '保存时同步 Cookie 到 QAS', type: 'switch', cols: 6 },
    ],
  },
  {
    id: 'advanced',
    title: '高级',
    fields: [
      { key: 'smartstrm_webhook', label: 'SmartStrm Webhook', type: 'text', cols: 8 },
      { key: 'smartstrm_task', label: 'SmartStrm 任务名', type: 'text', cols: 4 },
      { key: 'smartstrm_path_replace', label: 'SmartStrm 路径替换', type: 'text', cols: 12 },
      { key: 'sync_smartstrm_to_qas', label: '同步 SmartStrm 到 QAS', type: 'switch', cols: 6 },
      { key: 'auto_unarchive_enable', label: '转存后自动解压', type: 'switch', cols: 6 },
      { key: 'auto_unarchive_auto_clean', label: '解压后清理', type: 'switch', cols: 6 },
      { key: 'auto_unarchive_auto_clean_zipdir', label: '清理压缩目录', type: 'switch', cols: 6 },
      { key: 'auto_unarchive_global', label: '全局解压规则', type: 'switch', cols: 6 },
      { key: 'auto_unarchive_max_concurrent', label: '解压并发', type: 'number', min: 1, max: 10, cols: 4 },
      { key: 'sync_auto_unarchive_to_qas', label: '同步解压配置到 QAS', type: 'switch', cols: 6 },
      { key: 'precheck_share', label: '转存前预检分享', type: 'switch', cols: 6 },
      { key: 'run_now', label: '立即执行转存', type: 'switch', cols: 6 },
      { key: 'persist_task', label: '写入 QAS 任务列表', type: 'switch', cols: 6 },
      { key: 'pattern', label: '路径 pattern', type: 'text', cols: 6 },
      { key: 'replace', label: '路径 replace', type: 'text', cols: 6 },
      { key: 'subscribe_boost', label: '订阅兼容增强', type: 'switch', cols: 6 },
      { key: 'boost_tags', label: '增强标签', type: 'text', cols: 6 },
      { key: 'assume_size_mb', label: '假定体积 MB', type: 'number', min: 100, max: 102400, cols: 4 },
      { key: 'assume_seeders', label: '假定做种数', type: 'number', min: 1, max: 9999, cols: 4 },
      { key: 'drop_tv_titles_for_movie', label: '电影丢剧集标题', type: 'switch', cols: 6 },
      { key: 'auto_transfer_user_message', label: 'UserMessage 自动转存', type: 'switch', cols: 6 },
      { key: 'blacklist_ttl_hours', label: '拉黑 TTL（小时）', type: 'number', min: 1, max: 720, cols: 4 },
      { key: 'black_words', label: '标题黑词', type: 'textarea', cols: 12, hint: '逗号或换行分隔' },
    ],
  },
];

const PLUGIN_UI_VERSION = '1.5.15';

/**
 * Thin helpers around host-injected `api` + `pluginId`.
 * Paths are relative to `/api/v1/` as the host client expects: `plugin/${id}/...`
 */

function unwrap(res) {
  if (res == null) return res
  if (typeof res === 'object' && 'data' in res && ('success' in res || 'message' in res)) {
    return res.data
  }
  return res
}

function messageOf(res, fallback = '') {
  if (res && typeof res === 'object' && typeof res.message === 'string') {
    return res.message
  }
  return fallback
}

function successOf(res) {
  if (res && typeof res === 'object' && 'success' in res) {
    return Boolean(res.success)
  }
  return true
}

/**
 * @param {object} api host HTTP client
 * @param {string} pluginId running plugin key (e.g. CloudPanSearch)
 */
function usePluginApi(api, pluginId) {
  const base = () => `plugin/${pluginId}`;

  async function getConfig() {
    const res = await api.get(`${base()}/vue/config`);
    return { ok: successOf(res), message: messageOf(res), data: unwrap(res) || {} }
  }

  async function saveConfig(model) {
    const res = await api.post(`${base()}/vue/config`, model || {});
    return { ok: successOf(res), message: messageOf(res, '已保存'), data: unwrap(res) }
  }

  async function getOverview() {
    const res = await api.get(`${base()}/vue/overview`);
    return { ok: successOf(res), message: messageOf(res), data: unwrap(res) || {} }
  }

  async function getHistory() {
    const res = await api.get(`${base()}/vue/history`);
    return { ok: successOf(res), message: messageOf(res), data: unwrap(res) || [] }
  }

  async function clearHistory() {
    const res = await api.post(`${base()}/vue/history/clear`);
    return { ok: successOf(res), message: messageOf(res, '已清空'), data: unwrap(res) }
  }

  async function transfer(payload) {
    const res = await api.post(`${base()}/vue/transfer`, null, {
      params: {
        shareurl: payload?.shareurl || '',
        title: payload?.title || '',
        category: payload?.category || '',
        resource_name: payload?.resource_name || '',
        password: payload?.password || '',
      },
    });
    return { ok: successOf(res), message: messageOf(res), data: unwrap(res) }
  }

  async function search(keyword) {
    const res = await api.get(`${base()}/vue/search`, {
      params: { keyword: keyword || '' },
    });
    return {
      ok: successOf(res),
      message: messageOf(res),
      data: Array.isArray(unwrap(res)) ? unwrap(res) : [],
    }
  }

  async function runTest() {
    const res = await api.post(`${base()}/vue/test`);
    // keep nested pansou/qas/... on the result for summary formatting
    return {
      ok: successOf(res),
      message: messageOf(res, '测试完成'),
      data: res && typeof res === 'object' ? res : {},
    }
  }

  async function syncCookie() {
    const res = await api.post(`${base()}/vue/sync_cookie`);
    return { ok: successOf(res), message: messageOf(res), data: unwrap(res) }
  }

  async function pullCookie() {
    const res = await api.post(`${base()}/vue/pull_cookie`);
    return { ok: successOf(res), message: messageOf(res), data: unwrap(res) }
  }

  async function qrStart() {
    const res = await api.get(`${base()}/vue/qr/start`);
    return {
      ok: successOf(res),
      message: messageOf(res),
      data: res && typeof res === 'object' ? res : {},
    }
  }

  async function qrPoll(sessionId) {
    const res = await api.get(`${base()}/vue/qr/poll`, {
      params: { session_id: sessionId || '' },
    });
    return {
      ok: successOf(res),
      message: messageOf(res),
      status: res?.status || '',
      data: res && typeof res === 'object' ? res : {},
    }
  }

  return {
    getConfig,
    saveConfig,
    getOverview,
    getHistory,
    clearHistory,
    transfer,
    search,
    runTest,
    syncCookie,
    pullCookie,
    qrStart,
    qrPoll,
  }
}

/** 窄屏检测，用于顶栏分段改下拉。 */
function useNarrow(breakpoint = 720) {
  const narrow = __mf_5(false);
  let mq;

  function sync() {
    narrow.value = Boolean(mq?.matches);
  }

  __mf_18(() => {
    if (typeof window === 'undefined' || !window.matchMedia) return
    mq = window.matchMedia(`(max-width: ${breakpoint}px)`);
    sync();
    mq.addEventListener?.('change', sync);
  });

  __mf_17(() => {
    mq?.removeEventListener?.('change', sync);
  });

  return { narrow }
}

/** 把连通性测试结果压成可读多行摘要。 */

function part(label, block) {
  if (!block || typeof block !== 'object') return ''
  const ok = block.ok === true;
  const msg = String(block.message || '').trim();
  const mark = ok ? '✓' : '✗';
  return `${mark} ${label}${msg ? `：${msg}` : ''}`
}

function formatTestSummary(res) {
  if (!res) return '无测试结果'
  const data = res.data && typeof res.data === 'object' ? res.data : res;
  const lines = [
    part('PanSou', data.pansou),
    part('QAS', data.qas),
    part('Cookie', data.cookie),
    part('SmartStrm', data.smartstrm),
    part('云解压', data.auto_unarchive || data.unzip),
  ].filter(Boolean);

  if (!lines.length) {
    return res.message || (res.ok ? '测试完成' : '测试失败')
  }
  const head = res.ok || data.success ? '连通性正常' : res.message || '存在异常';
  return `${head}\n${lines.join('\n')}`
}

const _export_sfc = (sfc, props) => {
  const target = sfc.__vccOpts || sfc;
  for (const [key, val] of props) {
    target[key] = val;
  }
  return target;
};

const _hoisted_1 = {
  key: 1,
  class: "config-head"
};
const _hoisted_2 = { class: "config-toolbar" };
const _hoisted_3 = { class: "config-toolbar__actions" };
const _hoisted_4 = { class: "config-main" };
const _hoisted_5 = { class: "cookie-actions" };
const _hoisted_6 = { class: "cookie-actions__btns" };
const _hoisted_7 = { class: "text-body-2 mb-3" };
const _hoisted_8 = {
  key: 0,
  class: "d-flex justify-center mb-2"
};
const _hoisted_9 = ["src"];
const _hoisted_10 = {
  key: 1,
  class: "text-caption text-break"
};
const _hoisted_11 = { class: "snack-pre" };


const _sfc_main = {
  __name: 'SettingsForm',
  props: {
  api: { type: Object, default: () => ({}) },
  pluginId: { type: String, default: '' },
  navKey: { type: String, default: 'main' },
  initialConfig: { type: Object, default: null },
  embedded: { type: Boolean, default: false },
},
  emits: ['save', 'close', 'switch'],
  setup(__props, { emit: __emit }) {

const props = __props;

const emit = __emit;

const sections = CONFIG_SECTIONS;
const uiVersion = PLUGIN_UI_VERSION;
const { narrow } = useNarrow(720);
const sectionItems = sections.map((s) => ({ title: s.title, value: s.id }));
const tab = __mf_5(sections[0]?.id || 'basic');
const model = __mf_4({});
const loaded = __mf_5(false);
const error = __mf_5('');
const saving = __mf_5(false);
const testing = __mf_5(false);
const pulling = __mf_5(false);
const syncing = __mf_5(false);
const snackbar = __mf_4({ show: false, text: '', color: 'success' });
const qr = __mf_4({
  open: false,
  starting: false,
  polling: false,
  sessionId: '',
  image: '',
  url: '',
  statusText: '',
});
let qrTimer = null;

const busy = __mf_10(
  () =>
    saving.value ||
    testing.value ||
    pulling.value ||
    syncing.value ||
    qr.starting ||
    qr.polling,
);

const client = __mf_10(() => usePluginApi(props.api, props.pluginId));

function toast(text, color = 'success') {
  snackbar.text = text;
  snackbar.color = color;
  snackbar.show = true;
}

function applyModel(data) {
  const src = data && typeof data === 'object' ? data : {};
  Object.keys(model).forEach((k) => delete model[k]);
  Object.assign(model, src);
  if (!Array.isArray(model.enabled_sources)) {
    model.enabled_sources = model.enabled_sources
      ? String(model.enabled_sources)
          .split(',')
          .map((s) => s.trim())
          .filter(Boolean)
      : ['pansou', 'seedhub'];
  }
}

async function load() {
  error.value = '';
  if (props.initialConfig && typeof props.initialConfig === 'object') {
    applyModel(props.initialConfig);
  }
  if (!props.api || !props.pluginId) {
    loaded.value = true;
    return
  }
  try {
    const res = await client.value.getConfig();
    if (!res.ok) {
      error.value = res.message || '配置加载失败';
      toast(error.value, 'error');
    } else {
      applyModel(res.data);
    }
  } catch (e) {
    error.value = e?.message || String(e);
    toast(error.value, 'error');
  } finally {
    loaded.value = true;
  }
}

async function onSave() {
  saving.value = true;
  error.value = '';
  try {
    const res = await client.value.saveConfig({ ...model });
    if (!res.ok) {
      toast(res.message || '保存失败', 'error');
      return
    }
    if (res.data && typeof res.data === 'object') {
      applyModel(res.data);
    }
    toast(res.message || '已保存');
    emit('save', { ...model });
  } catch (e) {
    toast(e?.message || String(e), 'error');
  } finally {
    saving.value = false;
  }
}

async function onTest() {
  testing.value = true;
  try {
    const res = await client.value.runTest();
    toast(formatTestSummary(res), res.ok ? 'success' : 'error');
  } catch (e) {
    toast(e?.message || String(e), 'error');
  } finally {
    testing.value = false;
  }
}

async function onPullCookie() {
  pulling.value = true;
  try {
    const res = await client.value.pullCookie();
    toast(res.message || (res.ok ? '已拉取' : '拉取失败'), res.ok ? 'success' : 'error');
    if (res.ok) await load();
  } catch (e) {
    toast(e?.message || String(e), 'error');
  } finally {
    pulling.value = false;
  }
}

async function onSyncCookie() {
  syncing.value = true;
  try {
    const res = await client.value.syncCookie();
    toast(res.message || (res.ok ? '已同步' : '同步失败'), res.ok ? 'success' : 'error');
  } catch (e) {
    toast(e?.message || String(e), 'error');
  } finally {
    syncing.value = false;
  }
}

function stopQrPoll() {
  if (qrTimer) {
    clearInterval(qrTimer);
    qrTimer = null;
  }
  qr.polling = false;
}

function openQr() {
  qr.open = true;
  startQr();
}

function closeQr() {
  stopQrPoll();
  qr.open = false;
  qr.sessionId = '';
  qr.image = '';
  qr.url = '';
  qr.statusText = '';
}

async function startQr() {
  stopQrPoll();
  qr.starting = true;
  qr.statusText = '正在获取二维码…';
  qr.image = '';
  qr.url = '';
  try {
    const res = await client.value.qrStart();
    const data = res.data || {};
    if (!res.ok) {
      qr.statusText = res.message || '获取二维码失败';
      toast(qr.statusText, 'error');
      return
    }
    qr.sessionId = data.session_id || '';
    qr.image = data.qr_image || '';
    qr.url = data.qr_url || '';
    qr.statusText = res.message || '请使用夸克 App 扫码';
    if (!qr.sessionId) {
      qr.statusText = '服务器未返回 session_id';
      return
    }
    qr.polling = true;
    qrTimer = setInterval(pollQr, 2000);
  } catch (e) {
    qr.statusText = e?.message || String(e);
    toast(qr.statusText, 'error');
  } finally {
    qr.starting = false;
  }
}

async function pollQr() {
  if (!qr.sessionId) return
  try {
    const res = await client.value.qrPoll(qr.sessionId);
    const status = res.status || res.data?.status || '';
    if (status === 'authorized') {
      stopQrPoll();
      qr.statusText = res.message || '登录成功';
      toast(qr.statusText);
      qr.open = false;
      await load();
      return
    }
    if (status === 'waiting' || res.ok) {
      qr.statusText = res.message || '等待扫码…';
      return
    }
    stopQrPoll();
    qr.statusText = res.message || status || '扫码失败';
    toast(qr.statusText, 'error');
  } catch (e) {
    stopQrPoll();
    qr.statusText = e?.message || String(e);
    toast(qr.statusText, 'error');
  }
}

__mf_23(
  () => props.initialConfig,
  (val) => {
    if (val && typeof val === 'object' && !loaded.value) {
      applyModel(val);
    }
  },
);

__mf_18(load);
__mf_17(stopQrPoll);

return (_ctx, _cache) => {
  const _component_v_alert = __mf_22("v-alert");
  const _component_v_select = __mf_22("v-select");
  const _component_v_btn = __mf_22("v-btn");
  const _component_v_btn_toggle = __mf_22("v-btn-toggle");
  const _component_v_switch = __mf_22("v-switch");
  const _component_v_text_field = __mf_22("v-text-field");
  const _component_v_textarea = __mf_22("v-textarea");
  const _component_v_col = __mf_22("v-col");
  const _component_v_row = __mf_22("v-row");
  const _component_v_window_item = __mf_22("v-window-item");
  const _component_v_window = __mf_22("v-window");
  const _component_v_card_title = __mf_22("v-card-title");
  const _component_v_progress_linear = __mf_22("v-progress-linear");
  const _component_v_card_text = __mf_22("v-card-text");
  const _component_v_spacer = __mf_22("v-spacer");
  const _component_v_card_actions = __mf_22("v-card-actions");
  const _component_v_card = __mf_22("v-card");
  const _component_v_dialog = __mf_22("v-dialog");
  const _component_v_snackbar = __mf_22("v-snackbar");

  return (__mf_19(), __mf_13("div", {
    class: __mf_7(["plugin-root config-root", { 'config-root--embedded': __props.embedded }])
  }, [
    (error.value)
      ? (__mf_19(), __mf_11(_component_v_alert, {
          key: 0,
          type: "error",
          variant: "tonal",
          density: "compact",
          class: "mb-3",
          closable: "",
          "onClick:close": _cache[0] || (_cache[0] = $event => (error.value = ''))
        }, {
          default: __mf_24(() => [
            __mf_15(__mf_8(error.value), 1)
          ]),
          _: 1
        }))
      : __mf_12("", true),
    (!__props.embedded)
      ? (__mf_19(), __mf_13("div", _hoisted_1, [...(_cache[6] || (_cache[6] = [
          __mf_14("div", null, [
            __mf_14("div", { class: "config-head__title" }, "插件设置"),
            __mf_14("div", { class: "config-head__sub" }, "分区保存；账号区可扫码登录夸克")
          ], -1)
        ]))]))
      : __mf_12("", true),
    __mf_16(_component_v_alert, {
      type: "info",
      variant: "tonal",
      density: "compact",
      class: "mb-3 version-tip"
    }, {
      default: __mf_24(() => [
        _cache[7] || (_cache[7] = __mf_15(" 界面版本 ", -1)),
        __mf_14("strong", null, "v" + __mf_8(__mf_6(uiVersion)), 1),
        _cache[8] || (_cache[8] = __mf_15(" · 若改完仍像旧版：硬刷新页面（Ctrl+F5）或清站点缓存后再开 ", -1))
      ]),
      _: 1
    }),
    __mf_14("div", _hoisted_2, [
      (__mf_6(narrow))
        ? (__mf_19(), __mf_11(_component_v_select, {
            key: 0,
            modelValue: tab.value,
            "onUpdate:modelValue": _cache[1] || (_cache[1] = $event => ((tab).value = $event)),
            items: __mf_6(sectionItems),
            "item-title": "title",
            "item-value": "value",
            density: "compact",
            variant: "outlined",
            "hide-details": "",
            class: "config-tab-select"
          }, null, 8, ["modelValue", "items"]))
        : (__mf_19(), __mf_11(_component_v_btn_toggle, {
            key: 1,
            modelValue: tab.value,
            "onUpdate:modelValue": _cache[2] || (_cache[2] = $event => ((tab).value = $event)),
            class: "config-tabs",
            density: "compact",
            color: "primary",
            variant: "outlined",
            divided: "",
            mandatory: ""
          }, {
            default: __mf_24(() => [
              (__mf_19(true), __mf_13(__mf_9, null, __mf_20(__mf_6(sections), (section) => {
                return (__mf_19(), __mf_11(_component_v_btn, {
                  key: section.id,
                  value: section.id,
                  size: "small"
                }, {
                  default: __mf_24(() => [
                    __mf_15(__mf_8(section.title), 1)
                  ]),
                  _: 2
                }, 1032, ["value"]))
              }), 128))
            ]),
            _: 1
          }, 8, ["modelValue"])),
      __mf_14("div", _hoisted_3, [
        __mf_16(_component_v_btn, {
          size: "small",
          variant: "text",
          loading: testing.value,
          disabled: busy.value,
          onClick: onTest
        }, {
          default: __mf_24(() => [...(_cache[9] || (_cache[9] = [
            __mf_15(" 测试 ", -1)
          ]))]),
          _: 1
        }, 8, ["loading", "disabled"]),
        __mf_16(_component_v_btn, {
          color: "primary",
          size: "small",
          loading: saving.value,
          disabled: busy.value || !loaded.value,
          onClick: onSave
        }, {
          default: __mf_24(() => [...(_cache[10] || (_cache[10] = [
            __mf_15(" 保存 ", -1)
          ]))]),
          _: 1
        }, 8, ["loading", "disabled"])
      ])
    ]),
    __mf_14("div", _hoisted_4, [
      __mf_16(_component_v_window, {
        modelValue: tab.value,
        "onUpdate:modelValue": _cache[3] || (_cache[3] = $event => ((tab).value = $event))
      }, {
        default: __mf_24(() => [
          (__mf_19(true), __mf_13(__mf_9, null, __mf_20(__mf_6(sections), (section) => {
            return (__mf_19(), __mf_11(_component_v_window_item, {
              key: section.id,
              value: section.id
            }, {
              default: __mf_24(() => [
                __mf_16(_component_v_row, {
                  dense: "",
                  class: "mt-1"
                }, {
                  default: __mf_24(() => [
                    (__mf_19(true), __mf_13(__mf_9, null, __mf_20(section.fields, (field) => {
                      return (__mf_19(), __mf_11(_component_v_col, {
                        key: field.key,
                        cols: "12",
                        md: field.cols || 12
                      }, {
                        default: __mf_24(() => [
                          (field.type === 'switch')
                            ? (__mf_19(), __mf_11(_component_v_switch, {
                                key: 0,
                                modelValue: model[field.key],
                                "onUpdate:modelValue": $event => ((model[field.key]) = $event),
                                label: field.label,
                                hint: field.hint,
                                "persistent-hint": "",
                                density: "compact",
                                color: "primary",
                                "hide-details": "auto"
                              }, null, 8, ["modelValue", "onUpdate:modelValue", "label", "hint"]))
                            : (field.type === 'text')
                              ? (__mf_19(), __mf_11(_component_v_text_field, {
                                  key: 1,
                                  modelValue: model[field.key],
                                  "onUpdate:modelValue": $event => ((model[field.key]) = $event),
                                  label: field.label,
                                  hint: field.hint,
                                  "persistent-hint": "",
                                  density: "compact",
                                  variant: "outlined",
                                  "hide-details": "auto"
                                }, null, 8, ["modelValue", "onUpdate:modelValue", "label", "hint"]))
                              : (field.type === 'password')
                                ? (__mf_19(), __mf_11(_component_v_text_field, {
                                    key: 2,
                                    modelValue: model[field.key],
                                    "onUpdate:modelValue": $event => ((model[field.key]) = $event),
                                    label: field.label,
                                    hint: field.hint,
                                    "persistent-hint": "",
                                    type: "password",
                                    density: "compact",
                                    variant: "outlined",
                                    "hide-details": "auto",
                                    autocomplete: "off"
                                  }, null, 8, ["modelValue", "onUpdate:modelValue", "label", "hint"]))
                                : (field.type === 'number')
                                  ? (__mf_19(), __mf_11(_component_v_text_field, {
                                      key: 3,
                                      modelValue: model[field.key],
                                      "onUpdate:modelValue": $event => ((model[field.key]) = $event),
                                      modelModifiers: { number: true },
                                      label: field.label,
                                      hint: field.hint,
                                      min: field.min,
                                      max: field.max,
                                      type: "number",
                                      "persistent-hint": "",
                                      density: "compact",
                                      variant: "outlined",
                                      "hide-details": "auto"
                                    }, null, 8, ["modelValue", "onUpdate:modelValue", "label", "hint", "min", "max"]))
                                  : (field.type === 'textarea')
                                    ? (__mf_19(), __mf_11(_component_v_textarea, {
                                        key: 4,
                                        modelValue: model[field.key],
                                        "onUpdate:modelValue": $event => ((model[field.key]) = $event),
                                        label: field.label,
                                        hint: field.hint,
                                        "persistent-hint": "",
                                        density: "compact",
                                        variant: "outlined",
                                        rows: "3",
                                        "auto-grow": "",
                                        "hide-details": "auto"
                                      }, null, 8, ["modelValue", "onUpdate:modelValue", "label", "hint"]))
                                    : (field.type === 'select')
                                      ? (__mf_19(), __mf_11(_component_v_select, {
                                          key: 5,
                                          modelValue: model[field.key],
                                          "onUpdate:modelValue": $event => ((model[field.key]) = $event),
                                          items: field.items || [],
                                          label: field.label,
                                          hint: field.hint,
                                          multiple: Boolean(field.multiple),
                                          chips: "",
                                          "closable-chips": "",
                                          "persistent-hint": "",
                                          density: "compact",
                                          variant: "outlined",
                                          "hide-details": "auto"
                                        }, null, 8, ["modelValue", "onUpdate:modelValue", "items", "label", "hint", "multiple"]))
                                      : __mf_12("", true)
                        ]),
                        _: 2
                      }, 1032, ["md"]))
                    }), 128)),
                    (section.id === 'account')
                      ? (__mf_19(), __mf_11(_component_v_col, {
                          key: 0,
                          cols: "12"
                        }, {
                          default: __mf_24(() => [
                            __mf_14("div", _hoisted_5, [
                              _cache[14] || (_cache[14] = __mf_14("div", { class: "cookie-actions__text" }, [
                                __mf_14("div", { class: "cookie-actions__title" }, "获取夸克 Cookie"),
                                __mf_14("div", { class: "cookie-actions__hint" }, " 用夸克 App 扫码，成功后自动写入并可选同步到 QAS ")
                              ], -1)),
                              __mf_14("div", _hoisted_6, [
                                __mf_16(_component_v_btn, {
                                  color: "primary",
                                  variant: "flat",
                                  disabled: busy.value,
                                  onClick: openQr
                                }, {
                                  default: __mf_24(() => [...(_cache[11] || (_cache[11] = [
                                    __mf_15(" 扫码登录 ", -1)
                                  ]))]),
                                  _: 1
                                }, 8, ["disabled"]),
                                __mf_16(_component_v_btn, {
                                  variant: "tonal",
                                  loading: pulling.value,
                                  disabled: busy.value,
                                  onClick: onPullCookie
                                }, {
                                  default: __mf_24(() => [...(_cache[12] || (_cache[12] = [
                                    __mf_15(" 从 QAS 拉取 ", -1)
                                  ]))]),
                                  _: 1
                                }, 8, ["loading", "disabled"]),
                                __mf_16(_component_v_btn, {
                                  variant: "text",
                                  loading: syncing.value,
                                  disabled: busy.value,
                                  onClick: onSyncCookie
                                }, {
                                  default: __mf_24(() => [...(_cache[13] || (_cache[13] = [
                                    __mf_15(" 同步到 QAS ", -1)
                                  ]))]),
                                  _: 1
                                }, 8, ["loading", "disabled"])
                              ])
                            ])
                          ]),
                          _: 1
                        }))
                      : __mf_12("", true)
                  ]),
                  _: 2
                }, 1024)
              ]),
              _: 2
            }, 1032, ["value"]))
          }), 128))
        ]),
        _: 1
      }, 8, ["modelValue"])
    ]),
    __mf_16(_component_v_dialog, {
      modelValue: qr.open,
      "onUpdate:modelValue": _cache[4] || (_cache[4] = $event => ((qr.open) = $event)),
      "max-width": "420",
      persistent: ""
    }, {
      default: __mf_24(() => [
        __mf_16(_component_v_card, null, {
          default: __mf_24(() => [
            __mf_16(_component_v_card_title, { class: "text-subtitle-1" }, {
              default: __mf_24(() => [...(_cache[15] || (_cache[15] = [
                __mf_15("夸克扫码登录", -1)
              ]))]),
              _: 1
            }),
            __mf_16(_component_v_card_text, null, {
              default: __mf_24(() => [
                __mf_14("div", _hoisted_7, __mf_8(qr.statusText || '请使用夸克 App 扫描二维码'), 1),
                (qr.image)
                  ? (__mf_19(), __mf_13("div", _hoisted_8, [
                      __mf_14("img", {
                        src: qr.image,
                        alt: "quark-qr",
                        class: "qr-image"
                      }, null, 8, _hoisted_9)
                    ]))
                  : (qr.url)
                    ? (__mf_19(), __mf_13("div", _hoisted_10, __mf_8(qr.url), 1))
                    : __mf_12("", true),
                (qr.polling)
                  ? (__mf_19(), __mf_11(_component_v_progress_linear, {
                      key: 2,
                      indeterminate: "",
                      class: "mt-3"
                    }))
                  : __mf_12("", true)
              ]),
              _: 1
            }),
            __mf_16(_component_v_card_actions, null, {
              default: __mf_24(() => [
                __mf_16(_component_v_btn, {
                  variant: "text",
                  disabled: qr.starting,
                  onClick: closeQr
                }, {
                  default: __mf_24(() => [...(_cache[16] || (_cache[16] = [
                    __mf_15("关闭", -1)
                  ]))]),
                  _: 1
                }, 8, ["disabled"]),
                __mf_16(_component_v_spacer),
                __mf_16(_component_v_btn, {
                  color: "primary",
                  variant: "tonal",
                  loading: qr.starting,
                  onClick: startQr
                }, {
                  default: __mf_24(() => [...(_cache[17] || (_cache[17] = [
                    __mf_15(" 刷新二维码 ", -1)
                  ]))]),
                  _: 1
                }, 8, ["loading"])
              ]),
              _: 1
            })
          ]),
          _: 1
        })
      ]),
      _: 1
    }, 8, ["modelValue"]),
    __mf_16(_component_v_snackbar, {
      modelValue: snackbar.show,
      "onUpdate:modelValue": _cache[5] || (_cache[5] = $event => ((snackbar.show) = $event)),
      color: snackbar.color,
      timeout: "4800",
      "multi-line": ""
    }, {
      default: __mf_24(() => [
        __mf_14("pre", _hoisted_11, __mf_8(snackbar.text), 1)
      ]),
      _: 1
    }, 8, ["modelValue", "color"])
  ], 2))
}
}

};
const SettingsForm = /*#__PURE__*/_export_sfc(_sfc_main, [['__scopeId',"data-v-3fa87108"]]);

export { formatTestSummary as A, SettingsForm as S, __mf_19 as _, __mf_13 as a, __mf_14 as b, __mf_16 as c, __mf_0 as d, _export_sfc as e, __mf_22 as f, __mf_6 as g, __mf_24 as h, __mf_15 as i, __mf_11 as j, __mf_12 as k, __mf_3 as l, __mf_8 as m, __mf_5 as n, __mf_1 as o, __mf_21 as p, __mf_10 as q, __mf_7 as r, __mf_9 as s, __mf_20 as t, useNarrow as u, __mf_23 as v, __mf_2 as w, __mf_4 as x, usePluginApi as y, __mf_18 as z };
