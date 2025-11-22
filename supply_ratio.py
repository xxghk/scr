import datetime
from collections import deque
from pid1_20250903 import PID
import time



class S:

    dead = 0.05

    def __init__(self, time_sleep: int, ctrl_type: str = "HARD"):
        self.ssv = None
        self.pjv = None
        self.expected_pjv_yq = None
        self.ssv_tips = None
        self.pjv_tips = None
        self.k1 = None
        self.k2 = None
        self.k = None
        self.sd = None
        self.dead_min = None
        self.dead_max = None
        his_length = int(1200 / time_sleep)
        self.pjv_his = deque(maxlen=his_length)

        self.pid_k1 = PID(
            PT=100, CP=time_sleep, TI=20, TD=5, OT=0.15, OB=-0.15)

        self.pid_k2 = PID(
            PT=100, CP=time_sleep, TI=20, TD=5, OT=0.15, OB=-0.15)

        self.ctrl_type = None
        if "hard" in ctrl_type.lower() or ctrl_type == "" or ctrl_type is None:
            self.ctrl_type = "HARD"
        if "soft" in ctrl_type.lower():
            self.ctrl_type = "SOFT"

    def update_set_value(self, set_value: float):
        self.sd = set_value
        if len(self.pjv_his) == 0:
            self.pjv_his.append(set_value)
        self.update_dead()

    def update_dead(self, dead: float = 0):
        if dead and dead > 0:
            self.dead = dead
        self.dead_min = self.sd * (1 - self.dead)
        self.dead_max = self.sd * (1 + self.dead)

    def update_ssv(self, ssv: float):
        self.ssv = ssv
        k1 = 0
        # tips:
        if ssv > self.dead_max:
            self.ssv_tips = "INCREASE"
        elif ssv < self.dead_min:
            self.ssv_tips = "DECREASE"
        else:
            self.ssv_tips = "NOT ENHANCE"

        # k1
        if self.ctrl_type == "SOFT":
            k1 = self.pid_k1.calculate(setPoint=self.sd, pv=ssv)

        elif self.ctrl_type == "HARD":
            if ssv > self.dead_max:
                k1 = 1 - self.dead_max / ssv
            elif ssv < self.dead_min:
                k1 = 1 - self.dead_min / ssv
            else:
                k1 = 0

        return k1


    def update_pjv(self, ssv: float, t_min: int = None):

        if t_min is None:
            t = datetime.datetime.now()
            t = t.minute
        else:
            t = t_min

        self.pjv_his.append(ssv)
        self.pjv_his.append(self.sd)

        pjv = float(sum(self.pjv_his) / len(self.pjv_his))
        pjv = round(pjv, 5)
        self.pjv = pjv
        self.expected_pjv_yq = (self.sd * 60 - pjv * (t - 0)) / (60 - t)
        # k2 = 1 - self.pjv / self.sd
        k2 = 1 - self.sd / self.pjv
        if k2 > 1:
            self.pjv_tips = "PROTECT!"
        elif k2 < 1:
            self.pjv_tips = "SAVING!"

        if self.ctrl_type == "SOFT":
            k2 = self.pid_k2.calculate(setPoint=pjv, pv=ssv)
        elif self.ctrl_type == "HARD":
            pass

        return k2

    def update_k(self, ssv: float, **kwargs):
        if kwargs.get("t_min"):
            t_min = kwargs.get("t_min")
        else:
            t_min = None

        if ssv < 1:
            ssv = 1
        elif ssv > 1000:
            ssv = 1000

        self.k1 = self.update_ssv(ssv)
        self.k2 = self.update_pjv(ssv, t_min=t_min)
        kk = 1 + self.k1 / 50 + self.k2 / 100
        # # kk 在 0.5-1.5 之间
        if kk < 0.75:
            kk = 0.75
        elif kk > 1.25:
            kk = 1.25

        self.k = kk
        return kk


    def test_pjv(self):

        for t in range(0, 60):
            for i in range(20, 60):
                k2 = self.update_pjv(ssv=i, t_min=t)

                fff = f"""Time [{t}] SSV [{i}], PJV [{round(self.pjv, 2)}], EXPECTED k2 [{round(k2*100, 4)}%]"""
                print(fff)


    def test_k(self):
        for t in range(0, 60):
            for i in range(1, 60):
                kk = self.update_k(ssv=i, t_min=t)

                fff = f"""Time [{t}] SSV [{i}], PJV [{round(self.pjv, 2)}], EXPECTED kk [{round(kk, 4)}]"""
                print(fff)


    def __str__(self):
        f = f"""
    CLASS [{self.__class__.__name__}] INFORMATION AS BELOW:
        TARGET SET VALUE [{round(self.sd, 2)}] IN DEAD RANGE [{round(self.dead_min, 2)} - {round(self.dead_max, 2)}]
        CURRENT VALUE OF [{round(self.ssv, 2)}] MAKES:
            Ratio [{round(self.k1, 2)}] TO {self.ssv_tips} CURRENT VALUE TO TARGET
        CURRENT HIS_MEAN OF [{round(self.pjv, 2)}] MAKES:
            Ratio [{round(self.k2, 2)}] TO {self.pjv_tips} MEAN VALUE TO EXPECTED MEAN VALUE [{round(self.expected_pjv_yq, 2)}]
        Total ratio = [{round(self.k, 5)}]
        """

        return f


