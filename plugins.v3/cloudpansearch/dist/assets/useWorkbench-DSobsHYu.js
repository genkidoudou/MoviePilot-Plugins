import { n as __mf_5, f as __mf_22, _ as __mf_19, a as __mf_13, c as __mf_16, h as __mf_24, o as __mf_1, i as __mf_15, p as __mf_21, e as _export_sfc, q as __mf_10, r as __mf_7, s as __mf_9, t as __mf_20, m as __mf_8, b as __mf_14, j as __mf_11, k as __mf_12, v as __mf_23, w as __mf_2, x as __mf_4, y as usePluginApi, z as __mf_18, A as formatTestSummary } from './SettingsForm-dHnLPFK1.js';

const _hoisted_1$3 = { class: "transfer-form" };


const _sfc_main$3 = {
  __name: 'TransferForm',
  props: {
  loading: { type: Boolean, default: false },
},
  emits: ['submit'],
  setup(__props, { expose: __expose, emit: __emit }) {



const emit = __emit;

const shareurl = __mf_5('');
const password = __mf_5('');
const title = __mf_5('');

function submit() {
  emit('submit', {
    shareurl: shareurl.value.trim(),
    password: password.value.trim(),
    title: title.value.trim(),
  });
}

__expose({
  reset() {
    shareurl.value = '';
    password.value = '';
    title.value = '';
  },
});

return (_ctx, _cache) => {
  const _component_v_text_field = __mf_22("v-text-field");
  const _component_v_col = __mf_22("v-col");
  const _component_v_btn = __mf_22("v-btn");
  const _component_v_row = __mf_22("v-row");

  return (__mf_19(), __mf_13("div", _hoisted_1$3, [
    __mf_16(_component_v_row, {
      dense: "",
      align: "center"
    }, {
      default: __mf_24(() => [
        __mf_16(_component_v_col, {
          cols: "12",
          md: "6"
        }, {
          default: __mf_24(() => [
            __mf_16(_component_v_text_field, {
              modelValue: shareurl.value,
              "onUpdate:modelValue": _cache[0] || (_cache[0] = $event => ((shareurl).value = $event)),
              label: "夸克分享链接",
              density: "compact",
              variant: "outlined",
              "hide-details": "auto",
              clearable: "",
              onKeyup: __mf_1(submit, ["enter"])
            }, null, 8, ["modelValue"])
          ]),
          _: 1
        }),
        __mf_16(_component_v_col, {
          cols: "6",
          md: "2"
        }, {
          default: __mf_24(() => [
            __mf_16(_component_v_text_field, {
              modelValue: password.value,
              "onUpdate:modelValue": _cache[1] || (_cache[1] = $event => ((password).value = $event)),
              label: "提取码",
              density: "compact",
              variant: "outlined",
              "hide-details": "auto"
            }, null, 8, ["modelValue"])
          ]),
          _: 1
        }),
        __mf_16(_component_v_col, {
          cols: "6",
          md: "2"
        }, {
          default: __mf_24(() => [
            __mf_16(_component_v_text_field, {
              modelValue: title.value,
              "onUpdate:modelValue": _cache[2] || (_cache[2] = $event => ((title).value = $event)),
              label: "标题（可选）",
              density: "compact",
              variant: "outlined",
              "hide-details": "auto"
            }, null, 8, ["modelValue"])
          ]),
          _: 1
        }),
        __mf_16(_component_v_col, {
          cols: "12",
          md: "2",
          class: "d-flex align-center"
        }, {
          default: __mf_24(() => [
            __mf_16(_component_v_btn, {
              color: "primary",
              block: "",
              loading: __props.loading,
              disabled: !shareurl.value.trim(),
              onClick: submit
            }, {
              default: __mf_24(() => [...(_cache[3] || (_cache[3] = [
                __mf_15(" 转存 ", -1)
              ]))]),
              _: 1
            }, 8, ["loading", "disabled"])
          ]),
          _: 1
        })
      ]),
      _: 1
    }),
    __mf_21(_ctx.$slots, "actions")
  ]))
}
}

};

const _hoisted_1$2 = {
  key: 0,
  class: "subtle-row"
};
const _hoisted_2$2 = { class: "subtle-meta" };
const _hoisted_3$2 = { key: 0 };
const _hoisted_4$2 = { class: "text-body-2 mb-1" };
const _hoisted_5$2 = { class: "text-body-2 mb-2" };


