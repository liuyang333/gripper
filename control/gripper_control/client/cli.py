# 命令行入口（夹爪）
# gripper_control/client/cli.py
#
# 取自 Data_Function/ABB/Client/main.py 的 monitor（只保留夹爪）和 grip 两个命令，逻辑未改。
# move / demo / io 依赖机械臂，留在原 ABB 项目里。
#
# 用法（先确保 gripper-server 已经起来）：
#   gripper-cli monitor
#   gripper-cli grip --action open
#   gripper-cli grip --action close --closed-position 5900
#   gripper-cli grip --action move --position 2300
#   gripper-cli grip --action mode --mode 5
#   gripper-cli grip --action torque-off

import argparse
import asyncio
import time
from typing import List

from .config import AppConfig
from .objects import GripperState
from .store import Store
from . import actions as gripper_actions


class ThrottledPrinter:
    """限流打印，避免订阅回调刷屏。"""

    def __init__(self, tag: str, interval_sec: float = 1.0):
        self.tag = tag
        self.interval = interval_sec
        self._last = 0.0

    def __call__(self, state):
        now = time.time()
        if now - self._last >= self.interval:
            self._last = now
            print(f"[{self.tag}] {state.brief()}")


# ================= monitor =================

async def cmd_monitor(args):
    cfg = AppConfig()
    store = Store(cfg.DB_URL)

    gripper_sess = None
    gripper_buf: List[GripperState] = []

    try:
        printer = ThrottledPrinter("GRIPPER", args.print_interval)
        gripper_sess = await gripper_actions.start_monitoring(
            cfg, on_update=lambda st: (printer(st), gripper_buf.append(st))
        )
        info = await gripper_sess.read_device_config()
        print(f"[OK] 已订阅夹爪 {cfg.GRIPPER_ENDPOINT} | 静态配置: {info}")

        print("Ctrl+C 停止并落库。")
        while True:
            await asyncio.sleep(0.5)

    except (KeyboardInterrupt, asyncio.CancelledError):
        print("\n[SYS] 收到中断，准备退出...")
    finally:
        print("[SYS] 开始优雅退出流程...")
        if gripper_sess:
            await gripper_actions.stop_monitoring(gripper_sess)

        try:
            n = store.bulk_save_gripper(gripper_buf)
            print(f"[DB] 写入完成：夹爪 {n} 行 -> {cfg.DB_URL}")
        except Exception as e:
            print(f"[ERROR] 落库失败：{e}")
        finally:
            store.close()
        print("[DONE] 已断开连接。")


# ================= grip =================

async def cmd_grip(args):
    cfg = AppConfig()
    store = Store(cfg.DB_URL)
    sess = await gripper_actions.start_monitoring(cfg, subscribe=False)
    try:
        if args.action == "open":
            ok = await gripper_actions.open_gripper(sess)
            print(f"[GRIPPER] Open -> {ok}")
        elif args.action == "close":
            ok, why = await gripper_actions.grip_and_check(sess, args.closed_position)
            print(f"[GRIPPER] Close -> {ok} | {why}")
        elif args.action == "move":
            if args.position is None:
                raise SystemExit("--action move 需要同时给 --position")
            ok = await gripper_actions.move_to(sess, args.position)
            print(f"[GRIPPER] MoveToPosition({args.position}) -> {ok}")
        elif args.action == "torque-on":
            print(f"[GRIPPER] SetTorque(True) -> {await gripper_actions.set_torque(sess, True)}")
        elif args.action == "torque-off":
            print(f"[GRIPPER] SetTorque(False) -> {await gripper_actions.set_torque(sess, False)}")
        elif args.action == "mode":
            if args.mode is None:
                raise SystemExit("--action mode 需要同时给 --mode")
            print(f"[GRIPPER] SetOperatingMode({args.mode}) -> "
                  f"{await gripper_actions.set_operating_mode(sess, args.mode)}")

        state = await sess.read_state()
        store.save_gripper_state(state)
        print(f"[STATE] {state.brief()}")
    finally:
        await gripper_actions.stop_monitoring(sess)
        store.close()


# ================= CLI =================

def build_parser():
    p = argparse.ArgumentParser("gripper-cli", description="Dynamixel 夹爪 OPC UA 客户端")
    sub = p.add_subparsers(dest="cmd", required=True)

    m = sub.add_parser("monitor", help="订阅并打印夹爪状态，退出时落库")
    m.add_argument("--print-interval", type=float, default=1.0)

    g = sub.add_parser("grip", help="夹爪动作")
    g.add_argument("--action", required=True,
                   choices=["open", "close", "move", "torque-on", "torque-off", "mode"])
    g.add_argument("--position", type=int, default=None, help="MoveToPosition 的脉冲值")
    g.add_argument("--mode", type=int, default=None, help="Operating Mode，夹持推荐 5")
    g.add_argument("--closed-position", type=int, default=None,
                   dest="closed_position", help="POS_CLOSE 标定值，用于区分夹空")

    return p


def main():
    args = build_parser().parse_args()
    handlers = {
        "monitor": cmd_monitor,
        "grip": cmd_grip,
    }
    try:
        asyncio.run(handlers[args.cmd](args))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
