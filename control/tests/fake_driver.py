"""软件假夹爪：接口与 gripper_control.server.driver.GripperController 一致，不碰串口。

只给测试用。动作方法每 50 ms 向目标走一步（阻塞，和真驱动一样）；闭合时如果设置了 object_at，
走到那里就停住并把电流抬到 400，模拟夹到了东西。
"""

import time

POS_OPEN, POS_CLOSE = 2400, 5900


class FakeGripperController:
    def __init__(self, object_at=None):
        self.position = POS_OPEN
        self.goal = POS_OPEN
        self.current = 0
        self.torque = 1
        self.mode = 3
        self.drive_mode = 0
        self.object_at = object_at
        self.velocity = 0

    # ---- 状态 ----
    def _step(self):
        if self.object_at is not None and self.goal > self.position >= self.object_at:
            self.current = 400
            self.velocity = 0          # 被物体挡住，停转
            return
        d = self.goal - self.position
        step = max(-500, min(500, d))
        self.position += step
        self.velocity = 50 if step else 0
        self.current = 0

    def get_all_status(self):
        # 只读，不推进运动（运动由 _run_to 在后台线程里按时间推进，和真舵机一样）
        return {
            "Model Number": 1020, "舵机 ID": 1, "波特率": 3, "Drive Mode": self.drive_mode,
            "Operating Mode": self.mode, "温度限制": 80, "最大电压限制": 16.0,
            "电流限制": 1193, "速度限制": 200, "位置上限": 4095,
            "扭矩状态": self.torque, "硬件错误": 0, "位置 P增益": 800,
            "目标位置": self.goal, "当前速度": self.velocity,
            "当前位置": self.position, "当前电压": 12.1, "当前温度": 35,
            "当前压力(电流)": self.current,
        }

    # ---- 动作（返回值与修正后的 driver 一致）----
    def _run_to(self, target, check_force=False, force_threshold=200):
        self.goal = target
        for _ in range(50):
            time.sleep(0.05)
            self._step()
            if abs(self.goal - self.position) <= 15:
                return True
            if check_force and abs(self.current) > force_threshold:
                return True
        return False

    def open_gripper(self, target_pos=POS_OPEN):
        return self._run_to(target_pos)

    def close_gripper(self, target_pos=POS_CLOSE, force_threshold=200):
        return self._run_to(target_pos, check_force=True, force_threshold=force_threshold)

    def move_to_position(self, target_position, wait_to_reach=False):
        if wait_to_reach:
            return self._run_to(target_position)
        self.goal = target_position
        return True

    def set_torque_enable(self, enable):
        self.torque = 1 if enable else 0
        return True

    def set_operating_mode(self, mode):
        self.mode = mode
        return True

    def set_drive_mode(self, mode):
        self.drive_mode = mode
        return True

    def close_connection(self):
        pass
