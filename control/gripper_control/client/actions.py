# 设备可以采取的动作 —— Dynamixel 夹爪
# gripper_control/client/actions.py
# 取自 Data_Function/ABB/Client/Method/Gripper/actions.py，只改了导入和注释里的路径。

from typing import Callable, Optional, Tuple

from .config import AppConfig
from .connect import OPCUAConnector
from .objects import GripperState, OperatingMode
from .session import GripperSession


async def start_monitoring(cfg: Optional[AppConfig] = None,
                           on_update: Optional[Callable[[GripperState], None]] = None,
                           subscribe: bool = True) -> GripperSession:
    """连接夹爪服务端。安全策略与账号由 Config.GRIPPER_OPCUA 决定。"""
    cfg = cfg or AppConfig()
    sec = cfg.GRIPPER_SECURITY
    conn = OPCUAConnector(
        cfg.GRIPPER_ENDPOINT,
        cfg.GRIPPER_NS_URI,
        cfg.GRIPPER_TIMEOUT,
        username=sec.get("USERNAME"),
        password=sec.get("PASSWORD"),
        security=bool(sec.get("SECURITY")),
        client_cert=sec.get("CLIENT_CERT"),
        client_key=sec.get("CLIENT_KEY"),
        server_cert=sec.get("SERVER_CERT"),
    )
    await conn.connect()
    sess = GripperSession(conn, cfg, on_update=on_update)
    if subscribe:
        await sess.start_subscriptions()
    return sess


async def stop_monitoring(sess: GripperSession):
    await sess.stop_subscriptions()
    await sess.connector.disconnect()


async def open_gripper(sess: GripperSession, wait: bool = True,
                       timeout: Optional[float] = None) -> bool:
    """张开。服务端的 Open 是无参方法，内部走 POS_OPEN。"""
    ok = await sess.m_open()
    if ok and wait:
        await sess.wait_settled(timeout=timeout)
    return ok


async def close_gripper(sess: GripperSession, wait: bool = True,
                        timeout: Optional[float] = None) -> bool:
    """
    闭合。服务端的 Close 用 server/config.py 的 GRIP_FORCE_THRESHOLD（默认 200）做防卡死，
    要改力度得改服务端配置后重启服务。
    """
    ok = await sess.m_close()
    if ok and wait:
        await sess.wait_settled(timeout=timeout)
    return ok


async def move_to(sess: GripperSession, position: int, wait_to_reach: bool = True) -> bool:
    """移动到指定脉冲位置。POS_OPEN / POS_CLOSE 的标定值见 docs/DRIVER_NOTES.md。"""
    return await sess.m_move_to_position(position, wait_to_reach)


async def set_torque(sess: GripperSession, enable: bool) -> bool:
    """True 上电锁死，False 断电放松（手动标定位置时用）。"""
    return await sess.m_set_torque(enable)


async def set_operating_mode(sess: GripperSession, mode: int = OperatingMode.CURRENT_BASED_POSITION) -> bool:
    """
    切换运行模式。夹持硬物推荐模式 5（基于电流的位置控制），
    模式 3 会为了到位而拉满扭矩，容易过载或掰坏夹爪。
    """
    return await sess.m_set_operating_mode(int(mode))


async def set_drive_mode(sess: GripperSession, mode: int) -> bool:
    return await sess.m_set_drive_mode(int(mode))


async def grip_and_check(sess: GripperSession, closed_position: Optional[int] = None,
                         timeout: Optional[float] = None) -> Tuple[bool, str]:
    """
    闭合 + 判断是否真的夹到了东西。
    返回 (是否夹持成功, 说明)。closed_position 给了才能区分“夹空”和“夹住”。
    """
    from .logic import grip_missed, grip_succeeded, gripper_healthy

    await close_gripper(sess, wait=True, timeout=timeout)
    state = await sess.read_state()

    healthy, why = gripper_healthy(state)
    if not healthy:
        return False, why

    threshold = sess.cfg.GRIP_FORCE_THRESHOLD
    if grip_succeeded(state, threshold):
        return True, f"夹持成功，当前受力(电流) {state.force} >= {threshold}"

    if closed_position is not None and grip_missed(state, threshold, closed_position):
        return False, f"夹空：已闭合到 {state.position} 但受力仅 {state.force}"

    return False, f"未达到夹持阈值：受力 {state.force} < {threshold}，位置 {state.position}"


async def release(sess: GripperSession, timeout: Optional[float] = None) -> bool:
    """放料：张开并等待停稳。"""
    return await open_gripper(sess, wait=True, timeout=timeout)