import datetime
import time
from collections import deque
from pid1_20250903 import PID


# ... existing code ...

class ValveInput:
    """
    阀门输入滤波类，用于减少阀门开度波动
    在stable_time时间内收集输入值，输出时返回平均值
    """

    def __init__(self, time_sleep: int, stable_time: int = 10):
        """
        初始化阀门输入滤波

        Args:
            time_sleep: 采样间隔时间（秒）
            stable_time: 稳定时间（秒），在此时间内收集数据
        """
        if stable_time < time_sleep:
            stable_time = time_sleep

        if time_sleep == 0:
            time_sleep = 1

        # 计算历史数据长度
        his_length = int(stable_time / time_sleep)
        self.valve_his = deque(maxlen=his_length)
        self.time_sleep = time_sleep
        self.stable_time = stable_time
        self.last_output_time = time.time()
        self.last_output_value = 0.0
        self.is_ready = False  # 是否已收集足够数据

    def update(self, value: float) -> float:
        """
        更新阀门输入值

        Args:
            value: 当前阀门开度值

        Returns:
            float: 滤波后的输出值（仅在需要输出时返回平均值，否则返回None）
        """
        # 添加当前值到历史记录
        self.valve_his.append(value)

        current_time = time.time()
        time_diff = current_time - self.last_output_time

        # 检查是否到达输出时间
        if time_diff >= self.time_sleep:
            # 计算平均值作为输出
            if len(self.valve_his) > 0:
                avg_value = sum(self.valve_his) / len(self.valve_his)
                self.last_output_value = avg_value
                self.last_output_time = current_time
                self.is_ready = True
                return avg_value
            else:
                self.last_output_value = value
                self.last_output_time = current_time
                self.is_ready = True
                return value
        else:
            # 未到输出时间，返回None表示不输出
            return None

    def get_current_output(self) -> float:
        """获取当前输出值（无论是否到输出时间）"""
        if len(self.valve_his) > 0:
            return sum(self.valve_his) / len(self.valve_his)
        return self.last_output_value if self.is_ready else 0.0

    def reset(self):
        """重置滤波器"""
        self.valve_his.clear()
        self.last_output_time = time.time()
        self.is_ready = False

    def get_status(self) -> dict:
        """获取滤波器状态信息"""
        return {
            "history_size": len(self.valve_his),
            "max_history_size": self.valve_his.maxlen,
            "last_output": self.last_output_value,
            "is_ready": self.is_ready,
            "time_sleep": self.time_sleep,
            "stable_time": self.stable_time
        }

    def __str__(self):
        status = self.get_status()
        return f"ValveInput(history={status['history_size']}/{status['max_history_size']}, " \
               f"output={status['last_output']}, ready={status['is_ready']})"

