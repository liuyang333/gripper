# 找到已识别的串口设备及其硬件 ID
import serial.tools.list_ports

def list_available_ports():
    ports = serial.tools.list_ports.comports()
    if not ports:
        print("❌ 未发现任何可用串口设备！请检查硬件连接和驱动。")
        return

    print(f"✅ 发现 {len(ports)} 个串口设备：")
    for port, desc, hwid in sorted(ports):
        print(f"端口: {port}")
        print(f"  描述: {desc}")
        print(f"  硬件ID: {hwid}")
        print("-" * 30)

def main():
    """命令行入口：gripper-ports"""
    list_available_ports()


if __name__ == "__main__":
    main()