const _sfc_main$2 = {
  __name: 'SourceStatus',
  props: {
  overview: { type: Object, default: () => ({}) },
  subtle: { type: Boolean, default: false },
},
  setup(__props) {

const props = __props;

const sources = __mf_10(() =>
  Array.isArray(props.overview?.sources) ? props.overview.sources : [],
);
const historyOk = __mf_10(() => Number(props.overview?.history_ok || 0));
const historyFail = __mf_10(() => Number(props.overview?.history_fail || 0));
const historyTotal = __mf_10(() => Number(props.overview?.history_total || 0));
const blacklistCount = __mf_10(() => Number(props.overview?.blacklist_count || 0));

function statusLabel(row) {
  if (!row.enabled) return '关闭'
  if (!row.allow) return row.cooling ? '熔断' : '不可用'
  return '正常'
}

function shortLabel(row) {
  if (!row.enabled) return '关'
  if (!row.allow) return row.cooling ? '熔断' : '异常'
  return '正常'
}

function chipColor(row) {
  if (!row.enabled) return 'default'
  if (!row.allow) return 'warning'
  return 'success'
}

function chipClass(row) {
  if (!row.enabled) return 'is-off'
  if (!row.allow) return 'is-warn'
  return 'is-ok'
}

return (_ctx, _cache) => {
  const _component_v_chip = __mf_22("v-chip");
  const _component_v_table = __mf_22("v-table");
  const _component_v_col = __mf_22("v-col");
  const _component_v_row = __mf_22("v-row");

  return (__mf_19(), __mf_13("div", {
    class: __mf_7(['source-status', { 'source-status--subtle': __props.subtle }])
  }, [
    (__props.subtle)
      ? (__mf_19(), __mf_13("div", _hoisted_1$2, [
          (__mf_19(true), __mf_13(__mf_9, null, __mf_20(sources.value, (row) => {
            return (__mf_19(), __mf_13("span", {
              key: row.id,
              class: __mf_7(["subtle-chip", chipClass(row)])
            }, [
              __mf_15(__mf_8(row.id) + " ", 1),
              _cache[0] || (_cache[0] = __mf_14("span", { class: "subtle-chip__dot" }, "·", -1)),
              __mf_15(" " + __mf_8(shortLabel(row)), 1)
            ], 2))
          }), 128)),
          __mf_14("span", _hoisted_2$2, " 历史 " + __mf_8(historyOk.value) + "/" + __mf_8(historyFail.value) + " · 拉黑 " + __mf_8(blacklistCount.value), 1)
        ]))
      : (__mf_19(), __mf_11(_component_v_row, {
          key: 1,
          dense: ""
        }, {
          default: __mf_24(() => [
            __mf_16(_component_v_col, {
              cols: "12",
              md: "8"
            }, {
              default: __mf_24(() => [
                __mf_16(_component_v_table, {
                  density: "compact",
                  class: "source-table"
                }, {
                  default: __mf_24(() => [
                    _cache[2] || (_cache[2] = __mf_14("thead", null, [
                      __mf_14("tr", null, [
                        __mf_14("th", null, "源"),
                        __mf_14("th", null, "启用"),
                        __mf_14("th", null, "状态")
                      ])
                    ], -1)),
                    __mf_14("tbody", null, [
                      (__mf_19(true), __mf_13(__mf_9, null, __mf_20(sources.value, (row) => {
                        return (__mf_19(), __mf_13("tr", {
                          key: row.id
                        }, [
                          __mf_14("td", null, __mf_8(row.id), 1),
                          __mf_14("td", null, __mf_8(row.enabled ? '开' : '关'), 1),
                          __mf_14("td", null, [
                            __mf_16(_component_v_chip, {
                              size: "x-small",
                              color: chipColor(row),
                              variant: "tonal"
                            }, {
                              default: __mf_24(() => [
                                __mf_15(__mf_8(statusLabel(row)), 1)
                              ]),
                              _: 2
                            }, 1032, ["color"])
                          ])
                        ]))
                      }), 128)),
                      (!sources.value.length)
                        ? (__mf_19(), __mf_13("tr", _hoisted_3$2, [...(_cache[1] || (_cache[1] = [
                            __mf_14("td", {
                              colspan: "3",
                              class: "text-medium-emphasis"
                            }, "暂无源状态", -1)
                          ]))]))
                        : __mf_12("", true)
                    ])
                  ]),
                  _: 1
                })
              ]),
              _: 1
            }),
            __mf_16(_component_v_col, {
              cols: "12",
              md: "4"
            }, {
              default: __mf_24(() => [
                __mf_14("div", _hoisted_4$2, " 历史：成功 " + __mf_8(historyOk.value) + " / 失败 " + __mf_8(historyFail.value) + "（共 " + __mf_8(historyTotal.value) + "） ", 1),
                __mf_14("div", _hoisted_5$2, "拉黑条目：" + __mf_8(blacklistCount.value), 1)
              ]),
              _: 1
            })
          ]),
          _: 1
        }))
  ], 2))
}
}

};
const SourceStatus = /*#__PURE__*/_export_sfc(_sfc_main$2, [['__scopeId',"data-v-f399f135"]]);

/** 历史说明展示清洗：去掉 SSE/路径/emoji，压成短标签。 */

const EMOJIS = ['📢', '✅', '❌', '⚠️', '🎉'];

