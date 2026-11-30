import os
import time
import platform
import threading # 引入线程锁，防止多线程访问串口时发生冲突
# import matplotlib.pyplot as plt   # standalone: 绘图代码已全部注释，去掉这项重依赖
from dynamixel_sdk import * # ================= 1. 自动检测系统与串口配置 =================
current_os = platform.system()
print(f"[*] 自动检测到当前操作系统为: {current_os}")

if current_os == 'Windows':
    DEVICENAME = 'COM7' 
elif current_os == 'Darwin':
    DEVICENAME = '/dev/tty.usbmodem1234561'
elif current_os == 'Linux':
    DEVICENAME = '/dev/ttyUSB0'
else:
    DEVICENAME = 'COM1'
    print("[!] 未知的操作系统，使用默认串口名。")

DEVICENAME = os.getenv("GRIPPER_PORT", DEVICENAME)   # standalone: 换机器时用环境变量改串口
print(f"[*] 准备连接的串口名称为: {DEVICENAME}")

# ================= 2. 舵机参数配置区 =================
PROTOCOL_VERSION = 2.0
BAUDRATE = int(os.getenv("GRIPPER_BAUDRATE", "1000000"))
GRIPPER_ID = int(os.getenv("GRIPPER_ID", "1"))   # DRIVER_NOTES.md 写的是 6，上机前确认

# ----------------- 控制表地址 (XM430) -----------------
# ADDR_HARDWARE_ERROR = 70     
# ADDR_TORQUE_ENABLE = 64      
# ADDR_GOAL_POSITION = 116     
# ADDR_PRESENT_CURRENT = 126   
# ADDR_PRESENT_POSITION = 132  
# ----------------- 控制表地址与数据长度 (XM430) -----------------
# 【EEPROM 区域】注意：修改此区域数据必须先将扭矩关闭 (TORQUE_ENABLE = 0)
ADDR_MODEL_NUMBER = 0          # 2 bytes (只读)
ADDR_ID = 7                    # 1 byte
ADDR_BAUDRATE = 8              # 1 byte
ADDR_DRIVE_MODE = 10           # 1 byte
ADDR_OPERATING_MODE = 11       # 1 byte
ADDR_TEMP_LIMIT = 31           # 1 byte
ADDR_MAX_VOLTAGE_LIMIT = 32    # 2 bytes
ADDR_MIN_VOLTAGE_LIMIT = 34    # 2 bytes
ADDR_CURRENT_LIMIT = 38        # 2 bytes
ADDR_VELOCITY_LIMIT = 44       # 4 bytes
ADDR_MAX_POS_LIMIT = 48        # 4 bytes
ADDR_MIN_POS_LIMIT = 52        # 4 bytes

# 【RAM 区域】随时可改
ADDR_TORQUE_ENABLE = 64        # 1 byte
ADDR_HARDWARE_ERROR = 70       # 1 byte (只读)
ADDR_POS_D_GAIN = 80           # 2 bytes
ADDR_POS_I_GAIN = 82           # 2 bytes
ADDR_POS_P_GAIN = 84           # 2 bytes
ADDR_GOAL_POSITION = 116       # 4 bytes
ADDR_PRESENT_CURRENT = 126     # 2 bytes (只读，即夹爪当前施加的压力/电流)
ADDR_PRESENT_VELOCITY = 128    # 4 bytes (只读)
ADDR_PRESENT_POSITION = 132    # 4 bytes (只读)
ADDR_PRESENT_VOLTAGE = 144     # 2 bytes (只读，单位: 0.1V)
ADDR_PRESENT_TEMP = 146        # 1 byte (只读，单位: 摄氏度)

# ----------------- 夹爪开合位置参数 -----------------
POS_OPEN = 2400
POS_CLOSE = 5900  

# 手动与自动控制参数 
TORQUE_ENABLE = 1
TORQUE_DISABLE = 0

DXL_MOVING_STATUS_THRESHOLD = 15  

# ----------------- 夹爪开合阈值，超过阈值视为夹紧 -----------------
GRIP_FORCE_THRESHOLD = 200
# ==================================================

