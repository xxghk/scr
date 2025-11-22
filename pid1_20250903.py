
class PID:
    def __init__(self, PT, CP, TI, TD, OT, OB):
        """
        初始化PID控制器
        参数:
        PT: 比例带 (%)，如 50 表示 50%
        CP: 采样周期 (秒)，如 1.0 秒
        TI: 积分时间常数 (秒)
        TD: 微分时间常数 (秒)
        PU, PD: 过程输入量程上限、下限（如温度 0~100℃）
        MU, MD: 输出量程上限、下限（脱硝效率 0~100%）
        """
        self.PT = PT
        self.CP = CP
        self.TI = TI
        self.TD = TD
        self.min = OB
        self.max = OT

        self.kp = 100.0 / PT  # 比例增益

        self.last_error = 0.0
        self.last_delta_error = 0.0
        self.last_output = 0.0


    def calculate(self, setPoint, pv):
        # 其中 pv:process value 即过程值，
        error = setPoint - pv    # 误差
        delta_error = error - self.last_error
        delta2_error = delta_error - self.last_delta_error

        delta_AV = self.kp * (
                delta_error +
                (self.CP / self.TI) * error +
                (self.TD / self.CP) * delta2_error
        )
        output = self.last_output + delta_AV
        output = max(self.min, min(self.max, output))  # 输出做限幅±0.5（根据现场调整） 主调反作用
        # output =
        self.last_error = error
        self.last_delta_error = delta_error
        self.last_output = output

        return output

    def reset(self):
        self.last_error = 0.0
        self.last_delta_error = 0.0
        self.last_output = 0.0


