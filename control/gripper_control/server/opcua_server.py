"""
OPC UA Server for Dynamixel Gripper.
gripper_control/server/opcua_server.py

取自 Data_Function/ABB/Server/Gripper/gripper_opcua_server.py，节点树和方法签名未改。
standalone 版只改了导入方式（包内导入）和入口函数 run()。

节点树（client/config.GRIPPER_NODE_SPECS 依赖这个结构，改名要两边一起改）：
  Objects
    └─ Gripper_1
         ├─ DeviceConfig   : ModelNumber / DeviceID / CurrentLimit / VelocityLimit
         ├─ RealTimeState  : PresentPosition / PresentVelocity / PresentForce /
         │                   PresentVoltage / PresentTemperature / TorqueEnabled /
         │                   OperatingMode / IsGripping / HardwareError
         └─ Controls       : Open() / Close() / MoveToPosition(Int32, Bool) /
                             SetTorque(Bool) / SetOperatingMode(Byte) / SetDriveMode(Byte)
"""

import asyncio
import logging
import sys
from datetime import timedelta
from pathlib import Path

from asyncua import Server, ua
from asyncua.common.methods import uamethod

# standalone: 用包内导入代替原来的 sys.path / importlib 按路径加载
from .config import GRIPPER_SERVER
from .driver import GripperController  # 硬件驱动

# 生产环境只输出 ERROR，避免底层通信细节刷屏
logging.basicConfig(level=logging.ERROR)
logger = logging.getLogger("OpcUaServer")

# 全局硬件实例
gripper_hardware: GripperController


# ================= 1. 用户验证 =================
async def user_manager(session, username, password):
    users = GRIPPER_SERVER["USERS"]
    if username in users and users[username] == password:
        logger.info(f"用户 {username} 验证通过")
        return True
    logger.warning(f"用户 {username} 验证失败")
    return False


# ================= 2. OPC UA Methods 回调 =================
# 硬件调用一律丢到后台线程，串口阻塞不会拖死 OPC UA 事件循环。

@uamethod
async def func_open_gripper(parent: ua.NodeId) -> bool:
    return await asyncio.to_thread(gripper_hardware.open_gripper)


@uamethod
async def func_close_gripper(parent: ua.NodeId) -> bool:
    threshold = GRIPPER_SERVER["GRIP_FORCE_THRESHOLD"]

    def _close():
        return gripper_hardware.close_gripper(force_threshold=threshold)

    return await asyncio.to_thread(_close)


@uamethod
async def func_move_to_position(parent: ua.NodeId, target_pos: int, wait_to_reach: bool) -> bool:
    return await asyncio.to_thread(
        gripper_hardware.move_to_position,
        target_position=target_pos,
        wait_to_reach=wait_to_reach,
    )


@uamethod
async def func_set_torque(parent: ua.NodeId, enable: bool) -> bool:
    return await asyncio.to_thread(gripper_hardware.set_torque_enable, enable)


@uamethod
async def func_set_operating_mode(parent: ua.NodeId, mode: int) -> bool:
    return await asyncio.to_thread(gripper_hardware.set_operating_mode, mode)


@uamethod
async def func_set_drive_mode(parent: ua.NodeId, mode: int) -> bool:
    return await asyncio.to_thread(gripper_hardware.set_drive_mode, mode)


# ================= 3. 辅助 =================
def create_arg(name, datatype, desc):
    arg = ua.Argument()
    arg.Name = name
    arg.DataType = ua.NodeId(datatype)
    arg.ValueRank = -1
    arg.ArrayDimensions = []
    arg.Description = ua.LocalizedText(desc)
    return arg


async def setup_security(server: Server):
    cert_path = Path(GRIPPER_SERVER["CERT_PATH"])
    key_path = Path(GRIPPER_SERVER["KEY_PATH"])

    policies = []
    if GRIPPER_SERVER.get("ALLOW_NO_SECURITY", True):
        policies.append(ua.SecurityPolicyType.NoSecurity)

    if cert_path.exists() and key_path.exists():
        await server.load_certificate(str(cert_path))
        await server.load_private_key(str(key_path))
        policies += [
            ua.SecurityPolicyType.Basic256Sha256_SignAndEncrypt,
            ua.SecurityPolicyType.Basic256Sha256_Sign,
        ]
    else:
        logger.error("未找到证书文件，加密端点不可用。先运行同目录的 gen_cert.py 生成。")
        print(f"⚠️ 缺少 {cert_path.name} / {key_path.name}，本次只开放明文端点。")

    server.set_security_policy(policies)
    server.user_manager = user_manager