class GripperController:
    def __init__(self):
        self.portHandler = PortHandler(DEVICENAME)
        self.packetHandler = PacketHandler(PROTOCOL_VERSION)

        # 硬件互斥锁和运动状态标志位
        self.lock = threading.Lock() 
        self.is_moving = False

        # 1. 打开串口与设置波特率
        if not self.portHandler.openPort():
            print(f"[-] 打开串口失败: {DEVICENAME}")
            quit()
        if not self.portHandler.setBaudRate(BAUDRATE):
            print("[-] 设置波特率失败")
            quit()

        # 2. 开启舵机扭矩
        dxl_comm_result, dxl_error = self.packetHandler.write1ByteTxRx(
            self.portHandler, GRIPPER_ID, ADDR_TORQUE_ENABLE, TORQUE_ENABLE)
        
        if dxl_comm_result != COMM_SUCCESS:
            print(f"[-] 开启扭矩通信错误: {self.packetHandler.getTxRxResult(dxl_comm_result)}")
        elif dxl_error != 0:
            print(f"[-] 舵机硬件报错: {self.packetHandler.getRxPacketError(dxl_error)}")
        else:
            print(f"[+] 成功连接到 ID:{GRIPPER_ID} 舵机，扭矩已开启。\n")

        # ================= 3. 初始化实时绘图 =================
        # plt.ion()  
        # self.fig, self.ax = plt.subplots(figsize=(10, 5)) # 稍微加宽了图表
        # self.line, = self.ax.plot([], [], 'b-', linewidth=2, label='Current Load (Force)')
        
        # self.ax.set_xlabel('Time (s)')
        # self.ax.set_ylabel('Force Magnitude (Absolute Current)')
        # self.ax.set_title('Real-Time Gripper Force (Continuous Test)')
        # self.ax.grid(True, linestyle='--', alpha=0.6)
        # self.ax.legend()
        
        self.time_data = []
        self.force_data = []
        self.start_time = time.time()
        self.is_running = True # 控制主循环的标志
        # =====================================================

    # ================= 加入互斥锁的通用读写接口 =================
    def write_param(self, addr, length, value):
        """通用写入方法（带锁）"""
        with self.lock:  # [修改] 防止并发写入
            if length == 1:
                dxl_comm_result, dxl_error = self.packetHandler.write1ByteTxRx(self.portHandler, GRIPPER_ID, addr, value)
            elif length == 2:
                dxl_comm_result, dxl_error = self.packetHandler.write2ByteTxRx(self.portHandler, GRIPPER_ID, addr, value)
            elif length == 4:
                dxl_comm_result, dxl_error = self.packetHandler.write4ByteTxRx(self.portHandler, GRIPPER_ID, addr, value)
            else:
                print(f"[-] 不支持的数据长度: {length}")
                return False

            if dxl_comm_result != COMM_SUCCESS:
                print(f"[-] 写入地址 {addr} 失败: {self.packetHandler.getTxRxResult(dxl_comm_result)}")
                return False
            elif dxl_error != 0:
                print(f"[-] 写入地址 {addr} 硬件报错: {self.packetHandler.getRxPacketError(dxl_error)}")
                return False
            return True

    def read_param(self, addr, length, is_signed=False):
        """通用读取方法（带锁）"""
        with self.lock:  # [修改] 防止并发读取
            if length == 1:
                data, dxl_comm_result, dxl_error = self.packetHandler.read1ByteTxRx(self.portHandler, GRIPPER_ID, addr)
            elif length == 2:
                data, dxl_comm_result, dxl_error = self.packetHandler.read2ByteTxRx(self.portHandler, GRIPPER_ID, addr)
            elif length == 4:
                data, dxl_comm_result, dxl_error = self.packetHandler.read4ByteTxRx(self.portHandler, GRIPPER_ID, addr)
            else:
                print(f"[-] 不支持的数据长度: {length}")
                return None

            if dxl_comm_result != COMM_SUCCESS:
                # print(f"[-] 读取地址 {addr} 失败: {self.packetHandler.getTxRxResult(dxl_comm_result)}")
                return None

            # 处理有符号数
            if is_signed:
                if length == 2 and data > 32767:
                    data -= 65536
                elif length == 4 and data > 2147483647:
                    data -= 4294967296
            return data

    def get_gripper_info(self):
        """获取夹爪的实时状态信息"""
        pos, _, _ = self.packetHandler.read4ByteTxRx(self.portHandler, GRIPPER_ID, ADDR_PRESENT_POSITION)
        current, _, _ = self.packetHandler.read2ByteTxRx(self.portHandler, GRIPPER_ID, ADDR_PRESENT_CURRENT)
        
        if current > 32767:
            current -= 65536
            
        hw_err, _, _ = self.packetHandler.read1ByteTxRx(self.portHandler, GRIPPER_ID, ADDR_HARDWARE_ERROR)

        return {
            "position": pos,
            "current_load": current,
            "hardware_error": hw_err
        }

    # def update_plot(self, current_load):
    #     """更新实时图像"""
    #     current_time = time.time() - self.start_time
        
    #     self.time_data.append(current_time)
    #     self.force_data.append(abs(current_load))
        
    #     # 增加到了 300 个点，确保能看到一个完整的开合波形周期
    #     if len(self.time_data) > 300:
    #         self.time_data.pop(0)
    #         self.force_data.pop(0)
            
    #     self.line.set_xdata(self.time_data)
    #     self.line.set_ydata(self.force_data)
        
    #     self.ax.relim()
    #     self.ax.autoscale_view()
        
    #     plt.pause(0.01)

    def send_gripper_goal(self, target_position, check_force=False, force_threshold=GRIP_FORCE_THRESHOLD):
        """发送目标位置并在移动过程中监控受力"""
        self.is_moving = True  # [新增] 标记开始运动
        try:
            self.write_param(ADDR_GOAL_POSITION, 4, target_position)
            timeout_counter = 0
            
            while True:
                info = self.get_gripper_info()
                current_pos = info["position"]
                current_load = info["current_load"]
                
                # 条件1：到达设定目标位置
                if abs(target_position - current_pos) <= DXL_MOVING_STATUS_THRESHOLD:
                    return True
                
                timeout_counter += 1
                
                # 条件2：检测到阻力
                if check_force and timeout_counter > 10: 
                    if abs(current_load) > force_threshold:
                        print(f"  [√] 检测到物体阻力 (力:{abs(current_load)} mA)！稳稳夹住。")
                        return True

                # 条件3：超时保护
                if timeout_counter > 200: 
                    print("  [!] 动作超时 (未到达位置且未检测到阻力)。")
                    return False
                
                time.sleep(0.02) # [新增] 避免死循环跑满CPU
        finally:
            self.is_moving = False # [新增] 无论成功失败，恢复运动状态
    # def send_gripper_goal(self, target_position, check_force=False, force_threshold=GRIP_FORCE_THRESHOLD):
    #     """发送目标位置并在移动过程中实时绘制受力波形"""
    #     self.packetHandler.write4ByteTxRx(
    #         self.portHandler, GRIPPER_ID, ADDR_GOAL_POSITION, target_position)

    #     timeout_counter = 0
    #     while True:
    #         info = self.get_gripper_info()
    #         current_pos = info["position"]
    #         current_load = info["current_load"]
            
    #         # 绘图更新放在这里，确保每次状态读取后都能刷新波形图
    #         # self.update_plot(current_load)

    #         # 条件1：到达设定目标位置
    #         if abs(target_position - current_pos) <= DXL_MOVING_STATUS_THRESHOLD:
    #             return True
            
    #         timeout_counter += 1
            
    #         # 条件2：【核心修复】如果在闭合时，受力超过阈值，直接判定为夹取成功，退出等待！
    #         if check_force and timeout_counter > 10: # 忽略前10次的电机启动瞬时电流
    #             if abs(current_load) > GRIP_FORCE_THRESHOLD:
    #                 print(f"  [√] 检测到物体阻力 (力:{abs(current_load)} mA)！已停止继续施压，稳稳夹住。")
    #                 return True

    #         # 条件3：超时保护
    #         if timeout_counter > 200: 
    #             print("  [!] 动作超时 (未到达位置且未检测到阻力)。")
    #             return False

    # ================= 新增：通用读写接口 =================
    def write_param(self, addr, length, value):
        """通用写入方法（带锁）"""
        with self.lock:  # 防止 Python 层面的并发写入
            # 【核心修复】：强行清除 SDK 内部可能因报错而卡死的占用标志
            self.portHandler.is_using = False 
            
            if length == 1:
                dxl_comm_result, dxl_error = self.packetHandler.write1ByteTxRx(self.portHandler, GRIPPER_ID, addr, value)
            elif length == 2:
                dxl_comm_result, dxl_error = self.packetHandler.write2ByteTxRx(self.portHandler, GRIPPER_ID, addr, value)
            elif length == 4:
                dxl_comm_result, dxl_error = self.packetHandler.write4ByteTxRx(self.portHandler, GRIPPER_ID, addr, value)
            else:
                print(f"[-] 不支持的数据长度: {length}")
                return False

            if dxl_comm_result != COMM_SUCCESS:
                # 注释掉报错打印，防止在偶发丢包时刷屏干扰视线
                # print(f"[-] 写入地址 {addr} 失败: {self.packetHandler.getTxRxResult(dxl_comm_result)}")
                return False
            elif dxl_error != 0:
                # print(f"[-] 写入地址 {addr} 硬件报错: {self.packetHandler.getRxPacketError(dxl_error)}")
                return False
            return True

    def read_param(self, addr, length, is_signed=False):
        """通用读取方法（带锁）"""
        with self.lock:  # 防止 Python 层面的并发读取
            # 【核心修复】：强行清除 SDK 内部可能因报错而卡死的占用标志
            self.portHandler.is_using = False 
            
            if length == 1:
                data, dxl_comm_result, dxl_error = self.packetHandler.read1ByteTxRx(self.portHandler, GRIPPER_ID, addr)
            elif length == 2:
                data, dxl_comm_result, dxl_error = self.packetHandler.read2ByteTxRx(self.portHandler, GRIPPER_ID, addr)
            elif length == 4:
                data, dxl_comm_result, dxl_error = self.packetHandler.read4ByteTxRx(self.portHandler, GRIPPER_ID, addr)
            else:
                print(f"[-] 不支持的数据长度: {length}")
                return None

            if dxl_comm_result != COMM_SUCCESS:
                # 注释掉报错打印，遇到错误直接返回 None，由上层过滤即可
                # print(f"[-] 读取地址 {addr} 失败: {self.packetHandler.getTxRxResult(dxl_comm_result)}")
                return None

            # 处理有符号数
            if is_signed:
                if length == 2 and data > 32767:
                    data -= 65536
                elif length == 4 and data > 2147483647:
                    data -= 4294967296
            return data
    # def write_param(self, addr, length, value):
    #     """通用写入方法"""
    #     if length == 1:
    #         dxl_comm_result, dxl_error = self.packetHandler.write1ByteTxRx(self.portHandler, GRIPPER_ID, addr, value)
    #     elif length == 2:
    #         dxl_comm_result, dxl_error = self.packetHandler.write2ByteTxRx(self.portHandler, GRIPPER_ID, addr, value)
    #     elif length == 4:
    #         dxl_comm_result, dxl_error = self.packetHandler.write4ByteTxRx(self.portHandler, GRIPPER_ID, addr, value)
    #     else:
    #         print(f"[-] 不支持的数据长度: {length}")
    #         return False

    #     if dxl_comm_result != COMM_SUCCESS:
    #         print(f"[-] 写入地址 {addr} 失败: {self.packetHandler.getTxRxResult(dxl_comm_result)}")
    #         return False
    #     elif dxl_error != 0:
    #         print(f"[-] 写入地址 {addr} 硬件报错: {self.packetHandler.getRxPacketError(dxl_error)}")
    #         return False
    #     return True

    # def read_param(self, addr, length, is_signed=False):
        # """通用读取方法"""
        # if length == 1:
        #     data, dxl_comm_result, dxl_error = self.packetHandler.read1ByteTxRx(self.portHandler, GRIPPER_ID, addr)
        # elif length == 2:
        #     data, dxl_comm_result, dxl_error = self.packetHandler.read2ByteTxRx(self.portHandler, GRIPPER_ID, addr)
        # elif length == 4:
        #     data, dxl_comm_result, dxl_error = self.packetHandler.read4ByteTxRx(self.portHandler, GRIPPER_ID, addr)
        # else:
        #     print(f"[-] 不支持的数据长度: {length}")
        #     return None

        # if dxl_comm_result != COMM_SUCCESS:
        #     print(f"[-] 读取地址 {addr} 失败: {self.packetHandler.getTxRxResult(dxl_comm_result)}")
        #     return None

        # # 处理有符号数 (补码转换)
        # if is_signed:
        #     if length == 2 and data > 32767:
        #         data -= 65536
        #     elif length == 4 and data > 2147483647:
        #         data -= 4294967296
        # return data

    def get_all_status(self):
        """一次性读取你要求的所有核心变量（带有防 None 崩溃机制）"""
        
        # 为了防止直接在字典里写长代码不好阅读，我们可以用 or 0 来赋默认值
        # 比如: (self.read_param(...) or 0) / 10.0  这样即使返回 None，也会用 0 来除
        
        status = {
            "Model Number": self.read_param(ADDR_MODEL_NUMBER, 2),
            "舵机 ID": self.read_param(ADDR_ID, 1),
            "波特率": self.read_param(ADDR_BAUDRATE, 1),
            "Drive Mode": self.read_param(ADDR_DRIVE_MODE, 1),
            "Operating Mode": self.read_param(ADDR_OPERATING_MODE, 1),
            "温度限制": self.read_param(ADDR_TEMP_LIMIT, 1),
            
            # 【修复点 1】: 最大电压限制
            "最大电压限制": (self.read_param(ADDR_MAX_VOLTAGE_LIMIT, 2) or 0) / 10.0, 
            
            "电流限制": self.read_param(ADDR_CURRENT_LIMIT, 2),
            "速度限制": self.read_param(ADDR_VELOCITY_LIMIT, 4),
            "位置上限": self.read_param(ADDR_MAX_POS_LIMIT, 4, is_signed=True),
            "扭矩状态": self.read_param(ADDR_TORQUE_ENABLE, 1),
            "硬件错误": self.read_param(ADDR_HARDWARE_ERROR, 1),
            "位置 P增益": self.read_param(ADDR_POS_P_GAIN, 2),
            "目标位置": self.read_param(ADDR_GOAL_POSITION, 4, is_signed=True),
            "当前速度": self.read_param(ADDR_PRESENT_VELOCITY, 4, is_signed=True),
            "当前位置": self.read_param(ADDR_PRESENT_POSITION, 4, is_signed=True),
            
            # 【修复点 2】: 当前电压
            "当前电压": (self.read_param(ADDR_PRESENT_VOLTAGE, 2) or 0) / 10.0,
            
            "当前温度": self.read_param(ADDR_PRESENT_TEMP, 1),
            "当前压力(电流)": self.read_param(ADDR_PRESENT_CURRENT, 2, is_signed=True)
        }
        
        # 【重要安全机制】：如果这一次查询中有任何一个核心变量返回了 None（通信丢包）
        # 我们就直接返回 None，放弃这一轮的数据更新，等待下一次循环重新读取。
        # 这样可以防止残缺的数据被写入到 OPC UA 节点中引发其他问题。
        if any(v is None for v in status.values()):
            return None
            
        return status
    # def get_all_status(self):
    #     """一次性读取你要求的所有核心变量"""
    #     status = {
    #         "Model Number": self.read_param(ADDR_MODEL_NUMBER, 2),
    #         "舵机 ID": self.read_param(ADDR_ID, 1),
    #         "波特率": self.read_param(ADDR_BAUDRATE, 1),
    #         "Drive Mode": self.read_param(ADDR_DRIVE_MODE, 1),
    #         "Operating Mode": self.read_param(ADDR_OPERATING_MODE, 1),
    #         "温度限制": self.read_param(ADDR_TEMP_LIMIT, 1),
    #         "最大电压限制": self.read_param(ADDR_MAX_VOLTAGE_LIMIT, 2) / 10.0, # 单位为0.1V
    #         "电流限制": self.read_param(ADDR_CURRENT_LIMIT, 2),
    #         "速度限制": self.read_param(ADDR_VELOCITY_LIMIT, 4),
    #         "位置上限": self.read_param(ADDR_MAX_POS_LIMIT, 4, is_signed=True),
    #         "扭矩状态": self.read_param(ADDR_TORQUE_ENABLE, 1),
    #         "硬件错误": self.read_param(ADDR_HARDWARE_ERROR, 1),
    #         "位置 P增益": self.read_param(ADDR_POS_P_GAIN, 2),
    #         "目标位置": self.read_param(ADDR_GOAL_POSITION, 4, is_signed=True),
    #         "当前速度": self.read_param(ADDR_PRESENT_VELOCITY, 4, is_signed=True),
    #         "当前位置": self.read_param(ADDR_PRESENT_POSITION, 4, is_signed=True),
    #         "当前电压": self.read_param(ADDR_PRESENT_VOLTAGE, 2) / 10.0,
    #         "当前温度": self.read_param(ADDR_PRESENT_TEMP, 1),
    #         "当前压力(电流)": self.read_param(ADDR_PRESENT_CURRENT, 2, is_signed=True)
    #     }
    #     return status
    
    # =============== 向外暴露的可传参方法 ===============
    def open_gripper(self, target_pos=POS_OPEN):
        """传入自定义打开位置，不传则使用默认值"""
        target = target_pos if target_pos is not None else POS_OPEN
        print(f"\n[{time.strftime('%H:%M:%S')}] 执行: 打开夹爪 (目标:{target})...")
        # 打开时不需要检测阻力
        ok = self.send_gripper_goal(target, check_force=False)
        print("  -> 打开完毕。")
        return ok   # standalone: 原来没有返回值，OPC UA Open() 永远回 None/False

    def close_gripper(self, target_pos=POS_CLOSE, force_threshold=200):
        """传入自定义闭合位置，不传则使用默认值"""
        target = target_pos if target_pos is not None else POS_CLOSE
        print(f"\n[{time.strftime('%H:%M:%S')}] 执行: 关闭夹爪 (目标:{target})...")
        # 闭合时必须开启 check_force=True，防止死等！
        ok = self.send_gripper_goal(target, check_force=True, force_threshold=force_threshold)
        print("  -> 闭合动作完成。")
        return ok   # standalone: 同上，Close() 现在如实返回是否到位/夹住

    def wait_and_plot(self, wait_time):
        end_wait = time.time() + wait_time
        while time.time() < end_wait and self.is_running:
            info = self.get_gripper_info()
            
            # 这里不直接调用 update_plot，而是把绘图逻辑放在外面，这样就能在主循环里持续刷新波形图了
            # self.update_plot(info["current_load"])

    def close_connection(self):
        print("\n[*] 正在关闭扭矩并释放串口...")
        self.packetHandler.write1ByteTxRx(self.portHandler, GRIPPER_ID, ADDR_TORQUE_ENABLE, TORQUE_DISABLE)
        self.portHandler.closePort()
        # plt.ioff()
        # plt.close(self.fig)
        print("[+] 资源释放完毕，程序退出。")

    # ================= 模式与状态控制扩展函数 =================

    def set_torque_enable(self, enable: bool):
        """
        切换 Torque Enable 状态
        :param enable: True 开启扭矩 (锁轴)，False 关闭扭矩 (释放)
        """
        val = 1 if enable else 0
        success = self.write_param(ADDR_TORQUE_ENABLE, 1, val)
        if success:
            state_str = "开启 (锁死)" if enable else "关闭 (释放)"
            print(f"[*] 扭矩已{state_str}")
        return success

    def set_operating_mode(self, mode: int):
        """
        切换 Operating Mode (运行模式)
        常用模式: 1(速度模式), 3(位置模式), 4(扩展多圈位置), 16(电流/力矩模式)
        自带安全机制: 自动处理修改 EEPROM 必需的扭矩开关动作
        """
        # 1. 获取当前扭矩状态
        current_torque = self.read_param(ADDR_TORQUE_ENABLE, 1)
        
        # 2. 如果扭矩是开着的，先关闭它
        if current_torque == 1:
            print("[!] 正在修改底层 Operating Mode，自动暂时关闭扭矩...")
            self.write_param(ADDR_TORQUE_ENABLE, 1, 0)
            
        # 3. 修改模式
        success = self.write_param(ADDR_OPERATING_MODE, 1, mode)
        if success:
            print(f"[+] Operating Mode 成功切换为: {mode}")
            
        # 4. 如果之前扭矩是开的，现在恢复开启
        if current_torque == 1:
            print("[*] 恢复扭矩开启状态...")
            self.write_param(ADDR_TORQUE_ENABLE, 1, 1)
            
        return success

    def set_drive_mode(self, mode: int):
        """
        切换 Drive Mode (驱动模式，如旋转方向反转、主从配置等)
        自带安全机制: 自动处理修改 EEPROM 必需的扭矩开关动作
        """
        current_torque = self.read_param(ADDR_TORQUE_ENABLE, 1)
        
        if current_torque == 1:
            print("[!] 正在修改底层 Drive Mode，自动暂时关闭扭矩...")
            self.write_param(ADDR_TORQUE_ENABLE, 1, 0)
            
        success = self.write_param(ADDR_DRIVE_MODE, 1, mode)
        if success:
            print(f"[+] Drive Mode 成功切换为: {mode}")
            
        if current_torque == 1:
            print("[*] 恢复扭矩开启状态...")
            self.write_param(ADDR_TORQUE_ENABLE, 1, 1)
            
        return success

    def move_to_position(self, target_position: int, wait_to_reach=False):
        """
        独立于夹爪开合的绝对位置移动
        :param target_position: 想要移动到的目标位置
        :param wait_to_reach: 是否阻塞代码直到到达该位置 (默认 False，即发完指令就去执行下一行代码)
        """
        print(f"[{time.strftime('%H:%M:%S')}] 独立指令: 移动至位置 -> {target_position}")
        self.write_param(ADDR_GOAL_POSITION, 4, target_position)
        
        # 如果需要阻塞等待它到位
        if wait_to_reach:
            timeout = 0
            while timeout < 100:  # 设置超时保护 (约 5 秒)
                current_pos = self.read_param(ADDR_PRESENT_POSITION, 4, is_signed=True)
                if current_pos is not None and abs(target_position - current_pos) <= DXL_MOVING_STATUS_THRESHOLD:
                    print("    -> 已平稳到达目标位置。")
                    return True
                time.sleep(0.05)
                timeout += 1
                
            print("    [!] 移动超时，可能被卡住或目标太远。")
            return False
            
        return True

