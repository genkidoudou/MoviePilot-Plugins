# -*- coding: utf-8 -*-
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PLUGIN = ROOT / "plugins.v3" / "quarkpansearch"
sys.path.insert(0, str(PLUGIN))

from core.storage import PluginStore  # noqa: E402
from handlers.download import TransferRequest, TransferService  # noqa: E402


URL = "https://pan.quark.cn/s/abc123"


class FakeQas:
    def __init__(self) -> None:
        self.calls: list[tuple] = []
        self.check_result: tuple = (True, "分享有效，共 1 项", {"title": "t", "count": 1})
        self.add_result: tuple = (True, "已写入", {})
        self.run_result: tuple = (True, "已执行", {})

    def check_share(self, shareurl: str):
        self.calls.append(("check_share", shareurl))
        return self.check_result

    def add_task(
        self,
        taskname: str,
        shareurl: str,
        savepath: str,
        pattern: str = "",
        replace: str = "",
        addition=None,
    ):
        self.calls.append(
            ("add_task", taskname, shareurl, savepath, pattern, replace, addition)
        )
        return self.add_result

    def run_now(
        self,
        taskname: str,
        shareurl: str,
        savepath: str,
        pattern: str = "",
        replace: str = "",
        addition=None,
    ):
        self.calls.append(
            ("run_now", taskname, shareurl, savepath, pattern, replace, addition)
        )
        return self.run_result


def _store() -> PluginStore:
    data: dict = {}
    return PluginStore(lambda k: data.get(k), lambda k, v: data.__setitem__(k, v))


def _service(
    qas: FakeQas | None = None,
    store: PluginStore | None = None,
    config: dict | None = None,
    interval_ok: bool = True,
    interval_msg: str = "",
    after=None,
) -> tuple[TransferService, FakeQas, PluginStore]:
    qas = qas or FakeQas()
    store = store or _store()
    cfg = {
        "run_now": True,
        "persist_task": False,
        "precheck_share": True,
        "auto_unarchive_enable": False,
    }
    if config:
        cfg.update(config)
    svc = TransferService(
        qas_client=qas,
        store=store,
        config_getter=lambda: cfg,
        interval_guard=lambda: (interval_ok, interval_msg),
        build_savepath=lambda req: req.savepath or "/MoviePilot/测试",
        after_success=after,
    )
    return svc, qas, store


class TransferServiceTests(unittest.TestCase):
    def test_blacklisted_short_circuit(self):
        store = _store()
        store.blacklist(URL, reason="expired", ttl_seconds=86400)
        svc, qas, _ = _service(store=store)
        result = svc.transfer(TransferRequest(shareurl=URL, title="黑名单"))
        self.assertFalse(result.ok)
        self.assertTrue(result.message.startswith("分享已拉黑:"))
        self.assertEqual(qas.calls, [])

    def test_precheck_fail(self):
        qas = FakeQas()
        qas.check_result = (False, "分享地址已失效", {})
        svc, qas, _ = _service(qas=qas)
        result = svc.transfer(TransferRequest(shareurl=URL, title="失效"))
        self.assertFalse(result.ok)
        self.assertIn("预检", result.message)
        self.assertIn("失效", result.message)
        names = [c[0] for c in qas.calls]
        self.assertEqual(names, ["check_share"])

    def test_happy_path_calls_qas_run_now(self):
        done: list = []
        svc, qas, _ = _service(after=lambda res, req: done.append((res, req)))
        req = TransferRequest(shareurl=URL + "/", password="", title="好片", savepath="/MoviePilot/电影/好片")
        result = svc.transfer(req)
        self.assertTrue(result.ok)
        self.assertEqual(result.savepath, "/MoviePilot/电影/好片")
        names = [c[0] for c in qas.calls]
        self.assertIn("check_share", names)
        self.assertIn("run_now", names)
        self.assertNotIn("add_task", names)
        run = [c for c in qas.calls if c[0] == "run_now"][0]
        self.assertEqual(run[2], "https://pan.quark.cn/s/abc123")
        self.assertEqual(run[3], "/MoviePilot/电影/好片")
        self.assertEqual(len(done), 1)
        self.assertTrue(done[0][0].ok)

    def test_interval_guard_block(self):
        svc, qas, _ = _service(interval_ok=False, interval_msg="全局限速中，请稍后再试")
        result = svc.transfer(TransferRequest(shareurl=URL, title="限速"))
        self.assertFalse(result.ok)
        self.assertIn("全局限速", result.message)
        self.assertEqual(qas.calls, [])


if __name__ == "__main__":
    unittest.main()