# ================= 4. 主协程 =================
async def main() -> None:
    global gripper_hardware

    # --- 硬件 ---
    logger.info("正在初始化底层硬件驱动...")
    try:
        gripper_hardware = GripperController()
        initial_status = gripper_hardware.get_all_status()
    except Exception as e:
        logger.error(f"硬件初始化失败: {e}")
        print(f"❌ 硬件初始化失败: {e}")
        print("   检查串口号（gripper-ports 可以列出）、波特率与舵机 ID，见 docs/DRIVER_NOTES.md。")
        return

    # --- 服务器 ---
    server = Server()
    await server.init()
    await setup_security(server)

    endpoint_url = f"opc.tcp://{GRIPPER_SERVER['HOST']}:{GRIPPER_SERVER['PORT']}/freeopcua/server/"
    server.set_endpoint(endpoint_url)
    server.set_server_name(GRIPPER_SERVER["SERVER_NAME"])

    idx = await server.register_namespace(GRIPPER_SERVER["NAMESPACE_URI"])
    device_obj = await server.nodes.objects.add_object(idx, GRIPPER_SERVER["OBJECT_NAME"])

    # --- A. 静态配置（启动时写一次）---
    config_folder = await device_obj.add_object(idx, "DeviceConfig")
    await config_folder.add_variable(idx, "ModelNumber",
                                     initial_status.get("Model Number", 0),
                                     varianttype=ua.VariantType.UInt16)
    await config_folder.add_variable(idx, "DeviceID",
                                     initial_status.get("舵机 ID", 0),
                                     varianttype=ua.VariantType.Byte)
    await config_folder.add_variable(idx, "CurrentLimit",
                                     initial_status.get("电流限制", 0),
                                     varianttype=ua.VariantType.UInt16)
    await config_folder.add_variable(idx, "VelocityLimit",
                                     initial_status.get("速度限制", 0),
                                     varianttype=ua.VariantType.UInt32)

    # --- B. 实时状态（循环更新）---
    state_folder = await device_obj.add_object(idx, "RealTimeState")
    pos_node = await state_folder.add_variable(idx, "PresentPosition", 0, varianttype=ua.VariantType.Int32)
    vel_node = await state_folder.add_variable(idx, "PresentVelocity", 0, varianttype=ua.VariantType.Int32)
    force_node = await state_folder.add_variable(idx, "PresentForce", 0, varianttype=ua.VariantType.Int32)
    vol_node = await state_folder.add_variable(idx, "PresentVoltage", 0.0, varianttype=ua.VariantType.Double)
    temp_node = await state_folder.add_variable(idx, "PresentTemperature", 0, varianttype=ua.VariantType.Byte)
    torque_node = await state_folder.add_variable(idx, "TorqueEnabled", True, varianttype=ua.VariantType.Boolean)
    op_mode_node = await state_folder.add_variable(idx, "OperatingMode", 3, varianttype=ua.VariantType.Byte)
    is_gripping_node = await state_folder.add_variable(idx, "IsGripping", False, varianttype=ua.VariantType.Boolean)
    error_node = await state_folder.add_variable(idx, "HardwareError", 0, varianttype=ua.VariantType.Byte)

    # --- 历史记录 ---
    period = timedelta(days=GRIPPER_SERVER["HISTORY_DAYS"])
    count = GRIPPER_SERVER["HISTORY_COUNT"]
    await server.historize_node_data_change(pos_node, period=period, count=count)
    await server.historize_node_data_change(error_node, period=period, count=count)
    await server.historize_node_data_change(force_node, period=period, count=count)

    # --- C. 方法 ---
    control_folder = await device_obj.add_object(idx, "Controls")
    arg_pos = create_arg("TargetPosition", ua.ObjectIds.Int32, "目标位置")
    arg_wait = create_arg("WaitToReach", ua.ObjectIds.Boolean, "是否阻塞等待到达")
    arg_bool = create_arg("Enable", ua.ObjectIds.Boolean, "True 开启, False 关闭")
    arg_mode = create_arg("Mode", ua.ObjectIds.Byte, "模式代码")
    arg_res = create_arg("Result", ua.ObjectIds.Boolean, "动作执行结果")

    await control_folder.add_method(idx, "Open", func_open_gripper, [], [arg_res])
    await control_folder.add_method(idx, "Close", func_close_gripper, [], [arg_res])
    await control_folder.add_method(idx, "MoveToPosition", func_move_to_position,
                                    [arg_pos, arg_wait], [arg_res])
    await control_folder.add_method(idx, "SetTorque", func_set_torque, [arg_bool], [arg_res])
    await control_folder.add_method(idx, "SetOperatingMode", func_set_operating_mode,
                                    [arg_mode], [arg_res])
    await control_folder.add_method(idx, "SetDriveMode", func_set_drive_mode, [arg_mode], [arg_res])

    # --- D. 主循环 ---
    print("=========================================")
    print(f"✅ 夹爪 OPC UA 服务已启动: {endpoint_url}")
    print(f"✅ 命名空间索引: {idx}  ({GRIPPER_SERVER['NAMESPACE_URI']})")
    print("=========================================")
    logger.info(f"OPC UA 服务器启动成功，监听地址: {endpoint_url}")

    threshold = GRIPPER_SERVER["GRIP_FORCE_THRESHOLD"]
    interval = GRIPPER_SERVER["POLL_INTERVAL"]

    async with server:
        try:
            while True:
                status = gripper_hardware.get_all_status()
                if status:
                    current_force = abs(status["当前压力(电流)"])
                    await pos_node.write_value(status["当前位置"], varianttype=ua.VariantType.Int32)
                    await vel_node.write_value(status["当前速度"], varianttype=ua.VariantType.Int32)
                    await force_node.write_value(current_force, varianttype=ua.VariantType.Int32)
                    await vol_node.write_value(status["当前电压"], varianttype=ua.VariantType.Double)
                    await temp_node.write_value(status["当前温度"], varianttype=ua.VariantType.Byte)
                    await torque_node.write_value(bool(status["扭矩状态"]), varianttype=ua.VariantType.Boolean)
                    await op_mode_node.write_value(status["Operating Mode"], varianttype=ua.VariantType.Byte)
                    await is_gripping_node.write_value(current_force > threshold,
                                                       varianttype=ua.VariantType.Boolean)
                    await error_node.write_value(status["硬件错误"], varianttype=ua.VariantType.Byte)

                # 让出事件循环，方法调用才有机会插进来
                await asyncio.sleep(interval)

        except asyncio.CancelledError:
            pass
        finally:
            logger.info("正在关闭系统...")
            gripper_hardware.close_connection()


def run() -> None:
    """命令行入口：gripper-server"""
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("用户主动中断 (Ctrl+C)。")
        print("\n🛑 服务器手动停止。")


if __name__ == "__main__":
    run()