# ================= 按键事件回调函数 =================
def on_key_press(event):
    if event.key == 'o':
        # 你可以在这里传入参数，比如：gripper.open_gripper(target_pos=2500)
        gripper.open_gripper()
    elif event.key == 'c':
        # 同样可以传参：gripper.close_gripper(target_pos=5000)
        gripper.close_gripper()
    elif event.key == 'q':
        gripper.is_running = False

# if __name__ == '__main__':
#     gripper = GripperController()
#     time.sleep(2.0) 

#     # 将键盘按键事件绑定到 matplotlib 图像窗口上
#     gripper.fig.canvas.mpl_connect('key_press_event', on_key_press)

#     print("\n==================================================")
#     print("[*] 交互测试已启动！请保持弹出的【波形图窗口】处于选中状态：")
#     print("  [ o ] 键 -> 打开夹爪")
#     print("  [ c ] 键 -> 关闭夹爪 (带有防卡死电流检测)")
#     print("  [ q ] 键 -> 退出程序")
#     print("==================================================\n")
    
#     try:
#         # 主循环不再死板地自动开合，而是只负责刷新波形和等待你的按键指令
#         while gripper.is_running and plt.fignum_exists(gripper.fig.number):
#             gripper.wait_and_plot(0.1)
            
#     except KeyboardInterrupt:
#         print("\n[!] 接收到退出指令 (Ctrl+C)...")
#     finally:
#         gripper.close_connection()