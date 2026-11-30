# 服务端配置（夹爪）
# gripper_control/server/config.py
#
# 取自 Data_Function/ABB/Server/Config.py 的 GRIPPER_SERVER 一节，数值未改。
# 唯一的改动：证书路径不再放在源码目录里，改为 GRIPPER_CERT_DIR（默认当前目录下的 certs/）。
#
# 这里的 HOST/PORT 是【本程序自己对外开放的地址】，与 client/config.py 的 ENDPOINT 含义相反。
# 两边的 NAMESPACE_URI 和节点名必须一致，否则客户端解析不到节点。

import os

CERT_DIR = os.getenv("GRIPPER_CERT_DIR", os.path.join(os.getcwd(), "certs"))

# 原 gripper_opcua_server.py 监听 4840，与机器人网关冲突；同机部署时用 4841。
GRIPPER_SERVER = {
    "HOST": os.getenv("ABB_GRIPPER_BIND_HOST", "0.0.0.0"),
    "PORT": int(os.getenv("ABB_GRIPPER_BIND_PORT", "4841")),
    "SERVER_NAME": "Dynamixel Gripper IIoT Node",
    "NAMESPACE_URI": "http://mygripper.robotics.local",
    "OBJECT_NAME": "Gripper_1",
    "CERT_PATH": os.path.join(CERT_DIR, "server_cert.der"),
    "KEY_PATH": os.path.join(CERT_DIR, "server_key.pem"),
    "ALLOW_NO_SECURITY": True,      # 调试期保留明文端点；生产建议置 False
    "USERS": {"admin": "password123"},
    "POLL_INTERVAL": 0.1,           # 串口采样周期（秒）
    "GRIP_FORCE_THRESHOLD": 200,    # IsGripping 判据，也是 Close 的防卡死阈值
    "HISTORY_DAYS": 1,
    "HISTORY_COUNT": 10000,
}
