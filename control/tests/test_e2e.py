"""端到端：真实 OPC UA 服务端 + 客户端，硬件换成 FakeGripperController。

    pytest -q tests
"""
import asyncio
import os
import socket
import sys

import pytest

sys.path.insert(0, os.path.dirname(__file__))
from fake_driver import FakeGripperController  # noqa: E402

from gripper_control.server import opcua_server  # noqa: E402
from gripper_control.client import actions  # noqa: E402
from gripper_control.client.config import AppConfig  # noqa: E402
from gripper_control.client.store import Store  # noqa: E402


def _free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


async def _start_server(monkeypatch, tmp_path, object_at=None):
    port = _free_port()
    monkeypatch.setitem(opcua_server.GRIPPER_SERVER, "HOST", "127.0.0.1")
    monkeypatch.setitem(opcua_server.GRIPPER_SERVER, "PORT", port)
    monkeypatch.setitem(opcua_server.GRIPPER_SERVER, "CERT_PATH", str(tmp_path / "none.der"))
    monkeypatch.setitem(opcua_server.GRIPPER_SERVER, "KEY_PATH", str(tmp_path / "none.pem"))
    monkeypatch.setattr(opcua_server, "GripperController", lambda: FakeGripperController(object_at))
    task = asyncio.create_task(opcua_server.main())
    cfg = AppConfig(GRIPPER_ENDPOINT=f"opc.tcp://127.0.0.1:{port}/freeopcua/server/",
                    DEFAULT_TIMEOUT=5.0)
    for _ in range(100):
        try:
            sess = await actions.start_monitoring(cfg, subscribe=False)
            return task, cfg, sess
        except Exception:
            await asyncio.sleep(0.1)
    task.cancel()
    raise RuntimeError("server did not start")


async def _stop(task, sess):
    await actions.stop_monitoring(sess)
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass


def test_open_close_with_object(monkeypatch, tmp_path):
    async def run():
        task, cfg, sess = await _start_server(monkeypatch, tmp_path, object_at=4000)
        try:
            info = await sess.read_device_config()
            assert info["MODEL_NUMBER"] == 1020

            assert await actions.open_gripper(sess) is True

            ok, why = await actions.grip_and_check(sess, closed_position=5900)
            assert ok, why
            state = await sess.read_state()
            assert state.is_gripping and state.force >= 200

            assert await actions.release(sess) is True
        finally:
            await _stop(task, sess)
    asyncio.run(run())


def test_close_empty_is_reported_as_miss(monkeypatch, tmp_path):
    async def run():
        task, cfg, sess = await _start_server(monkeypatch, tmp_path, object_at=None)
        try:
            ok, why = await actions.grip_and_check(sess, closed_position=5900)
            assert not ok and "夹空" in why
        finally:
            await _stop(task, sess)
    asyncio.run(run())


def test_move_torque_mode_and_subscription(monkeypatch, tmp_path):
    async def run():
        task, cfg, sess = await _start_server(monkeypatch, tmp_path)
        seen = []
        sub = None
        try:
            assert await actions.move_to(sess, 3000, wait_to_reach=True) is True
            assert await actions.set_operating_mode(sess) is True          # 默认模式 5
            assert await actions.set_torque(sess, False) is True
            await asyncio.sleep(0.3)
            state = await sess.read_state()
            assert state.operating_mode == 5 and state.torque_enabled is False

            sub = await actions.start_monitoring(cfg, on_update=seen.append)
            await asyncio.sleep(0.8)
            assert seen, "subscription delivered no updates"

            store = Store("memory")
            assert store.bulk_save_gripper(seen) == len(seen)
        finally:
            if sub:
                await actions.stop_monitoring(sub)
            await _stop(task, sess)
    asyncio.run(run())


def test_sqlite_store(tmp_path):
    from gripper_control.client.objects import GripperState
    st = Store(f"sqlite:///{tmp_path / 'g.db'}")
    st.save_gripper_state(GripperState(position=1, force=300, is_gripping=True))
    assert st.bulk_save_gripper([GripperState(), GripperState()]) == 2
    st.save_event("grip", {"ok": True})
    assert st.list_events()[0][0] == "grip"
    n = st.conn.execute("SELECT COUNT(*) FROM gripper").fetchone()[0]
    st.close()
    assert n == 3