class ValveInputEWMA:
    """
    指数加权移动平均阀门输入滤波类
    提供更平滑的响应和更好的实时性能
    """

    def __init__(self, time_sleep: int, stable_time: int = 10, alpha: float = None):
        """
        初始化EWMA滤波器

        Args:
            time_sleep: 采样间隔时间（秒）
            stable_time: 等效稳定时间（秒）
            alpha: 平滑因子（0-1），越小越平滑，None则自动计算
        """
        if stable_time < time_sleep:
            stable_time = time_sleep

        if time_sleep == 0:
            time_sleep = 1

        self.time_sleep = time_sleep
        self.stable_time = stable_time

        # 自动计算alpha值（基于稳定时间）
        if alpha is None:
            # alpha = 2 / (N + 1)，其中N为等效窗口大小
            n_samples = stable_time / time_sleep
            self.alpha = 2.0 / (n_samples + 1)
        else:
            self.alpha = max(0.01, min(0.99, alpha))  # 限制在合理范围内

        self.ewma_value = None
        self.last_output_time = time.time()
        self.last_output_value = 0.0
        self.is_ready = False

    def update(self, value: float) -> float | None:
        """
        更新阀门输入值（EWMA滤波）

        Args:
            value: 当前阀门开度值

        Returns:
            float: 滤波后的输出值
        """
        current_time = time.time()

        # 初始化EWMA值
        if self.ewma_value is None:
            self.ewma_value = value
            self.is_ready = True
        else:
            # 应用EWMA滤波: V_t = α * X_t + (1-α) * V_{t-1}
            self.ewma_value = self.alpha * value + (1 - self.alpha) * self.ewma_value

        # 检查是否到达输出时间
        time_diff = current_time - self.last_output_time
        if time_diff >= self.time_sleep:
            self.last_output_value = self.ewma_value
            self.last_output_time = current_time
            return self.ewma_value
        # else:
        #     return None

    def get_current_output(self) -> float:
        """获取当前EWMA输出值"""
        return self.ewma_value if self.ewma_value is not None else 0.0


    def reset(self):
        """重置滤波器"""
        self.ewma_value = None
        self.last_output_time = time.time()
        self.is_ready = False

    def get_status(self) -> dict:
        """获取滤波器状态信息"""
        return {
            "ewma_value": self.ewma_value,
            "alpha": self.alpha,
            "last_output": self.last_output_value,
            "is_ready": self.is_ready,
            "time_sleep": self.time_sleep,
            "stable_time": self.stable_time
        }

    def __str__(self):
        status = self.get_status()
        return f"ValveInputEWMA(alpha={status['alpha']:.3f}, " \
               f"output={status['ewma_value']}, ready={status['is_ready']})"



def test_S():
    import random

    TIME_SLEEP = 10

    s = S(time_sleep=TIME_SLEEP)
    s.update_set_value(set_value=40)
    s.update_dead(0.05)

    for ssv in range(20, 65):
        s.update_k(ssv=ssv)
        print(s)

    while True:
        sv = random.randint(32,58)
        s.update_k(sv)
        print(s)
        time.sleep(2)


def test_ValveInputEWMA():

    TIME_SLEEP = 10

    print("\n=== 测试EWMA滤波 ===")
    valve_ewma = ValveInputEWMA(time_sleep=2, stable_time=10)

    # 模拟波动输入
    test_values = [50, 55, 45, 60, 40, 55, 50, 48, 52, 49, 55, 52, 58, 62, 66, 67, 69, 72, 75]

    for i, val in enumerate(test_values):
        result = valve_ewma.update(val)
        if result is not None:
            print(f"第{i + 1}次输入: {val}, 输出: {result:.2f}")
        # else:
        #     print(f"第{i + 1}次输入: {val}, 不输出")
        time.sleep(0.5)  # 模拟实际时间间隔

    print(f"滤波器状态: {valve_ewma}")

    valve_filter = ValveInput(time_sleep=2, stable_time=10)
    for i, val in enumerate(test_values):
        result = valve_filter.update(val)
        if result is not None:
            print(f"第{i + 1}次输入: {val}, 输出: {result:.2f}")
        # else:
        #     print(f"第{i + 1}次输入: {val}, 不输出")
        time.sleep(0.5)  # 模拟实际时间间隔

    print(f"滤波器状态: {valve_filter}")


if __name__ == '__main__':
    test_ValveInputEWMA()



