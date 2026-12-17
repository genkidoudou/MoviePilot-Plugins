import { _ as __mf_19, a as __mf_13, b as __mf_14, c as __mf_16, d as __mf_0 } from './SettingsForm-dHnLPFK1.js';
import _sfc_main$1 from './Config-BLURPtPZ.js';

true&&(function polyfill() {
  const relList = document.createElement("link").relList;
  if (relList && relList.supports && relList.supports("modulepreload")) {
    return;
  }
  for (const link of document.querySelectorAll('link[rel="modulepreload"]')) {
    processPreload(link);
  }
  new MutationObserver((mutations) => {
    for (const mutation of mutations) {
      if (mutation.type !== "childList") {
        continue;
      }
      for (const node of mutation.addedNodes) {
        if (node.tagName === "LINK" && node.rel === "modulepreload")
          processPreload(node);
      }
    }
  }).observe(document, { childList: true, subtree: true });
  function getFetchOpts(link) {
    const fetchOpts = {};
    if (link.integrity) fetchOpts.integrity = link.integrity;
    if (link.referrerPolicy) fetchOpts.referrerPolicy = link.referrerPolicy;
    if (link.crossOrigin === "use-credentials")
      fetchOpts.credentials = "include";
    else if (link.crossOrigin === "anonymous") fetchOpts.credentials = "omit";
    else fetchOpts.credentials = "same-origin";
    return fetchOpts;
  }
  function processPreload(link) {
    if (link.ep)
      return;
    link.ep = true;
    const fetchOpts = getFetchOpts(link);
    fetch(link.href, fetchOpts);
  }
}());

const _hoisted_1 = { class: "pa-4" };

const _sfc_main = {
  __name: 'App',
  setup(__props) {


return (_ctx, _cache) => {
  return (__mf_19(), __mf_13("div", _hoisted_1, [
    _cache[0] || (_cache[0] = __mf_14("div", { class: "text-h6 mb-4" }, "CloudPanSearch local preview", -1)),
    __mf_16(_sfc_main$1, {
      api: {},
      "plugin-id": "CloudPanSearch"
    })
  ]))
}
}

};

__mf_0(_sfc_main).mount('#app');
