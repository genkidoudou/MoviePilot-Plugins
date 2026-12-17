import { _ as __mf_19, j as __mf_11, S as SettingsForm } from './SettingsForm-dHnLPFK1.js';

const _sfc_main = {
  __name: 'Config',
  props: {
  api: { type: Object, default: () => ({}) },
  pluginId: { type: String, default: '' },
  navKey: { type: String, default: 'main' },
  initialConfig: { type: Object, default: null },
  embedded: { type: Boolean, default: false },
},
  emits: ['save', 'close', 'switch'],
  setup(__props, { emit: __emit }) {



const emit = __emit;

return (_ctx, _cache) => {
  return (__mf_19(), __mf_11(SettingsForm, {
    api: __props.api,
    "plugin-id": __props.pluginId,
    "nav-key": __props.navKey,
    "initial-config": __props.initialConfig,
    embedded: __props.embedded,
    onSave: _cache[0] || (_cache[0] = (payload) => emit('save', payload)),
    onClose: _cache[1] || (_cache[1] = $event => (emit('close'))),
    onSwitch: _cache[2] || (_cache[2] = $event => (emit('switch')))
  }, null, 8, ["api", "plugin-id", "nav-key", "initial-config", "embedded"]))
}
}

};

export { _sfc_main as default };