function cleanHistoryMessage(raw, { ok = true, savepath = '' } = {}) {
  let text = String(raw || '').trim();
  if (!text) return ok ? '成功' : '失败'

  // 新版：转存成功：标题（云解压 · SmartStrm）
  const neo = text.match(/^转存成功[：:][^(（]*(?:[（(]([^）)]+)[）)])?/);
  if (neo) {
    const flags = String(neo[1] || '')
      .split(/[·,，]/)
      .map((s) => s.trim())
      .filter(Boolean);
    return flags.length ? `成功 · ${flags.join(' · ')}` : '成功'
  }
  if (text.startsWith('转存失败')) {
    return text.replace(/^转存失败[：:]\s*/, '').slice(0, 48) || '失败'
  }

  for (const ch of EMOJIS) text = text.replaceAll(ch, '');
  text = text.replace(/\s+/g, ' ').trim();

  const flags = [];
  if (/SmartStrm/i.test(text)) flags.push('SmartStrm');
  if (/云解压|解压/.test(text) && !/解压失败/.test(text)) flags.push('云解压');
  if (/已写入任务|写入任务/.test(text)) flags.push('已写入任务');

  if (ok) {
    return flags.length ? `成功 · ${flags.join(' · ')}` : '成功'
  }

  let fail = text;
  if (savepath && fail.includes(savepath)) fail = fail.replaceAll(savepath, '').trim();
  fail = fail
    .replace(/目录\s*[:：]\s*\S+/g, '')
    .replace(/\s*[；;]\s*/g, ' · ')
    .replace(/\s+/g, ' ')
    .trim();
  if (fail.length > 48) fail = `${fail.slice(0, 47)}…`;
  return fail || '失败'
}

function historyPathHint(row) {
  const path = String(row?.savepath || '').trim();
  if (path) return path
  const msg = String(row?.message || row?.msg || '');
  const m = msg.match(/\/MoviePilot[^\s；;]*/);
  return m ? m[0] : ''
}

const _hoisted_1$1 = {
  key: 0,
  class: "d-flex align-center flex-wrap ga-2 mb-2"
};
const _hoisted_2$1 = { class: "text-no-wrap" };
const _hoisted_3$1 = ["title"];
const _hoisted_4$1 = {
  class: "text-truncate",
  style: {"max-width":"280px"}
};
const _hoisted_5$1 = ["title"];
const _hoisted_6$1 = { key: 0 };


