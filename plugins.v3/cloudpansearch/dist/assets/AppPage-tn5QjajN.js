import { e as _export_sfc, u as useNarrow, f as __mf_22, _ as __mf_19, a as __mf_13, b as __mf_14, c as __mf_16, g as __mf_6, h as __mf_24, i as __mf_15, j as __mf_11, k as __mf_12, l as __mf_3, S as SettingsForm, m as __mf_8 } from './SettingsForm-dHnLPFK1.js';
import { u as useWorkbench, S as SourceStatus, a as SearchPanel, _ as _sfc_main$1, b as _sfc_main$2 } from './useWorkbench-DSobsHYu.js';

const _hoisted_1 = { class: "plugin-root app-page" };
const _hoisted_2 = { class: "app-head" };
const _hoisted_3 = { class: "app-head__actions" };
const _hoisted_4 = { class: "page-toolbar" };
const _hoisted_5 = {
  key: 1,
  class: "workbench"
};
const _hoisted_6 = { class: "workbench__body" };
const _hoisted_7 = {
  key: 3,
  class: "history-pane"
};
const _hoisted_8 = { class: "history-pane__filters" };
const _hoisted_9 = { class: "snack-pre" };


const _sfc_main = {
  __name: 'AppPage',
  props: {
  api: { type: Object, default: () => ({}) },
  pluginId: { type: String, default: '' },
  navKey: { type: String, default: 'main' },
},
  setup(__props) {

const props = __props;

const { narrow } = useNarrow(720);
const tabItems = [
  { title: '工作台', value: 'workbench' },
  { title: '设置', value: 'settings' },
  { title: '转存历史', value: 'history' },
];

const {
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
  reload,
  clearHistory,
  onSearch,
  onTransfer,
  onSearchTransfer,
  onBatchTransfer,
  onRetry,
  onTest,
} = useWorkbench(() => props);

return (_ctx, _cache) => {
  const _component_v_btn = __mf_22("v-btn");
  const _component_v_select = __mf_22("v-select");
  const _component_v_btn_toggle = __mf_22("v-btn-toggle");
  const _component_v_chip = __mf_22("v-chip");
  const _component_v_chip_group = __mf_22("v-chip-group");
  const _component_v_snackbar = __mf_22("v-snackbar");

  return (__mf_19(), __mf_13("div", _hoisted_1, [
    __mf_14("div", _hoisted_2, [
      _cache[7] || (_cache[7] = __mf_14("div", null, [
        __mf_14("div", { class: "app-head__title" }, "云盘搜"),
        __mf_14("div", { class: "app-head__sub" }, "搜索网盘分享并转存入库")
      ], -1)),
      __mf_14("div", _hoisted_3, [
        __mf_16(_component_v_btn, {
          size: "small",
          variant: "text",
          loading: __mf_6(testing),
          onClick: __mf_6(onTest)
        }, {
          default: __mf_24(() => [...(_cache[5] || (_cache[5] = [
            __mf_15("连通性测试", -1)
          ]))]),
          _: 1
        }, 8, ["loading", "onClick"]),
        (__mf_6(pageTab) !== 'settings')
          ? (__mf_19(), __mf_11(_component_v_btn, {
              key: 0,
              size: "small",
              variant: "text",
              loading: __mf_6(loading),
              onClick: __mf_6(reload)
            }, {
              default: __mf_24(() => [...(_cache[6] || (_cache[6] = [
                __mf_15(" 刷新 ", -1)
              ]))]),
              _: 1
            }, 8, ["loading", "onClick"]))
          : __mf_12("", true)
      ])
    ]),
    __mf_14("div", _hoisted_4, [
      (__mf_6(narrow))
        ? (__mf_19(), __mf_11(_component_v_select, {
            key: 0,
            modelValue: __mf_6(pageTab),
            "onUpdate:modelValue": _cache[0] || (_cache[0] = $event => (__mf_3(pageTab) ? (pageTab).value = $event : null)),
            items: tabItems,
            "item-title": "title",
            "item-value": "value",
            density: "compact",
            variant: "outlined",
            "hide-details": "",
            class: "page-tab-select"
          }, null, 8, ["modelValue"]))
        : (__mf_19(), __mf_11(_component_v_btn_toggle, {
            key: 1,
            modelValue: __mf_6(pageTab),
            "onUpdate:modelValue": _cache[1] || (_cache[1] = $event => (__mf_3(pageTab) ? (pageTab).value = $event : null)),
            density: "compact",
            color: "primary",
            variant: "outlined",
            divided: "",
            mandatory: ""
          }, {
            default: __mf_24(() => [
              __mf_16(_component_v_btn, {
                value: "workbench",
                size: "small"
              }, {
                default: __mf_24(() => [...(_cache[8] || (_cache[8] = [
                  __mf_15("工作台", -1)
                ]))]),
                _: 1
              }),
              __mf_16(_component_v_btn, {
                value: "settings",
                size: "small"
              }, {
                default: __mf_24(() => [...(_cache[9] || (_cache[9] = [
                  __mf_15("设置", -1)
                ]))]),
                _: 1
              }),
              __mf_16(_component_v_btn, {
                value: "history",
                size: "small"
              }, {
                default: __mf_24(() => [...(_cache[10] || (_cache[10] = [
                  __mf_15("转存历史", -1)
                ]))]),
                _: 1
              })
            ]),
            _: 1
          }, 8, ["modelValue"]))
    ]),
    (__mf_6(pageTab) === 'workbench')
      ? (__mf_19(), __mf_11(SourceStatus, {
          key: 0,
          class: "app-status",
          subtle: "",
          overview: __mf_6(overview)
        }, null, 8, ["overview"]))
      : __mf_12("", true),
    (__mf_6(pageTab) === 'workbench')
      ? (__mf_19(), __mf_13("section", _hoisted_5, [
          __mf_16(_component_v_btn_toggle, {
            modelValue: __mf_6(workMode),
            "onUpdate:modelValue": _cache[2] || (_cache[2] = $event => (__mf_3(workMode) ? (workMode).value = $event : null)),
            class: "workbench__toggle",
            density: "compact",
            color: "primary",
            variant: "outlined",
            divided: "",
            mandatory: ""
          }, {
            default: __mf_24(() => [
              __mf_16(_component_v_btn, {
                value: "search",
                size: "small"
              }, {
                default: __mf_24(() => [...(_cache[11] || (_cache[11] = [
                  __mf_15("搜索", -1)
                ]))]),
                _: 1
              }),
              __mf_16(_component_v_btn, {
                value: "transfer",
                size: "small"
              }, {
                default: __mf_24(() => [...(_cache[12] || (_cache[12] = [
                  __mf_15("粘贴转存", -1)
                ]))]),
                _: 1
              })
            ]),
            _: 1
          }, 8, ["modelValue"]),
          __mf_14("div", _hoisted_6, [
            (__mf_6(workMode) === 'search')
              ? (__mf_19(), __mf_11(SearchPanel, {
                  key: 0,
                  loading: __mf_6(searching),
                  items: __mf_6(searchResults),
                  searched: __mf_6(searchDone),
                  error: __mf_6(searchError),
                  "transferring-key": __mf_6(transferringKey),
                  transferring: __mf_6(transferring),
                  batching: __mf_6(batchRemaining) > 0,
                  onSearch: __mf_6(onSearch),
                  onTransfer: __mf_6(onSearchTransfer),
                  onBatchTransfer: __mf_6(onBatchTransfer)
                }, null, 8, ["loading", "items", "searched", "error", "transferring-key", "transferring", "batching", "onSearch", "onTransfer", "onBatchTransfer"]))
              : (__mf_19(), __mf_11(_sfc_main$1, {
                  key: 1,
                  loading: __mf_6(transferring) && !__mf_6(transferringKey),
                  onSubmit: __mf_6(onTransfer)
                }, null, 8, ["loading", "onSubmit"]))
          ])
        ]))
      : (__mf_6(pageTab) === 'settings')
        ? (__mf_19(), __mf_11(SettingsForm, {
            key: 2,
            embedded: "",
            api: __props.api,
            "plugin-id": __props.pluginId,
            "nav-key": __props.navKey,
            onSave: __mf_6(reload)
          }, null, 8, ["api", "plugin-id", "nav-key", "onSave"]))
        : (__mf_19(), __mf_13("div", _hoisted_7, [
            __mf_14("div", _hoisted_8, [
              __mf_16(_component_v_chip_group, {
                modelValue: __mf_6(historyFilter),
                "onUpdate:modelValue": _cache[3] || (_cache[3] = $event => (__mf_3(historyFilter) ? (historyFilter).value = $event : null)),
                "selected-class": "text-primary",
                mandatory: "",
                density: "compact"
              }, {
                default: __mf_24(() => [
                  __mf_16(_component_v_chip, {
                    size: "small",
                    filter: "",
                    value: "all"
                  }, {
                    default: __mf_24(() => [...(_cache[13] || (_cache[13] = [
                      __mf_15("全部", -1)
                    ]))]),
                    _: 1
                  }),
                  __mf_16(_component_v_chip, {
                    size: "small",
                    filter: "",
                    value: "ok"
                  }, {
                    default: __mf_24(() => [...(_cache[14] || (_cache[14] = [
                      __mf_15("成功", -1)
                    ]))]),
                    _: 1
                  }),
                  __mf_16(_component_v_chip, {
                    size: "small",
                    filter: "",
                    value: "fail"
                  }, {
                    default: __mf_24(() => [...(_cache[15] || (_cache[15] = [
                      __mf_15("失败", -1)
                    ]))]),
                    _: 1
                  })
                ]),
                _: 1
              }, 8, ["modelValue"]),
              __mf_16(_component_v_btn, {
                size: "small",
                variant: "text",
                color: "error",
                loading: __mf_6(clearing),
                disabled: !__mf_6(history).length,
                onClick: __mf_6(clearHistory)
              }, {
                default: __mf_24(() => [...(_cache[16] || (_cache[16] = [
                  __mf_15(" 清空历史 ", -1)
                ]))]),
                _: 1
              }, 8, ["loading", "disabled", "onClick"])
            ]),
            __mf_16(_sfc_main$2, {
              items: __mf_6(filteredHistory),
              loading: __mf_6(loading),
              onRefresh: __mf_6(reload),
              onRetry: __mf_6(onRetry)
            }, null, 8, ["items", "loading", "onRefresh", "onRetry"])
          ])),
    __mf_16(_component_v_snackbar, {
      modelValue: __mf_6(snackbar).show,
      "onUpdate:modelValue": _cache[4] || (_cache[4] = $event => ((__mf_6(snackbar).show) = $event)),
      color: __mf_6(snackbar).color,
      timeout: "4200",
      "multi-line": ""
    }, {
      default: __mf_24(() => [
        __mf_14("pre", _hoisted_9, __mf_8(__mf_6(snackbar).text), 1)
      ]),
      _: 1
    }, 8, ["modelValue", "color"])
  ]))
}
}

};
const AppPage = /*#__PURE__*/_export_sfc(_sfc_main, [['__scopeId',"data-v-23a11847"]]);

export { AppPage as default };
