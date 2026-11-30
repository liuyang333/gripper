# 定义数据类型（夹爪）
# gripper_control/client/objects.py
#
# 取自 Data_Function/ABB/Client/Data/objects.py 中与夹爪有关的部分，未改动；机器人部分已去掉。

import time
from dataclasses import dataclass, field, asdict
from enum import IntEnum
from typing import Any, Dict


class OperatingMode(IntEnum):
    """Dynamixel Operating Mode（见 docs/DRIVER_NOTES.md 第 7 节）。"""
    VELOCITY = 1
    POSITION = 3
    EXTENDED_POSITION = 4
    CURRENT_BASED_POSITION = 5
    CURRENT = 16


@dataclass
class GripperState:
    """gripper_control/server/opcua_server.py 上 Gripper_1 对象的一次快照。"""
    timestamp: float = field(default_factory=time.time)

    position: int = 0             # PresentPosition，脉冲值
    velocity: int = 0             # PresentVelocity
    force: int = 0                # PresentForce，实为电流绝对值
    voltage: float = 0.0          # PresentVoltage
    temperature: int = 0          # PresentTemperature，摄氏度
    torque_enabled: bool = False  # TorqueEnabled
    operating_mode: int = OperatingMode.POSITION
    is_gripping: bool = False     # 服务端按 force > 200 判定
    hardware_error: int = 0       # 0 为正常

    def as_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def brief(self) -> str:
        return (f"pos={self.position} vel={self.velocity} force={self.force} "
                f"temp={self.temperature}C torque={'ON' if self.torque_enabled else 'OFF'} "
                f"gripping={self.is_gripping} err={self.hardware_error}")


# ---------- 由 OPC UA 读数装配成数据类 ----------

def gripper_state_from_values(values: Dict[str, Any]) -> GripperState:
    """values 的 key 是 config.GRIPPER_NODE_SPECS 的 key。"""
    return GripperState(
        position=int(values.get("POSITION") or 0),
        velocity=int(values.get("VELOCITY") or 0),
        force=int(values.get("FORCE") or 0),
        voltage=float(values.get("VOLTAGE") or 0.0),
        temperature=int(values.get("TEMPERATURE") or 0),
        torque_enabled=bool(values.get("TORQUE_ENABLED")),
        operating_mode=int(values.get("OPERATING_MODE") or 3),
        is_gripping=bool(values.get("IS_GRIPPING")),
        hardware_error=int(values.get("HARDWARE_ERROR") or 0),
    )
