# 数据处理逻辑 —— 与设备无关的判断，不碰 OPC UA
# gripper_control/client/logic.py
#
# 取自 Data_Function/ABB/Client/Data/logic.py 的「夹爪」一节，未改动；机器人部分已去掉。

from typing import Tuple

from .objects import GripperState


def grip_succeeded(state: GripperState, force_threshold: int) -> bool:
    """
    判断“夹住了东西”而不是“空夹到底”。
    依据 DRIVER_NOTES.md：模式 5 下电流即夹持力，力超过阈值说明受到了阻力。
    """
    if state.hardware_error != 0:
        return False
    return abs(state.force) >= force_threshold


def grip_missed(state: GripperState, force_threshold: int, closed_position: int,
                position_tolerance: int = 60) -> bool:
    """
    判断“夹空了”：已经闭合到底（位置接近 POS_CLOSE）但几乎没有受力。
    closed_position 需按现场标定，见 DRIVER_NOTES.md 里记录的 POS_CLOSE。
    """
    at_closed = abs(state.position - closed_position) <= position_tolerance
    return at_closed and abs(state.force) < force_threshold


def gripper_healthy(state: GripperState, temp_limit: int = 70) -> Tuple[bool, str]:
    """返回 (是否健康, 原因)。"""
    if state.hardware_error != 0:
        return False, f"舵机硬件错误码 {state.hardware_error}（过载/过热/过压，见 DRIVER_NOTES 地址 70）"
    if state.temperature >= temp_limit:
        return False, f"舵机温度 {state.temperature}C 超过 {temp_limit}C"
    if not state.torque_enabled:
        return False, "扭矩未使能，舵机处于放松状态"
    return True, "ok"