const _sfc_main$1 = {
  __name: 'HistoryTable',
  props: {
  items: { type: Array, default: () => [] },
  loading: { type: Boolean, default: false },
  clearing: { type: Boolean, default: false },
  filterable: { type: Boolean, default: false },
  showRefresh: { type: Boolean, default: false },
  clearable: { type: Boolean, default: false },
  filter: { type: String, default: 'all' },
},
  emits: ['refresh', 'retry', 'clear', 'update:filter'],
  setup(__props, { expose: __expose }) {

const props = __props;



const localFilter = __mf_5(props.filter || 'all');

__mf_23(
  () => props.filter,
  (v) => {
    if (v && v !== localFilter.value) localFilter.value = v;
  },
);

const filtered = __mf_10(() => {
  const list = Array.isArray(props.items) ? props.items : [];
  const mode = localFilter.value || 'all';
  if (mode === 'ok') return list.filter((r) => Boolean(r.ok))
  if (mode === 'fail') return list.filter((r) => !r.ok)
  return list
});

function rowKey(row, idx) {
  return `${row.shareurl || row.url || ''}-${row.time || row.ts || idx}`
}

function shortMessage(row) {
  return cleanHistoryMessage(row.message || row.msg || '', {
    ok: Boolean(row.ok),
    savepath: row.savepath || '',
  })
}

function pathHint(row) {
  return historyPathHint(row)
}

__expose({
  get filter() {
    return localFilter.value
  },
});

return (_ctx, _cache) => {
  const _component_v_spacer = __mf_22("v-spacer");
  const _component_v_chip = __mf_22("v-chip");
  const _component_v_chip_group = __mf_22("v-chip-group");
  const _component_v_btn = __mf_22("v-btn");
  const _component_v_table = __mf_22("v-table");

  return (__mf_19(), __mf_13("div", null, [
    (__props.filterable || __props.showRefresh || __props.clearable)
      ? (__mf_19(), __mf_13("div", _hoisted_1$1, [
          __mf_16(_component_v_spacer),
          (__props.filterable)
            ? (__mf_19(), __mf_11(_component_v_chip_group, {
                key: 0,
                modelValue: localFilter.value,
                "onUpdate:modelValue": _cache[0] || (_cache[0] = $event => ((localFilter).value = $event)),
                "selected-class": "text-primary",
                mandatory: ""
              }, {
                default: __mf_24(() => [
                  __mf_16(_component_v_chip, {
                    size: "small",
                    filter: "",
                    value: "all"
                  }, {
                    default: __mf_24(() => [...(_cache[3] || (_cache[3] = [
                      __mf_15("全部", -1)
                    ]))]),
                    _: 1
                  }),
                  __mf_16(_component_v_chip, {
                    size: "small",
                    filter: "",
                    value: "ok"
                  }, {
                    default: __mf_24(() => [...(_cache[4] || (_cache[4] = [
                      __mf_15("成功", -1)
                    ]))]),
                    _: 1
                  }),
                  __mf_16(_component_v_chip, {
                    size: "small",
                    filter: "",
                    value: "fail"
                  }, {
                    default: __mf_24(() => [...(_cache[5] || (_cache[5] = [
                      __mf_15("失败", -1)
                    ]))]),
                    _: 1
                  })
                ]),
                _: 1
              }, 8, ["modelValue"]))
            : __mf_12("", true),
          (__props.showRefresh)
            ? (__mf_19(), __mf_11(_component_v_btn, {
                key: 1,
                size: "x-small",
                variant: "text",
                loading: __props.loading,
                onClick: _cache[1] || (_cache[1] = $event => (_ctx.$emit('refresh')))
              }, {
                default: __mf_24(() => [...(_cache[6] || (_cache[6] = [
                  __mf_15(" 刷新 ", -1)
                ]))]),
                _: 1
              }, 8, ["loading"]))
            : __mf_12("", true),
          (__props.clearable)
            ? (__mf_19(), __mf_11(_component_v_btn, {
                key: 2,
                size: "x-small",
                variant: "text",
                color: "error",
                loading: __props.clearing,
                disabled: !__props.items.length,
                onClick: _cache[2] || (_cache[2] = $event => (_ctx.$emit('clear')))
              }, {
                default: __mf_24(() => [...(_cache[7] || (_cache[7] = [
                  __mf_15(" 清空历史 ", -1)
                ]))]),
                _: 1
              }, 8, ["loading", "disabled"]))
            : __mf_12("", true)
        ]))
      : __mf_12("", true),
    __mf_16(_component_v_table, { density: "compact" }, {
      default: __mf_24(() => [
        _cache[10] || (_cache[10] = __mf_14("thead", null, [
          __mf_14("tr", null, [
            __mf_14("th", null, "时间"),
            __mf_14("th", null, "标题"),
            __mf_14("th", null, "结果"),
            __mf_14("th", null, "说明"),
            __mf_14("th", { style: {"width":"88px"} }, "操作")
          ])
        ], -1)),
        __mf_14("tbody", null, [
          (__mf_19(true), __mf_13(__mf_9, null, __mf_20(filtered.value, (row, idx) => {
            return (__mf_19(), __mf_13("tr", {
              key: rowKey(row, idx)
            }, [
              __mf_14("td", _hoisted_2$1, __mf_8(row.time || row.ts || '-'), 1),
              __mf_14("td", null, [
                __mf_14("span", {
                  title: pathHint(row) || undefined
                }, __mf_8(row.title || row.resource_name || '-'), 9, _hoisted_3$1)
              ]),
              __mf_14("td", null, [
                __mf_16(_component_v_chip, {
                  size: "x-small",
                  color: row.ok ? 'success' : 'error',
                  variant: "tonal"
                }, {
                  default: __mf_24(() => [
                    __mf_15(__mf_8(row.ok ? '成功' : '失败'), 1)
                  ]),
                  _: 2
                }, 1032, ["color"])
              ]),
              __mf_14("td", _hoisted_4$1, [
                __mf_14("span", {
                  title: pathHint(row) || row.message || row.msg || undefined
                }, __mf_8(shortMessage(row)), 9, _hoisted_5$1)
              ]),
              __mf_14("td", null, [
                __mf_16(_component_v_btn, {
                  size: "x-small",
                  variant: "text",
                  color: "primary",
                  disabled: !row.shareurl && !row.url,
                  onClick: $event => (_ctx.$emit('retry', row))
                }, {
                  default: __mf_24(() => [...(_cache[8] || (_cache[8] = [
                    __mf_15(" 重试 ", -1)
                  ]))]),
                  _: 1
                }, 8, ["disabled", "onClick"])
              ])
            ]))
          }), 128)),
          (!filtered.value.length)
            ? (__mf_19(), __mf_13("tr", _hoisted_6$1, [...(_cache[9] || (_cache[9] = [
                __mf_14("td", {
                  colspan: "5",
                  class: "text-medium-emphasis"
                }, "暂无转存记录", -1)
              ]))]))
            : __mf_12("", true)
        ])
      ]),
      _: 1
    })
  ]))
}
}

};

const _hoisted_1 = { class: "search-panel" };
const _hoisted_2 = {
  key: 0,
  class: "text-error text-caption mt-2"
};
const _hoisted_3 = {
  key: 1,
  class: "result-toolbar mt-3"
};
const _hoisted_4 = {
  key: 2,
  class: "result-grid mt-4"
};
const _hoisted_5 = {
  key: 3,
  class: "result-grid mt-3"
};
const _hoisted_6 = { class: "result-card__chips" };
const _hoisted_7 = {
  key: 4,
  class: "empty-state mt-6"
};


