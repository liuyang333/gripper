# 客户端配置（夹爪）
# gripper_control/client/config.py
#
# 取自 Data_Function/ABB/Client/Config.py 中与夹爪有关的部分，数值未改；机器人部分已去掉。
# 改动：客户端证书目录改为 GRIPPER_CLIENT_CERT_DIR（默认 ./certs/client/）。
#
# 本文件里的 ENDPOINT 是【客户端要连过去的地址】，服务端由 gripper_control.server 提供
# （ns uri: http://mygripper.robotics.local）。
#
# 节点规格（NodeSpec）里的 {ns} 会在运行时被替换成真实的命名空间索引：
#   浏览路径： "path:Objects/{ns}:Gripper_1/{ns}:RealTimeState/{ns}:PresentPosition"
# 用 {ns} 占位而不是写死 ns=2，是因为命名空间索引取决于服务端注册顺序，写死会在换机器后失效。

import os
from dataclasses import dataclass, field
from typing import Dict

_SEC = os.getenv("GRIPPER_CLIENT_CERT_DIR", os.path.join(os.getcwd(), "certs", "client"))

# ===== 夹爪（gripper_control/server/opcua_server.py）=====
GRIPPER_OPCUA = {
    "ENDPOINT": os.getenv("ABB_GRIPPER_ENDPOINT", "opc.tcp://127.0.0.1:4841/freeopcua/server/"),
    "NAMESPACE_URI": "http://mygripper.robotics.local",
    "TIMEOUT": 15.0,
    # 服务端 USERS = {"admin": "password123"}
    "USERNAME": os.getenv("ABB_GRIPPER_USER", "admin"),
    "PASSWORD": os.getenv("ABB_GRIPPER_PWD", "password123"),
    # SECURITY=False 走服务端保留的 NoSecurity 端点（调试用）
    # SECURITY=True  走 Basic256Sha256_SignAndEncrypt，需要下面三个证书文件
    "SECURITY": False,
    "CLIENT_CERT": os.path.join(_SEC, "gripper_client_cert.der"),
    "CLIENT_KEY": os.path.join(_SEC, "gripper_client_key.pem"),
    "SERVER_CERT": os.path.join(_SEC, "gripper_server_cert.der"),
}

# ====== 夹爪节点规格 ======
# 夹爪服务端用的是 add_variable(idx, "名字", ...)，NodeId 是自动分配的数字，
# 所以这里只能走浏览路径。
GRIPPER_NODE_SPECS: Dict[str, str] = {
    # ---- 静态配置（DeviceConfig）----
    "MODEL_NUMBER": "path:Objects/{ns}:Gripper_1/{ns}:DeviceConfig/{ns}:ModelNumber",
    "DEVICE_ID": "path:Objects/{ns}:Gripper_1/{ns}:DeviceConfig/{ns}:DeviceID",
    "CURRENT_LIMIT": "path:Objects/{ns}:Gripper_1/{ns}:DeviceConfig/{ns}:CurrentLimit",
    "VELOCITY_LIMIT": "path:Objects/{ns}:Gripper_1/{ns}:DeviceConfig/{ns}:VelocityLimit",

    # ---- 实时状态（RealTimeState）----
    "POSITION": "path:Objects/{ns}:Gripper_1/{ns}:RealTimeState/{ns}:PresentPosition",
    "VELOCITY": "path:Objects/{ns}:Gripper_1/{ns}:RealTimeState/{ns}:PresentVelocity",
    "FORCE": "path:Objects/{ns}:Gripper_1/{ns}:RealTimeState/{ns}:PresentForce",
    "VOLTAGE": "path:Objects/{ns}:Gripper_1/{ns}:RealTimeState/{ns}:PresentVoltage",
    "TEMPERATURE": "path:Objects/{ns}:Gripper_1/{ns}:RealTimeState/{ns}:PresentTemperature",
    "TORQUE_ENABLED": "path:Objects/{ns}:Gripper_1/{ns}:RealTimeState/{ns}:TorqueEnabled",
    "OPERATING_MODE": "path:Objects/{ns}:Gripper_1/{ns}:RealTimeState/{ns}:OperatingMode",
    "IS_GRIPPING": "path:Objects/{ns}:Gripper_1/{ns}:RealTimeState/{ns}:IsGripping",
    "HARDWARE_ERROR": "path:Objects/{ns}:Gripper_1/{ns}:RealTimeState/{ns}:HardwareError",
}

# 方法挂在 Controls 对象下，调用时需要 (父节点, 方法名)
GRIPPER_METHOD_PARENT = "path:Objects/{ns}:Gripper_1/{ns}:Controls"
GRIPPER_METHODS = (
    "Open",                # () -> Boolean
    "Close",               # () -> Boolean
    "MoveToPosition",      # (Int32 TargetPosition, Boolean WaitToReach) -> Boolean
    "SetTorque",           # (Boolean Enable) -> Boolean
    "SetOperatingMode",    # (Byte Mode) -> Boolean
    "SetDriveMode",        # (Byte Mode) -> Boolean
)

GRIPPER_SUBSCRIBE_KEYS = [
    "POSITION", "VELOCITY", "FORCE", "VOLTAGE", "TEMPERATURE",
    "TORQUE_ENABLED", "OPERATING_MODE", "IS_GRIPPING", "HARDWARE_ERROR",
]

# ===== 运行期参数 =====
RUNTIME_CONFIG = {
    "PUBLISH_INTERVAL_MS": 200,     # 订阅发布周期
    "FLAG_POLL_INTERVAL": 0.1,      # 轮询间隔（秒）
    "DEFAULT_TIMEOUT": 20.0,        # 等待动作完成的超时（秒）
    # 夹爪电流（力）判定阈值，与服务端 GRIP_FORCE_THRESHOLD 的 200 保持一致
    "GRIP_FORCE_THRESHOLD": 200,
    # storage: "memory" | "sqlite:///path.db" | "mysql"
    "DB_URL": os.getenv("GRIPPER_DB_URL", "sqlite:///gripper_store.db"),
}


@dataclass
class AppConfig:
    GRIPPER_ENDPOINT: str = GRIPPER_OPCUA["ENDPOINT"]
    GRIPPER_NS_URI: str = GRIPPER_OPCUA["NAMESPACE_URI"]
    GRIPPER_TIMEOUT: float = GRIPPER_OPCUA["TIMEOUT"]
    GRIPPER_SECURITY: dict = field(default_factory=lambda: dict(GRIPPER_OPCUA))

    GRIPPER_NODE_SPECS: Dict[str, str] = field(default_factory=lambda: dict(GRIPPER_NODE_SPECS))
    GRIPPER_METHOD_PARENT: str = GRIPPER_METHOD_PARENT

    PUBLISH_INTERVAL_MS: int = RUNTIME_CONFIG["PUBLISH_INTERVAL_MS"]
    FLAG_POLL_INTERVAL: float = RUNTIME_CONFIG["FLAG_POLL_INTERVAL"]
    DEFAULT_TIMEOUT: float = RUNTIME_CONFIG["DEFAULT_TIMEOUT"]
    GRIP_FORCE_THRESHOLD: int = RUNTIME_CONFIG["GRIP_FORCE_THRESHOLD"]
    DB_URL: str = RUNTIME_CONFIG["DB_URL"]
