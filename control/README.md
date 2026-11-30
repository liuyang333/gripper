# gripper-control

Dynamixel 夹爪的 OPC UA 服务端与客户端，从 `KUKA_CELL_STRUCTURE/Data_Function/ABB/` 中单独抽出，
去掉了 ABB 机械臂部分，可以独立安装、运行和测试。

> ⚠️ 这套代码驱动的是 **Dynamixel XM430**（SO-100 夹爪，Protocol 2.0，Dynamixel SDK），
> **不是** SM40BL 齿轮齿条夹爪用的 Feetech SM40BL 舵机。两者的通信协议和控制表都不同，
> 要控制 SM40BL 需要另写一个 `server/driver.py`（接口保持一致即可，服务端和客户端不用改）。

## 链路

```
gripper-cli / 你的程序 (gripper_control.client)
   │  OPC UA client   opc.tcp://<host>:4841   ns: http://mygripper.robotics.local
   ▼
gripper-server (gripper_control.server.opcua_server)
   │  串口 (CP210x / FTDI, 1 Mbps)
   ▼
Dynamixel XM430 夹爪
```

## 目录

```
gripper-control/
├─ pyproject.toml / requirements.txt
├─ gripper_control/
│  ├─ server/                  # 跑在接夹爪的那台机器上
│  │  ├─ config.py             # 绑定地址、账号、安全策略、采样周期、夹持力阈值
│  │  ├─ driver.py             # 硬件驱动 GripperController（Dynamixel SDK）
│  │  ├─ opcua_server.py       # 节点树 + 方法 + 采样循环
│  │  ├─ gen_cert.py           # 生成服务端证书
│  │  └─ port.py               # 列出串口
│  └─ client/
│     ├─ config.py             # endpoint、节点规格、运行期参数
│     ├─ connect.py            # OPCUAConnector：连接、读写、订阅、方法调用
│     ├─ objects.py            # GripperState / OperatingMode
│     ├─ logic.py              # 夹持成功 / 夹空 / 健康判断（不碰 OPC UA）
│     ├─ session.py            # GripperSession：订阅与方法封装
│     ├─ actions.py            # 对外动作：open / close / grip_and_check / move_to ...
│     ├─ store.py              # memory / sqlite / mysql
│     └─ cli.py                # gripper-cli monitor | grip
├─ docs/DRIVER_NOTES.md        # 驱动安装、POS_OPEN/POS_CLOSE 标定、控制表说明
└─ tests/                      # 用软件假夹爪跑真实 OPC UA 服务端 + 客户端
```

## 安装

```bash
conda create -n gripper python=3.12 && conda activate gripper
pip install -e ".[server]"        # 接夹爪的机器
pip install -e .                  # 只跑客户端的机器
pip install -e ".[dev]"           # 跑测试
```

## 运行

```bash
# 接夹爪的机器
gripper-ports                     # 找串口
set GRIPPER_PORT=COM7             # Linux/macOS 用 export
set GRIPPER_ID=1                  # 上机前确认，见下方「已知问题」
gripper-gen-cert                  # 生成 ./certs/server_cert.der 与 server_key.pem，只需一次
gripper-server

# 客户端（可以是另一台机器）
set ABB_GRIPPER_ENDPOINT=opc.tcp://<host>:4841/freeopcua/server/
gripper-cli monitor
gripper-cli grip --action open
gripper-cli grip --action close --closed-position 5900
gripper-cli grip --action move --position 2300
gripper-cli grip --action mode --mode 5        # 电流位置控制，夹硬物推荐
gripper-cli grip --action torque-off           # 放松，方便手动标定 POS_OPEN / POS_CLOSE
```

在代码里调用：

```python
import asyncio
from gripper_control.client import actions

async def main():
    g = await actions.start_monitoring()
    try:
        await actions.open_gripper(g)
        ok, why = await actions.grip_and_check(g, closed_position=5900)
        print(ok, why)
    finally:
        await actions.stop_monitoring(g)

asyncio.run(main())
```

## 配置（环境变量）

| 变量 | 默认 | 作用 |
|---|---|---|
| `GRIPPER_PORT` | Windows `COM7` / Linux `/dev/ttyUSB0` / macOS `/dev/tty.usbmodem1234561` | 串口 |
| `GRIPPER_BAUDRATE` | `1000000` | 波特率 |
| `GRIPPER_ID` | `1` | 舵机 ID |
| `ABB_GRIPPER_BIND_HOST` / `ABB_GRIPPER_BIND_PORT` | `0.0.0.0` / `4841` | 服务端监听 |
| `GRIPPER_CERT_DIR` | `./certs` | 服务端证书目录 |
| `ABB_GRIPPER_ENDPOINT` | `opc.tcp://127.0.0.1:4841/freeopcua/server/` | 客户端连接地址 |
| `ABB_GRIPPER_USER` / `ABB_GRIPPER_PWD` | `admin` / `password123` | 客户端账号 |
| `GRIPPER_CLIENT_CERT_DIR` | `./certs/client` | 客户端证书目录（SECURITY=True 时用） |
| `GRIPPER_DB_URL` | `sqlite:///gripper_store.db` | `memory` / `sqlite:///x.db` / `mysql` |
| `GRIPPER_MYSQL_HOST` `_PORT` `_USER` `_PASSWORD` `_DB` | `127.0.0.1` `3306` `root` *(空)* `kuka_cell` | MySQL 后端 |