const _sfc_main = {
  __name: 'SearchPanel',
  props: {
  loading: { type: Boolean, default: false },
  items: { type: Array, default: () => [] },
  searched: { type: Boolean, default: false },
  error: { type: String, default: '' },
  transferringKey: { type: String, default: '' },
  transferring: { type: Boolean, default: false },
  batching: { type: Boolean, default: false },
},
  emits: ['search', 'transfer', 'batch-transfer'],
  setup(__props, { emit: __emit }) {

const props = __props;

const emit = __emit;
const keyword = __mf_5('');
const selected = __mf_5([]);
const allChecked = __mf_5(false);

__mf_23(
  () => props.items,
  () => {
    selected.value = [];
    allChecked.value = false;
  },
);

const selectedRows = __mf_10(() =>
  props.items.filter((row) => selected.value.includes(row.shareurl)),
);

function submit() {
  emit('search', keyword.value.trim());
}

function rowKey(row, idx) {
  return `${row.shareurl || ''}-${idx}`
}

function canTransfer(row) {
  return Boolean(row?.shareurl)
}

function onCardClick(row) {
  // click card toggles selection; transfer via button
  if (!canTransfer(row)) return
  toggleOne(row, !isSelected(row));
}

function isTransferring(row) {
  return Boolean(props.transferringKey) && props.transferringKey === (row.shareurl || '')
}

function isSelected(row) {
  return selected.value.includes(row.shareurl)
}

function toggleOne(row, on) {
  const key = row.shareurl || '';
  if (!key) return
  if (on) {
    if (!selected.value.includes(key)) selected.value = [...selected.value, key];
  } else {
    selected.value = selected.value.filter((k) => k !== key);
  }
  allChecked.value =
    props.items.length > 0 &&
    props.items.every((r) => !r.shareurl || selected.value.includes(r.shareurl));
}

function toggleAll(on) {
  if (on) {
    selected.value = props.items.map((r) => r.shareurl).filter(Boolean);
  } else {
    selected.value = [];
  }
}

function emitBatch() {
  emit('batch-transfer', selectedRows.value);
}

function sourceLabel(row) {
  const raw = String(row?.source || '').trim();
  if (!raw) return ''
  return raw.replace(/^plugin:/i, '')
}

function qualityLabel(row) {
  return String(row?.quality || '').trim()
}

function formatSize(size) {
  const n = Number(size);
  if (!n || n <= 0) return ''
  const units = ['B', 'KB', 'MB', 'GB', 'TB'];
  let v = n;
  let i = 0;
  while (v >= 1024 && i < units.length - 1) {
    v /= 1024;
    i += 1;
  }
  const digits = i === 0 ? 0 : v >= 10 ? 1 : 2;
  return `${v.toFixed(digits)} ${units[i]}`
}

return (_ctx, _cache) => {
  const _component_v_text_field = __mf_22("v-text-field");
  const _component_v_col = __mf_22("v-col");
  const _component_v_btn = __mf_22("v-btn");
  const _component_v_row = __mf_22("v-row");
  const _component_v_checkbox = __mf_22("v-checkbox");
  const _component_v_skeleton_loader = __mf_22("v-skeleton-loader");
  const _component_v_card_title = __mf_22("v-card-title");
  const _component_v_icon = __mf_22("v-icon");
  const _component_v_tooltip = __mf_22("v-tooltip");
  const _component_v_card_item = __mf_22("v-card-item");
  const _component_v_chip = __mf_22("v-chip");
  const _component_v_card_text = __mf_22("v-card-text");
  const _component_v_spacer = __mf_22("v-spacer");
  const _component_v_card_actions = __mf_22("v-card-actions");
  const _component_v_card = __mf_22("v-card");

  return (__mf_19(), __mf_13("div", _hoisted_1, [
    __mf_16(_component_v_row, {
      dense: "",
      align: "center"
    }, {
      default: __mf_24(() => [
        __mf_16(_component_v_col, {
          cols: "12",
          md: "9"
        }, {
          default: __mf_24(() => [
            __mf_16(_component_v_text_field, {
              modelValue: keyword.value,
              "onUpdate:modelValue": _cache[0] || (_cache[0] = $event => ((keyword).value = $event)),
              label: "搜索关键词",
              placeholder: "片名 / 关键词",
              density: "compact",
              variant: "outlined",
              "hide-details": "auto",
              clearable: "",
              onKeyup: __mf_1(submit, ["enter"])
            }, null, 8, ["modelValue"])
          ]),
          _: 1
        }),
        __mf_16(_component_v_col, {
          cols: "12",
          md: "3",
          class: "d-flex align-center ga-2"
        }, {
          default: __mf_24(() => [
            __mf_16(_component_v_btn, {
              color: "primary",
              block: "",
              loading: __props.loading,
              disabled: !keyword.value.trim(),
              onClick: submit
            }, {
              default: __mf_24(() => [...(_cache[5] || (_cache[5] = [
                __mf_15(" 搜索 ", -1)
              ]))]),
              _: 1
            }, 8, ["loading", "disabled"])
          ]),
          _: 1
        })
      ]),
      _: 1
    }),
    (__props.error)
      ? (__mf_19(), __mf_13("div", _hoisted_2, __mf_8(__props.error), 1))
      : __mf_12("", true),
    (__props.items.length)
      ? (__mf_19(), __mf_13("div", _hoisted_3, [
          __mf_16(_component_v_checkbox, {
            modelValue: allChecked.value,
            "onUpdate:modelValue": [
              _cache[1] || (_cache[1] = $event => ((allChecked).value = $event)),
              toggleAll
            ],
            density: "compact",
            "hide-details": "",
            label: "全选"
          }, null, 8, ["modelValue"]),
          __mf_16(_component_v_btn, {
            size: "small",
            color: "primary",
            variant: "tonal",
            disabled: !selectedRows.value.length || __props.transferring,
            loading: __props.batching,
            onClick: emitBatch
          }, {
            default: __mf_24(() => [
              __mf_15(" 批量转存" + __mf_8(selectedRows.value.length ? ` (${selectedRows.value.length})` : ''), 1)
            ]),
            _: 1
          }, 8, ["disabled", "loading"])
        ]))
      : __mf_12("", true),
    (__props.loading && !__props.items.length)
      ? (__mf_19(), __mf_13("div", _hoisted_4, [
          (__mf_19(), __mf_13(__mf_9, null, __mf_20(4, (n) => {
            return __mf_16(_component_v_skeleton_loader, {
              key: n,
              type: "article",
              class: "result-skel"
            })
          }), 64))
        ]))
      : (__props.items.length)
        ? (__mf_19(), __mf_13("div", _hoisted_5, [
            (__mf_19(true), __mf_13(__mf_9, null, __mf_20(__props.items, (row, idx) => {
              return (__mf_19(), __mf_11(_component_v_card, {
                key: rowKey(row, idx),
                class: __mf_7(["result-card", { 'is-selected': isSelected(row) }]),
                variant: "elevated",
                onClick: $event => (onCardClick(row))
              }, {
                default: __mf_24(() => [
                  __mf_14("div", {
                    class: "result-card__check",
                    onClick: _cache[2] || (_cache[2] = __mf_2(() => {}, ["stop"]))
                  }, [
                    __mf_16(_component_v_checkbox, {
                      "model-value": isSelected(row),
                      density: "compact",
                      "hide-details": "",
                      "onUpdate:modelValue": (v) => toggleOne(row, v)
                    }, null, 8, ["model-value", "onUpdate:modelValue"])
                  ]),
                  __mf_16(_component_v_card_item, { class: "pb-1" }, {
                    append: __mf_24(() => [
                      (row.shareurl)
                        ? (__mf_19(), __mf_11(_component_v_btn, {
                            key: 0,
                            icon: "",
                            size: "small",
                            variant: "text",
                            href: row.shareurl,
                            target: "_blank",
                            rel: "noopener noreferrer",
                            onClick: _cache[3] || (_cache[3] = __mf_2(() => {}, ["stop"]))
                          }, {
                            default: __mf_24(() => [
                              __mf_16(_component_v_icon, { size: "20" }, {
                                default: __mf_24(() => [...(_cache[6] || (_cache[6] = [
                                  __mf_15("mdi-open-in-new", -1)
                                ]))]),
                                _: 1
                              }),
                              __mf_16(_component_v_tooltip, {
                                activator: "parent",
                                location: "top"
                              }, {
                                default: __mf_24(() => [...(_cache[7] || (_cache[7] = [
                                  __mf_15("打开分享", -1)
                                ]))]),
                                _: 1
                              })
                            ]),
                            _: 1
                          }, 8, ["href"]))
                        : __mf_12("", true),
                      __mf_16(_component_v_btn, {
                        icon: "",
                        size: "small",
                        variant: "text",
                        color: "primary",
                        disabled: !canTransfer(row),
                        loading: isTransferring(row),
                        onClick: __mf_2($event => (_ctx.$emit('transfer', row)), ["stop"])
                      }, {
                        default: __mf_24(() => [
                          __mf_16(_component_v_icon, { size: "20" }, {
                            default: __mf_24(() => [...(_cache[8] || (_cache[8] = [
                              __mf_15("mdi-cloud-download-outline", -1)
                            ]))]),
                            _: 1
                          }),
                          __mf_16(_component_v_tooltip, {
                            activator: "parent",
                            location: "top"
                          }, {
                            default: __mf_24(() => [...(_cache[9] || (_cache[9] = [
                              __mf_15("转存", -1)
                            ]))]),
                            _: 1
                          })
                        ]),
                        _: 1
                      }, 8, ["disabled", "loading", "onClick"])
                    ]),
                    default: __mf_24(() => [
                      __mf_16(_component_v_card_title, { class: "result-card__title text-wrap" }, {
                        default: __mf_24(() => [
                          __mf_15(__mf_8(row.title || '未命名资源'), 1)
                        ]),
                        _: 2
                      }, 1024)
                    ]),
                    _: 2
                  }, 1024),
                  __mf_16(_component_v_card_text, { class: "pt-0 pb-2" }, {
                    default: __mf_24(() => [
                      __mf_14("div", _hoisted_6, [
                        (sourceLabel(row))
                          ? (__mf_19(), __mf_11(_component_v_chip, {
                              key: 0,
                              size: "small",
                              variant: "tonal",
                              color: "primary"
                            }, {
                              default: __mf_24(() => [
                                __mf_15(__mf_8(sourceLabel(row)), 1)
                              ]),
                              _: 2
                            }, 1024))
                          : __mf_12("", true),
                        (qualityLabel(row))
                          ? (__mf_19(), __mf_11(_component_v_chip, {
                              key: 1,
                              size: "small",
                              variant: "tonal",
                              color: "info"
                            }, {
                              default: __mf_24(() => [
                                __mf_15(__mf_8(qualityLabel(row)), 1)
                              ]),
                              _: 2
                            }, 1024))
                          : __mf_12("", true),
                        (formatSize(row.size))
                          ? (__mf_19(), __mf_11(_component_v_chip, {
                              key: 2,
                              size: "small",
                              variant: "tonal",
                              color: "warning"
                            }, {
                              default: __mf_24(() => [
                                __mf_15(__mf_8(formatSize(row.size)), 1)
                              ]),
                              _: 2
                            }, 1024))
                          : __mf_12("", true),
                        (row.pubdate)
                          ? (__mf_19(), __mf_11(_component_v_chip, {
                              key: 3,
                              size: "small",
                              variant: "tonal"
                            }, {
                              default: __mf_24(() => [
                                __mf_15(__mf_8(row.pubdate), 1)
                              ]),
                              _: 2
                            }, 1024))
                          : __mf_12("", true),
                        (row.password)
                          ? (__mf_19(), __mf_11(_component_v_chip, {
                              key: 4,
                              size: "small",
                              variant: "tonal",
                              color: "secondary"
                            }, {
                              default: __mf_24(() => [
                                __mf_15(" 提取码 " + __mf_8(row.password), 1)
                              ]),
                              _: 2
                            }, 1024))
                          : __mf_12("", true)
                      ])
                    ]),
                    _: 2
                  }, 1024),
                  __mf_16(_component_v_card_actions, { class: "pt-0 px-4 pb-3" }, {
                    default: __mf_24(() => [
                      (row.shareurl)
                        ? (__mf_19(), __mf_11(_component_v_btn, {
                            key: 0,
                            size: "small",
                            variant: "text",
                            href: row.shareurl,
                            target: "_blank",
                            rel: "noopener noreferrer",
                            onClick: _cache[4] || (_cache[4] = __mf_2(() => {}, ["stop"]))
                          }, {
                            default: __mf_24(() => [...(_cache[10] || (_cache[10] = [
                              __mf_15(" 打开 ", -1)
                            ]))]),
                            _: 1
                          }, 8, ["href"]))
                        : __mf_12("", true),
                      __mf_16(_component_v_spacer),
                      __mf_16(_component_v_btn, {
                        size: "small",
                        color: "primary",
                        variant: "tonal",
                        disabled: !canTransfer(row),
                        loading: isTransferring(row),
                        onClick: __mf_2($event => (_ctx.$emit('transfer', row)), ["stop"])
                      }, {
                        default: __mf_24(() => [...(_cache[11] || (_cache[11] = [
                          __mf_15(" 转存 ", -1)
                        ]))]),
                        _: 1
                      }, 8, ["disabled", "loading", "onClick"])
                    ]),
                    _: 2
                  }, 1024)
                ]),
                _: 2
              }, 1032, ["class", "onClick"]))
            }), 128))
          ]))
        : (__props.searched && !__props.loading)
          ? (__mf_19(), __mf_13("div", _hoisted_7, [
              __mf_16(_component_v_icon, {
                size: "40",
                class: "mb-2",
                style: {"opacity":"0.35"}
              }, {
                default: __mf_24(() => [...(_cache[12] || (_cache[12] = [
                  __mf_15("mdi-magnify-close", -1)
                ]))]),
                _: 1
              }),
              _cache[13] || (_cache[13] = __mf_14("div", { class: "text-body-2 text-medium-emphasis" }, "没有找到可转存的夸克分享", -1)),
              _cache[14] || (_cache[14] = __mf_14("div", { class: "text-caption text-medium-emphasis mt-1" }, "换个关键词，或检查搜索源是否启用", -1))
            ]))
          : __mf_12("", true)
  ]))
}
}

};
const SearchPanel = /*#__PURE__*/_export_sfc(_sfc_main, [['__scopeId',"data-v-3be2609f"]]);

