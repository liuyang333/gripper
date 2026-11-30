# 设备会话管理 —— Dynamixel 夹爪
# gripper_control/client/session.py
# 取自 Data_Function/ABB/Client/Method/Gripper/session.py，只改了导入。

import asyncio
import time
from typing import Callable, Dict, List, Optional

from asyncua import ua

from . import config as Config
from .config import AppConfig
from .connect import OPCUAConnector
from .objects import GripperState, gripper_state_from_values


class _DataChangeHandler:
    def __init__(self, session: "GripperSession"):
        self.session = session

    def datachange_notification(self, node, val, data):
        key = self.session.node_key_map.get(node.nodeid.to_string())
        if key is None:
            return
        self.session.latest_values[key] = val
        self.session._touch()


class GripperSession:
    """
    Gripper_1 对象的会话。
    变量在 RealTimeState / DeviceConfig 下，动作是挂在 Controls 下的 OPC UA Method。
    """

    def __init__(self, connector: OPCUAConnector, cfg: Optional[AppConfig] = None,
                 on_update: Optional[Callable[[GripperState], None]] = None):
        self.connector = connector
        self.cfg = cfg or AppConfig()
        self.on_update = on_update

        self.specs: Dict[str, str] = self.cfg.GRIPPER_NODE_SPECS
        self.method_parent: str = self.cfg.GRIPPER_METHOD_PARENT
        self.latest_values: Dict[str, object] = {}
        self.node_key_map: Dict[str, str] = {}
        self.sub = None
        self.handles: List = []
        self._last_state: Optional[GripperState] = None

    # ----- 订阅 -----
    async def start_subscriptions(self):
        keys = Config.GRIPPER_SUBSCRIBE_KEYS
        specs = [self.specs[k] for k in keys]

        for k in keys:
            node = await self.connector.node(self.specs[k])
            self.node_key_map[node.nodeid.to_string()] = k

        handler = _DataChangeHandler(self)
        self.sub, self.handles = await self.connector.subscribe(
            specs, handler, self.cfg.PUBLISH_INTERVAL_MS
        )

    async def stop_subscriptions(self):
        if self.sub is not None:
            try:
                await self.sub.delete()
            except Exception:
                pass
        self.sub = None
        self.handles = []

    def _touch(self):
        state = gripper_state_from_values(self.latest_values)
        state.timestamp = time.time()
        self._last_state = state
        if self.on_update:
            try:
                self.on_update(state)
            except Exception as e:
                print(f"[WARN] on_update 回调异常：{e}")

    # ----- 读取 -----
    def last_state(self) -> Optional[GripperState]:
        return self._last_state

    async def read_state(self) -> GripperState:
        keys = Config.GRIPPER_SUBSCRIBE_KEYS
        values = await self.connector.read_many({k: self.specs[k] for k in keys})
        self.latest_values.update(values)
        state = gripper_state_from_values(self.latest_values)
        self._last_state = state
        return state

    async def read_device_config(self) -> Dict[str, object]:
        """启动时读一次静态配置：型号、ID、电流限制、速度限制。"""
        keys = ["MODEL_NUMBER", "DEVICE_ID", "CURRENT_LIMIT", "VELOCITY_LIMIT"]
        return await self.connector.read_many({k: self.specs[k] for k in keys})

    # ----- 方法调用（参数类型必须和服务端 Argument 定义一致）-----
    async def m_open(self) -> bool:
        return bool(await self.connector.call_method(self.method_parent, "Open"))

    async def m_close(self) -> bool:
        return bool(await self.connector.call_method(self.method_parent, "Close"))

    async def m_move_to_position(self, target_position: int, wait_to_reach: bool = True) -> bool:
        return bool(await self.connector.call_method(
            self.method_parent, "MoveToPosition",
            ua.Variant(int(target_position), ua.VariantType.Int32),
            ua.Variant(bool(wait_to_reach), ua.VariantType.Boolean),
        ))

    async def m_set_torque(self, enable: bool) -> bool:
        return bool(await self.connector.call_method(
            self.method_parent, "SetTorque",
            ua.Variant(bool(enable), ua.VariantType.Boolean),
        ))

    async def m_set_operating_mode(self, mode: int) -> bool:
        # Byte 参数：修改 EEPROM 区前服务端驱动需要先 Torque Off，见 docs/DRIVER_NOTES.md 地址 64
        return bool(await self.connector.call_method(
            self.method_parent, "SetOperatingMode",
            ua.Variant(int(mode), ua.VariantType.Byte),
        ))

    async def m_set_drive_mode(self, mode: int) -> bool:
        return bool(await self.connector.call_method(
            self.method_parent, "SetDriveMode",
            ua.Variant(int(mode), ua.VariantType.Byte),
        ))

    # ----- 等待 -----
    async def wait_settled(self, poll: Optional[float] = None, timeout: Optional[float] = None,
                           velocity_epsilon: int = 3) -> bool:
        """等待夹爪停下来（PresentVelocity 接近 0），再去判断夹持结果。"""
        poll = self.cfg.FLAG_POLL_INTERVAL if poll is None else poll
        timeout = self.cfg.DEFAULT_TIMEOUT if timeout is None else timeout
        deadline = asyncio.get_event_loop().time() + timeout
        while True:
            state = await self.read_state()
            if abs(state.velocity) <= velocity_epsilon:
                return True
            if asyncio.get_event_loop().time() >= deadline:
                return False
            await asyncio.sleep(poll)
