1. 下载安装CP210x驱动（https://www.silabs.com/software-and-tools/usb-to-uart-bridge-vcp-drivers?tab=downloads）
2. 使用port.py找到对应的端口信息:
USB VID:PID=0403:6014 SER=FT5NSNUBA
3. 将信息写入到程序中test.py
4. 代码中的 POS_OPEN（张开时的脉冲值）和 POS_CLOSE（闭合时的脉冲值）需要修改。先打开 Robotis 官方的 Dynamixel Wizard 2.0 软件，连接上舵机，关闭扭矩（Torque Off），用手轻轻掰动夹爪到“完全张开”和“完全闭合”的位置，分别记录下软件界面显示的 Present Position 数值，然后填入代码。
5. GRIPPER_ID = 6。检查夹爪舵机背面拨码或者你在组装 SO-100 时烧录的 ID。如果 SO-100 的 6 个自由度完全按官方文档配置，夹爪通常是 ID 6。
6. 波特率 (BAUDRATE) LeRobot 默认配置通常是 1M 波特率。如果你的舵机出厂默认是 57600 且没有改过，代码在运行时会提示“找不到舵机”或“通信错误”。如果遇到报错，可以尝试把这里改成 57600 试试。
下载DYNAMIXEL Wizard 2.0（https://en.robotis.com/service/download.php?no=1670），安装好后连接。然后查看各个数值
GRIPPER_ID  ID
BAUDRATE    Baud Rate
POS_OPEN    Present Position（打开夹爪）
POS_CLOSE   Present Position（关闭夹爪）
第一次开合是2352， 5968
第二次是2295，5996
第三次2329，5985
第四次 2324，5958

其他参数
Operating Mode：运行模式，对于夹爪，强烈建议使用模式 5。为什么？因为如果在模式 3 下夹持硬物，舵机会不顾一切地想要到达目标位置（最大扭矩），容易导致电机过载发烫或夹爪断裂；而在模式 5 下，你可以通过设置目标电流（夹爪力度）来夹取物品，夹紧了就会自动保持设定的力度，非常安全。

Torque Enable (扭矩使能)：0 = OFF（断电放松）：你可以用手随意转动舵机（方便你刚才去测量张开和闭合的位置）。1 = ON（通电锁死）：舵机会锁死在当前位置，此时只能通过代码或软件发送指令来让它转动。

Goal Velocity (目标速度): 限制夹爪闭合或张开的速度。如果你觉得夹爪动作太猛，可以在代码里或者在这个软件里把速度调低（比如设为 50）。

Goal Position (目标位置): 这就是你想让舵机转到的目标刻度。你的 Python 代码 send_gripper_goal() 本质上就是在通过串口往这个地址（116）写入对应的 Decimal 数值。

Present Position (当前位置): 舵机内部编码器实时反馈的当前位置刻度。图 4 中它和目标位置一样都是 2298，说明舵机已经精准停在了指令位置。

7. 各个变量的意义
A. 基础配置与安全限制 (EEPROM 区域)
地址 (Addr),名称 (Name),含义说明,代表的意义/作用
0,Model Number,型号代码,识别舵机型号（如 1020 代表 XM430-W210）。
7,ID,舵机 ID,区分总线上不同舵机的唯一编号。
8,Baud Rate,波特率,"通信速率（如 1 代表 57600bps, 3 代表 1Mbps）。"
10,Drive Mode,驱动模式,设置旋转方向（正/反）及主从模式。
11,Operating Mode,运行模式,核心设置：1-速度控制，3-位置控制，4-扩展位置，16-电流控制。
31,Temperature Limit,温度限制,内部温度上限，超过此值会断电报警保护。
32 / 34,Max/Min Voltage,电压限制,工作电压范围（低于或高于此值会停止工作）。
38,Current Limit,电流限制,限制最大输出电流，直接保护电机不被烧毁。
44,Velocity Limit,速度限制,限制电机的最高转速。
48 / 52,Position Limit,位置限制,设定舵机可转动的物理角度范围。

B. 控制开关与实时状态 (RAM 区域)
地址 (Addr),名称 (Name),含义说明,代表的意义/作用
64,Torque Enable,扭矩使能,1-电机上电锁死，0-电机释放。修改 EEPROM 须先置 0。
70,Hardware Error,硬件错误状态,如果为 0 表示正常；若不为 0 则代表过载、过热等故障。
80 / 84,Position D/P Gain,位置 PID 增益,决定舵机移动到目标的力度和阻尼。P越大越“硬”，D越大越“稳”。
116,Goal Position,目标位置,你希望舵机旋转到的位置（写操作）。
128,Present Velocity,当前速度,舵机实时的转动速度（读操作）。
132,Present Position,当前位置,舵机实际所处的实时位置（读操作）。
144,Present Voltage,当前电压,实时反馈供电电压。
146,Present Temp,当前温度,实时反馈电机内部温度。

C. 间接寻址映射 (Indirect Address)
地址 (Addr),名称 (Name),代表的意义
"168, 170...",Indirect Address,“指针”：你填入一个控制表的地址（如填 132）。
"224, 225...",Indirect Data,“镜像数据”：访问这里就相当于访问上面填写的地址。


基于电流的力感测（Current-based Force Sensing）。如果你需要精确的牛顿（N）单位，通常需要查阅 XM430 的手册查找其转矩常数 $K_t$，并结合夹爪连杆的机械结构（杠杆比例）进行换算。