/**
 * Shared workbench state for Page / AppPage.
 * @param {() => { api: object, pluginId: string }} getProps
 */
function useWorkbench(getProps) {
  const pageTab = __mf_5('workbench');
  const workMode = __mf_5('search');
  const overview = __mf_5({});
  const history = __mf_5([]);
  const historyFilter = __mf_5('all');
  const loading = __mf_5(false);
  const clearing = __mf_5(false);
  const transferring = __mf_5(false);
  const transferringKey = __mf_5('');
  const batchRemaining = __mf_5(0);
  const testing = __mf_5(false);
  const searching = __mf_5(false);
  const searchDone = __mf_5(false);
  const searchError = __mf_5('');
  const searchResults = __mf_5([]);
  const snackbar = __mf_4({ show: false, text: '', color: 'success' });

  const client = __mf_10(() => {
    const { api, pluginId } = getProps();
    return usePluginApi(api, pluginId)
  });

  const filteredHistory = __mf_10(() => {
    const list = Array.isArray(history.value) ? history.value : [];
    if (historyFilter.value === 'ok') return list.filter((r) => Boolean(r.ok))
    if (historyFilter.value === 'fail') return list.filter((r) => !r.ok)
    return list
  });

  function toast(text, color = 'success') {
    snackbar.text = text;
    snackbar.color = color;
    snackbar.show = true;
  }

  async function reload() {
    const { api, pluginId } = getProps();
    if (!api || !pluginId) return
    loading.value = true;
    try {
      const [ov, hi] = await Promise.all([
        client.value.getOverview(),
        client.value.getHistory(),
      ]);
      if (ov.ok) overview.value = ov.data || {};
      if (hi.ok) history.value = Array.isArray(hi.data) ? hi.data : [];
    } catch (e) {
      toast(e?.message || String(e), 'error');
    } finally {
      loading.value = false;
    }
  }

  async function clearHistory() {
    clearing.value = true;
    try {
      const res = await client.value.clearHistory();
      toast(res.message || (res.ok ? '已清空历史' : '清空失败'), res.ok ? 'success' : 'error');
      if (res.ok) {
        history.value = [];
        await reload();
      }
    } catch (e) {
      toast(e?.message || String(e), 'error');
    } finally {
      clearing.value = false;
    }
  }

  async function onSearch(keyword) {
    searching.value = true;
    searchError.value = '';
    searchDone.value = false;
    try {
      const res = await client.value.search(keyword);
      searchResults.value = res.data || [];
      searchDone.value = true;
      if (!res.ok) {
        searchError.value = res.message || '搜索失败';
        toast(searchError.value, 'error');
      }
    } catch (e) {
      searchError.value = e?.message || String(e);
      searchResults.value = [];
      searchDone.value = true;
      toast(searchError.value, 'error');
    } finally {
      searching.value = false;
    }
  }

  async function onTransfer(payload) {
    transferring.value = true;
    try {
      const res = await client.value.transfer(payload);
      toast(res.message || (res.ok ? '已提交' : '转存失败'), res.ok ? 'success' : 'error');
      if (res.ok) await reload();
      return res
    } catch (e) {
      toast(e?.message || String(e), 'error');
      return { ok: false }
    } finally {
      transferring.value = false;
    }
  }

  async function onSearchTransfer(row) {
    transferringKey.value = row.shareurl || '';
    transferring.value = true;
    try {
      await onTransfer({
        shareurl: row.shareurl || '',
        title: row.title || '',
        password: row.password || '',
      });
    } finally {
      transferringKey.value = '';
    }
  }

  async function onBatchTransfer(rows) {
    const list = (rows || []).filter((r) => r?.shareurl);
    if (!list.length) return
    batchRemaining.value = list.length;
    let okCount = 0;
    for (const row of list) {
      transferringKey.value = row.shareurl || '';
      const res = await onTransfer({
        shareurl: row.shareurl || '',
        title: row.title || '',
        password: row.password || '',
      });
      if (res?.ok) okCount += 1;
      batchRemaining.value = Math.max(0, batchRemaining.value - 1);
    }
    transferringKey.value = '';
    toast(`批量转存完成：成功 ${okCount}/${list.length}`, okCount ? 'success' : 'error');
  }

  async function onRetry(row) {
    await onTransfer({
      shareurl: row.shareurl || row.url || '',
      title: row.title || row.resource_name || '',
      password: row.password || '',
    });
  }

  async function onTest() {
    testing.value = true;
    try {
      const res = await client.value.runTest();
      const summary = formatTestSummary(res);
      toast(summary, res.ok ? 'success' : 'error');
    } catch (e) {
      toast(e?.message || String(e), 'error');
    } finally {
      testing.value = false;
    }
  }

  __mf_23(pageTab, (tab) => {
    if (tab === 'history' || tab === 'workbench') reload();
  });

  __mf_18(reload);

  return {
    pageTab,
    workMode,
    overview,
    history,
    historyFilter,
    filteredHistory,
    loading,
    clearing,
    transferring,
    transferringKey,
    batchRemaining,
    testing,
    searching,
    searchDone,
    searchError,
    searchResults,
    snackbar,
    toast,
    reload,
    clearHistory,
    onSearch,
    onTransfer,
    onSearchTransfer,
    onBatchTransfer,
    onRetry,
    onTest,
  }
}

export { SourceStatus as S, _sfc_main$3 as _, SearchPanel as a, _sfc_main$1 as b, useWorkbench as u };