夹持力阈值、采样周期、历史记录长度、服务端账号在 `gripper_control/server/config.py`。

## OPC UA 节点（Objects → Gripper_1）

| 路径 | 类型 | 说明 |
|---|---|---|
| `DeviceConfig/ModelNumber` | UInt16 | 舵机型号 |
| `DeviceConfig/DeviceID` | Byte | 总线 ID |
| `DeviceConfig/CurrentLimit` | UInt16 | 电流上限 |
| `DeviceConfig/VelocityLimit` | UInt32 | 速度上限 |
| `RealTimeState/PresentPosition` | Int32 | 当前脉冲位置 |
| `RealTimeState/PresentVelocity` | Int32 | 当前速度 |
| `RealTimeState/PresentForce` | Int32 | 电流绝对值，当夹持力用 |
| `RealTimeState/PresentVoltage` | Double | 供电电压 |
| `RealTimeState/PresentTemperature` | Byte | 电机温度 |
| `RealTimeState/TorqueEnabled` | Boolean | 扭矩使能 |
| `RealTimeState/OperatingMode` | Byte | 1 速度 / 3 位置 / 4 扩展位置 / 5 电流位置 / 16 电流 |
| `RealTimeState/IsGripping` | Boolean | 服务端按 `force > 200` 判定 |
| `RealTimeState/HardwareError` | Byte | 0 正常，非 0 为过载/过热/过压 |
| `Controls/Open` | Method | `() -> Boolean` |
| `Controls/Close` | Method | `() -> Boolean`，内部带 force_threshold 防卡死 |
| `Controls/MoveToPosition` | Method | `(Int32 TargetPosition, Boolean WaitToReach) -> Boolean` |
| `Controls/SetTorque` | Method | `(Boolean Enable) -> Boolean` |
| `Controls/SetOperatingMode` | Method | `(Byte Mode) -> Boolean`，夹持建议模式 5 |
| `Controls/SetDriveMode` | Method | `(Byte Mode) -> Boolean` |

`PresentPosition / PresentForce / HardwareError` 开了历史记录（1 天 / 10000 条）。
节点树和方法签名与原 ABB 项目完全一致，原来的客户端和 UaExpert 配置可以直接连。

## MySQL 建表

```sql
CREATE TABLE `ABB_gripper` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `ts` REAL,
  `position` INT, `velocity` INT, `force` INT COMMENT '电流绝对值',
  `voltage` REAL, `temperature` INT,
  `torque_enabled` INT, `operating_mode` INT,
  `is_gripping` INT, `hardware_error` INT,
  `receive_ts` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='Dynamixel gripper snapshots';
```

sqlite 后端会自己建表。

## 测试

```bash
pytest -q
```

`tests/fake_driver.py` 是一个按时间移动的软件假夹爪，接口与 `GripperController` 相同。
测试启动真实的 OPC UA 服务端和客户端，覆盖：张开、夹住物体、夹空判定、移动、切模式、
关扭矩、订阅回调、memory 与 sqlite 落库。不需要串口和舵机。

## 相对原 ABB 项目的改动

| 文件 | 改动 |
|---|---|
| `server/driver.py` | `open_gripper()` / `close_gripper()` 补上返回值（原来不返回，OPC UA `Open()`/`Close()` 永远回 `None`，客户端 `open_gripper()` 因此总是 `False` 且跳过等待）；串口、波特率、ID 可用环境变量覆盖；去掉未使用的 `matplotlib` 导入 |
| `server/opcua_server.py` | 包内导入代替 `sys.path` / `importlib` 按路径加载；加 `run()` 入口 |
| `server/config.py` | 只保留 `GRIPPER_SERVER`；证书目录改为 `GRIPPER_CERT_DIR` |
| `server/gen_cert.py` | 证书写到配置的路径，而不是当前目录 |
| `client/*` | 去掉机器人部分；导入改为包内导入；逻辑未改 |
| `client/store.py` | 只保留夹爪表；MySQL 连接参数改从环境变量读，源码里不再有密码 |
| `client/cli.py` | 只保留 `monitor`（夹爪）和 `grip`；`move` / `demo` / `io` 依赖机械臂，留在原项目 |

## 已知问题

1. **舵机 ID**：驱动默认 `GRIPPER_ID = 1`，`DRIVER_NOTES.md` 写的是 6。上机前用 Dynamixel Wizard 确认。
2. **POS_OPEN / POS_CLOSE** 仍写在 `server/driver.py`（2400 / 5900），四次实测见 `DRIVER_NOTES.md`。
3. **默认账号** `admin` / `password123` 和明文端点（`ALLOW_NO_SECURITY=True`）只适合调试。
   生产环境改 `server/config.py`，并设置 `ABB_GRIPPER_USER` / `ABB_GRIPPER_PWD`。
4. **`Close` 的力度阈值**在服务端（`GRIP_FORCE_THRESHOLD`，默认 200），客户端改不了。
5. **模式 5 vs 模式 3**：夹硬物用 `SetOperatingMode(5)`。模式 3 会拉满扭矩强行到位，容易过载或掰坏夹爪。
6. **`driver.py` 与原项目各有一份**：原项目里的 `ABB程序/gripper/gripper.py` 和
   `Data_Function/ABB/Server/Gripper/gripper.py` 仍是旧版（无返回值）。以哪份为准需要你决定。
