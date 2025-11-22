# *-coding: utf-8 -*-
# Author: LANEJOU
# created: 2025/11/01

"""机组负荷变化状态监控"""


import time
from collections import deque
import pandas as pd
import re
from typing import Tuple, Optional



class Monitor:
    def __init__(self, que_length: int, ema_span=10):

        self.q = deque(maxlen=que_length)
        self.ema_values = None
        self.ema_list = None

        self.ema_span = ema_span


    def update(self, value):
        self.q.append(value)


    def get_ema(self, span=10, min_periods=1, adjust=True):
        if len(self.q) < span:
            return [0] * len(self.q)
        else:
            q_list = list(self.q)
            self.ema_values = pd.Series(q_list).ewm(
                span=span,
                min_periods=min_periods,
                adjust=adjust
            ).mean()

        self.ema_list = self.ema_values.tolist()

        return self.ema_list

    def get_list(self):
        return list(self.q)


# WuXiang 1# unit
UNIT_LOAD_VFR_BIAS = {
    "ul": [225, 230, 235, 240, 245, 250, 255, 260, 265, 270, 275, 280, 285, 290, 295, 300, 305, 315, 320, 325,
           330, 335, 340, 345, 350, 355, 360, 365, 370, 375, 380, 385, 390, 395, 400, 405, 410, 415, 420, 425, 430,
           435, 440, 445, 450, 455, 460, 465, 470, 475, 480, 485, 490, 495, 500, 505, 510, 515, 520, 525, 530, 535,
           540, 545, 550, 555, 560, 565, 570, 575, 580, 585, 590, 595, 600, 605],
    "bias_a": [-0.164408486, -0.014142836, -0.04921337, 0.243131919, 0.509560552, 0.316573069, 0.18984717, 0.605452382,
               0.336795243, 0.636213636, 0.313888017, 0.242043596, 0.177156012, 0.080545083, -0.022175329, 0.096305673,
               -0.1044884, -0.059750966, 0.08414199, -0.052223338, 0.025349154, 0.095291168, 0.084846758,
               0.046279609, 0.077287883, 0.117152781, 0.114548125, 0.098043861, 0.147328697, 0.178155405, 0.172174682,
               0.198342352, 0.204115909, 0.237523024, 0.25748263, 0.252491634, 0.262075485, 0.305063603, 0.297607185,
               0.292667792, 0.314177232, 0.341855389, 0.355226153, 0.402225737, 0.403936384, 0.403419882, 0.402405448,
               0.4310297, 0.410821128, 0.466538617, 0.457940793, 0.448238706, 0.473382372, 0.484698157, 0.499670391,
               0.488122655, 0.531374812, 0.512386055, 0.509794795, 0.530057122, 0.546056377, 0.546150231, 0.567419124,
               0.546381723, 0.507641152, 0.565217055, 0.619070883, 0.654492304, 0.645150424, 0.670133123, 0.651296515,
               0.646148127, 0.726455266, 0.747874802, 0.724768905, 0.73652116],
    "bias_b": [0.066446818, 0.332544716, -0.32293255, -0.123935675, 0.126872065, 0.084958279, 0.261151928, 0.143469584,
               -0.310401868, 0.425067908, 0.39758776, 0.452084415, 0.367419671, 0.32665946, 0.505653899, 0.221265714,
               -0.14074248, 0.071450484, 0.145903968, -0.176576011, 0.1219059, 0.219157099, 0.188238854,
               0.248478352, 0.189980281, 0.17856843, 0.239290061, 0.297655734, 0.254217593, 0.257132439, 0.306969225,
               0.215200371, 0.307644567, 0.356617173, 0.382387319, 0.363739255, 0.34019027, 0.403215965, 0.398025364,
               0.399687371, 0.413707807, 0.417163209, 0.455474445, 0.469555588, 0.465514751, 0.463329286, 0.496872108,
               0.504817153, 0.505799663, 0.512300027, 0.498323478, 0.482476828, 0.498009211, 0.540335874, 0.528421678,
               0.485819604, 0.555687689, 0.543778168, 0.551219651, 0.558038966, 0.552773207, 0.57183069, 0.597311698,
               0.598696178, 0.568512796, 0.610463376, 0.678287807, 0.684124872, 0.680771145, 0.685518212, 0.693842509,
               0.672240598, 0.744560535, 0.756382475, 0.724634921, 0.735123838]
}

class UnitLoad_Monitor2:
    def __init__(self, time_sleep: int, store_time: int = 60, interval_time: int = 5, compare_time: int = 6, ema_span=10, min_periods=1):
        """        机组负荷状态监控初始化
        :param interval_time: 比较XX时间间隔的负荷变化，单位秒
        :param compare_time: 对比XX时间内的负荷变化，单位秒

        """
        self.unit_load = None
        self.last_list_que = None
        self.first_list_que = None
        self.last = None
        self.first = None
        if store_time < 10:
            self.his_time_length = 10
        else:
            self.his_time_length = store_time

        self.time_sleep = time_sleep

        self.que_length = int(self.his_time_length / self.time_sleep)
        self.q = deque(maxlen=self.que_length)

        self.unit_load_tip = '初始化中'
        self.unit_load_state = 0

        self.ema_span = ema_span
        self.min_periods = min_periods
        self.interval_time = interval_time
        self.compare_time = compare_time

        compare_length = int(compare_time / self.time_sleep)

        # [index_end, index_mid, index_start, -1]
        self.index_start = 1 + compare_length
        self.index_mid = self.index_start + int(interval_time / self.time_sleep)
        self.index_end = self.index_mid + compare_length
        # print(index_end, index_mid, index_start, -1)

        self.has_init = False

    def init_load(self, unit_load: float):
        if not self.has_init:
            for _ in range(self.que_length):
                self.q.append(unit_load)
        else:
            self.has_init = True

    def update(self, value):
        self.q.append(value)

    def get_ema(self, que, adjust=True):
        if len(que) < self.ema_span:
            return [0] * len(que)
        else:
            q_list = list(que)
            ema_values = pd.Series(q_list).ewm(
                span=self.ema_span,
                min_periods=self.min_periods,
                adjust=adjust
            ).mean()

        ema_list = ema_values.tolist()

        return ema_list


    def _get_ema_list(self, que_list):

        ema_values = pd.Series(que_list).ewm(
            span=self.ema_span,
            min_periods=self.min_periods,
            adjust=True
        ).mean()

        ema_list = ema_values.tolist()
        return ema_list

    def update_unit_load(self, unit_load: float):
        """        更新机组负荷状态        """
        self.unit_load = unit_load
        self.q.append(unit_load)

        q_list = list(self.q)
        q_ema_list = self._get_ema_list(q_list[-self.index_end:])

        if len(q_list) >= self.ema_span:
            if len(q_list) >= self.index_end:

                self.first_list_que = q_ema_list[-self.index_start: -1]
                self.last_list_que = q_ema_list[-self.index_end: -self.index_mid]
                # print(f"q_list: {q_list}")
                # print(f"first_list: {first_list}, last_list: {last_list}")

                first_list = self._get_ema_list(self.first_list_que)
                last_list = self._get_ema_list(self.last_list_que)

                first_mean = sum(first_list) / len(first_list)
                last_mean = sum(last_list) / len(last_list)

                self.first = round(first_mean, 1)  # 前x个元素
                self.last = round(last_mean, 1)  # 间隔y个元素

                error = self.first - self.last
                # print(f"Monitor error={error}")

                if error > 3:
                    self.unit_load_state = 1
                    self.unit_load_tip = "INCREASING"

                elif error < -3:
                    self.unit_load_state = -1
                    self.unit_load_tip = "DECREASING"

                else:
                    self.unit_load_state = 0
                    self.unit_load_tip = "STABLE"

            else:
                # 数据点不足10个时的提示
                print(f"当前{self.unit_load}, 数据点数量不足，无法计算间隔{self.index_end}秒个数的平均值")
        else:
            # 数据点不足10个时的提示
            print(f"当前{self.unit_load}, 数据点数量不足，无法计算前{self.ema_span}个数的平均值")

    def __str__(self):
        fff = f"""
    CLASS [{self.__class__.__name__}] GIVE UNIT LOAD STATE: {self.unit_load_state}, TIP: {self.unit_load_tip}   WITH DETAILS INFO AS BELOW:
        CURRENT LOAD: {self.unit_load:.2f}                                              AFTER EMA AND MEAN: 
            FIRST QUE: {self.first_list_que}     FIRST: {self.first}
            LAST  QUE: {self.last_list_que}               LAST: {self.last}
    """
        return fff




class VFR_Bias2:
    def __init__(self, vfr_bias_data):

        self.DATA_TAB = vfr_bias_data
        self.vfr_bias_a = None
        self.vfr_bias_b = None

    def update_unit_load(self, unit_load: float):
        """
        更新机组负荷值并获取对应的bias_a和bias_b值

        参数:
            unit_load: 机组负荷值
        """

        self.vfr_bias_a, self.vfr_bias_b = self.get_unit_load_bias(unit_load=unit_load)


    def get_unit_load_bias(self, unit_load: float):
        """
        根据机组负荷查找对应的bias_a和bias_b值

        参数:
            unit_load: 机组负荷值

        返回:
            tuple: (bias_a, bias_b)
        """
        ul_list = self.DATA_TAB["ul"]

        # 边界检查
        if unit_load <= ul_list[0]:
            # 负荷值小于等于最小值，返回第一个值
            return self.DATA_TAB["bias_a"][0], self.DATA_TAB["bias_b"][0]

        if unit_load >= ul_list[-1]:
            # 负荷值大于等于最大值，返回最后一个值
            return self.DATA_TAB["bias_a"][-1], self.DATA_TAB["bias_b"][-1]

        # 查找第一个大于目标负荷值的索引
        i = 0
        while i < len(ul_list) and unit_load > ul_list[i]:
            i += 1

        # 如果i=0，说明unit_load <= ul_list[0]，但这种情况已经被边界检查处理了
        # 如果i等于数组长度，说明unit_load > ul_list[-1]，但这种情况也被边界检查处理了

        # 现在i指向第一个大于unit_load的值
        # 我们需要返回i-1位置的值，因为ul_list是递增的
        if i > 0:
            return self.DATA_TAB["bias_a"][i - 1], self.DATA_TAB["bias_b"][i - 1]
        else:
            # 这种情况理论上不会发生，但为了安全
            return self.DATA_TAB["bias_a"][-1], self.DATA_TAB["bias_b"][-1]


class VFR_Bias:
    def __init__(self, data_file: str):
        """
        初始化VFR_Bias2类，预处理Excel数据以提高查询性能

        参数:
            data_file: Excel文件路径
        """
        excel_path = data_file
        self.df = pd.read_excel(excel_path, sheet_name="TAB")

        # 确保列名标准化（去除空格、大写转换等）
        self.df.columns = self.df.columns.str.strip().str.upper()

        # 验证必要的列是否存在
        required_columns = ['UNITLOAD', 'K1', 'K2']
        for col in required_columns:
            if col not in self.df.columns:
                raise ValueError(f"Excel文件缺少必要的列: {col}")

        # 预处理：提取所有区间的上下界，避免每次查询时重复解析
        self._preprocess_intervals()

        # 缓存边界值，避免重复计算
        if self.intervals:
            self._min_bound = self.intervals[0][0]
            self._max_bound = self.intervals[-1][1]
            # 缓存最后一行的K1、K2值作为默认值
            self._default_k1 = float(self.df['K1'].iloc[-1])
            self._default_k2 = float(self.df['K2'].iloc[-1])
            self._default_col_index = len(self.intervals)
        else:
            # 如果没有数据，设置默认值
            self._min_bound = 0
            self._max_bound = 1000
            self._default_k1 = 0.0
            self._default_k2 = 0.0
            self._default_col_index = 1

    def _preprocess_intervals(self):
        """预处理所有区间数据，提高查询性能"""
        self.intervals = []
        unitload_col = self.df['UNITLOAD']  # 使用明确的列名

        for i in range(len(unitload_col)):
            unitload_str = str(unitload_col.iloc[i])

            # 支持多种区间格式
            patterns = [
                r'\((\d+),\s*(\d+)\)',  # (200, 220)
                r'\[(\d+),\s*(\d+)\]',  # [200, 220]
                r'(\d+)\s*-\s*(\d+)',  # 200-220
                r'(\d+)\s*~\s*(\d+)',  # 200~220
            ]

            for pattern in patterns:
                match = re.search(pattern, unitload_str)
                if match:
                    try:
                        lower_bound = float(match.group(1))
                        upper_bound = float(match.group(2))
                        self.intervals.append((lower_bound, upper_bound, i))
                        break
                    except ValueError:
                        continue

    def get_vfr_bias(self, unit_load: float) -> Tuple[int, float, float]:
        """
        根据机组负荷获取对应的K1、K2值（确保永远返回有效值）

        参数:
            unit_load: 机组负荷值

        返回:
            tuple: (列号, K1值, K2值)
        """
        try:
            # 如果没有区间数据，返回默认值
            if not self.intervals:
                return self._default_col_index, self._default_k1, self._default_k2

            # 检查是否小于最小值
            if unit_load < self._min_bound:
                col_index = 1
                k1_value = float(self.df['K1'].iloc[0])
                k2_value = float(self.df['K2'].iloc[0])
                return col_index, k1_value, k2_value

            # 检查是否大于等于最大值
            if unit_load >= self._max_bound:
                return self._default_col_index, self._default_k1, self._default_k2

            # 查找区间
            col_index = self._find_interval_binary(unit_load)
            if col_index is None:
                col_index = self._find_interval_linear(unit_load)

            # 如果还是没找到，返回默认值
            if col_index is None:
                return self._default_col_index, self._default_k1, self._default_k2

            # 获取对应的K1、K2值
            try:
                k1_value = float(self.df['K1'].iloc[col_index - 1])
                k2_value = float(self.df['K2'].iloc[col_index - 1])
            except (ValueError, IndexError):
                k1_value = self._default_k1
                k2_value = self._default_k2

            return col_index, k1_value, k2_value

        except Exception as e:
            # 任何异常都返回默认值，确保系统稳定运行
            print(f"查询VFR bias时出错: {e}，使用默认值")
            return self._default_col_index, self._default_k1, self._default_k2

    def _find_interval_binary(self, unit_load: float) -> int:
        """使用二分查找优化区间查找"""
        if not self.intervals:
            return self._default_col_index

        left, right = 0, len(self.intervals) - 1

        while left <= right:
            mid = (left + right) // 2
            lower_bound, upper_bound, original_index = self.intervals[mid]

            if lower_bound <= unit_load < upper_bound:
                return original_index + 1  # +1是因为第一列是UNITLOAD

            if unit_load < lower_bound:
                right = mid - 1
            else:  # unit_load >= upper_bound
                left = mid + 1

        return self._default_col_index

    def _find_interval_linear(self, unit_load: float) -> int:
        """线性查找区间"""
        for lower_bound, upper_bound, original_index in self.intervals:
            if lower_bound <= unit_load < upper_bound:
                return original_index + 1
        return self._default_col_index

    def get_vfr_bias_fast(self, unit_load: float) -> Tuple[float, float]:
        """
        快速版本：只返回K1、K2值，不返回列号（最高频使用）

        参数:
            unit_load: 机组负荷值

        返回:
            tuple: (K1值, K2值)
        """
        _, k1, k2 = self.get_vfr_bias(unit_load)
        return k1, k2

    def get_vfr_bias_safe(self, unit_load: float, default_k1: float = None, default_k2: float = None) -> Tuple[
        float, float]:
        """
        安全版本：可以指定默认值

        参数:
            unit_load: 机组负荷值
            default_k1: 自定义默认K1值
            default_k2: 自定义默认K2值

        返回:
            tuple: (K1值, K2值)
        """
        try:
            _, k1, k2 = self.get_vfr_bias(unit_load)
            if default_k1 is not None:
                k1 = default_k1
            if default_k2 is not None:
                k2 = default_k2
            return k1, k2
        except Exception:
            k1 = default_k1 if default_k1 is not None else self._default_k1
            k2 = default_k2 if default_k2 is not None else self._default_k2
            return k1, k2

    def get_all_intervals(self) -> list:
        """获取所有区间信息（用于调试）"""
        return [(lower, upper, idx) for lower, upper, idx in self.intervals] if self.intervals else []

    def __str__(self):
        """获取边界信息（用于调试）"""
        fff = f"""
        CLASS {self.__class__.__name__} GIVE min_bound={self._min_bound} , max_bound={self._max_bound}), default_k1: {self._default_k1}, default_k2: {self._default_k2}
"""
        return fff



class UnitLoad_Monitor:
    def __init__(self, store_time: int = 600, interval_time: int = 5, compare_time: int = 6, ema_span=10, min_periods=1):
        """        机组负荷状态监控初始化
        :param interval_time: 比较XX时间间隔的负荷变化，单位秒
        :param compare_time: 对比XX时间内的负荷变化，单位秒

        """

        self.que_length = None
        self.index_end = None
        self.index_mid = None
        self.index_start = None
        self.unit_load = None
        self.last_list_que = None
        self.first_list_que = None
        self.last = None
        self.first = None
        self.has_init = False
        self.has_time_changed = False
        self.unit_load_tip = '初始化中'
        self.unit_load_state = 0
        self.time_sleep = 2


        self.ema_span = ema_span
        self.min_periods = min_periods
        self.interval_time = interval_time
        self.compare_time = compare_time

        self.q = deque(maxlen=store_time)

        self.reinit(time_sleep=self.time_sleep)

    def reinit(self, time_sleep):
        # [index_end, index_mid, index_start, -1]
        compare_length = int(self.compare_time / time_sleep)
        interval_length = int(self.interval_time / time_sleep)

        self.index_start = 1 + compare_length
        self.index_mid = self.index_start + interval_length
        self.index_end = self.index_mid + compare_length
        self.que_length = self.index_end + 1

        self.time_sleep = time_sleep

    def init_load(self, unit_load: float):
        for _ in range(self.que_length):
            self.q.append(unit_load)

        self.has_init = True

        self.reinit(time_sleep=self.time_sleep)


    def time_sleep_changed(self, time_sleep_new):

        if time_sleep_new != self.time_sleep:
            # 变化了
            self.time_sleep = time_sleep_new
            self.has_time_changed = True
            return True
        else:
            return False


    def update(self, value):
        self.q.append(value)


    def get_ema(self, que, adjust=True):
        if len(que) < self.ema_span:
            return [0] * len(que)
        else:
            q_list = list(que)
            ema_values = pd.Series(q_list).ewm(
                span=self.ema_span,
                min_periods=self.min_periods,
                adjust=adjust
            ).mean()

        ema_list = ema_values.tolist()

        return ema_list


    def _get_ema_list(self, que_list):

        ema_values = pd.Series(que_list).ewm(
            span=self.ema_span,
            min_periods=self.min_periods,
            adjust=True
        ).mean()

        ema_list = ema_values.tolist()
        return ema_list


    def _check_unit_load_error(self, unit_load: float):
        """        使用连续机组负荷变化偏差，判断机组负荷状态         """
        self.q.append(unit_load)

        q_list = list(self.q)
        q_ema_list = self._get_ema_list(q_list[-self.index_end:])

        self.first_list_que = q_ema_list[-self.index_start: -1]
        self.last_list_que = q_ema_list[-self.index_end: -self.index_mid]
        # print(f"q_list: {q_list}")
        # print(f"first_list: {first_list}, last_list: {last_list}")

        first_list = self._get_ema_list(self.first_list_que)
        last_list = self._get_ema_list(self.last_list_que)

        first_mean = sum(first_list) / len(first_list)
        last_mean = sum(last_list) / len(last_list)

        self.first = round(first_mean, 1)  # 前x个元素
        self.last = round(last_mean, 1)  # 间隔y个元素

        error = self.first - self.last

        return error


    def update_unit_load(self, unit_load: float):
        """        更新机组负荷状态        """

        self.unit_load = unit_load
        if not self.has_init:
            self.init_load(unit_load=unit_load)

        error = self._check_unit_load_error(unit_load=unit_load)

        # print(f"Monitor error={error}")

        """    负荷变化超过3时，判断为负荷增加        负荷变化小于-3时，判断为负荷减少    """
        if error > 3:
            self.unit_load_state = 1
            self.unit_load_tip = "INCREASING"
            time_sleep_new = 2

        elif error < -3:
            self.unit_load_state = -1
            self.unit_load_tip = "DECREASING"
            time_sleep_new = 2

        else:
            self.unit_load_state = 0
            self.unit_load_tip = "STABLE"
            time_sleep_new = 2


        self.time_sleep_changed(time_sleep_new=time_sleep_new)
        if self.has_time_changed:
            self.reinit(time_sleep=time_sleep_new)


    def __str__(self):
        fff = f"""
    CLASS [{self.__class__.__name__}] GIVE: UNIT LOAD STATE: {self.unit_load_state}, TIP: {self.unit_load_tip}, TIME_SLEEP: {self.time_sleep}   WITH DETAILS INFO AS BELOW:
        CURRENT LOAD: {self.unit_load:.2f}                                              AFTER EMA AND MEAN: 
            FIRST QUE: {self.first_list_que}     FIRST: {self.first}
            LAST  QUE: {self.last_list_que}               LAST: {self.last}
    """
        return fff


class SetNOxOut:
    def __init__(self, interval_sec_scr_stack=240):
        self.NOx_set_stack = 45
        self.O2_stack = 5
        self.O2_SCR = deque(maxlen=500)
        self.O2_SCR_last = 0
        self.NO2_set_scr = 35

        # SCR和stack之间的时间间隔，单位秒
        self.interval_time = interval_sec_scr_stack

    @staticmethod
    def ConvertNOx(NOx_stack: float, O2_stack: float, O2_SCR: float):
        """根据stack处O2浓度和SCR处O2浓度，把stack的NOx设定值折算到SCR出口的设定值"""
        # zheO2qian = (21 - O2_stack) / 15 * NOx_stack
        # zheO2hou = 15 / (21 - O2_SCR) * zheO2qian

        return (21 - O2_stack) / (21 - O2_SCR) * NOx_stack

    def TrackO2(self, O2_SCR: float, O2_stack: float):
        """跟踪O2_SCR的变化，反映到O2_stack"""
        if self.O2_SCR_last == 0:
            self.O2_SCR_last = O2_SCR
        delt = O2_SCR - self.O2_SCR_last
        self.O2_SCR_last = O2_SCR

        new_O2_stack = O2_stack + delt
        return max(1.0, min(21.0, new_O2_stack))  # 假设O2浓度在1%到21%之间合理

    def set_NOx_out(self, NOx_set_stack: float):
        """设置stack的NOx设定值"""
        self.NOx_set_stack = NOx_set_stack

    def reset_O2_SCR(self):
        """重置O2_SCR"""
        self.O2_SCR.clear()
        self.O2_SCR_last = 0

    def update(self, O2_SCR: float, O2_stack: float):
        """更新O2_stack和NO2_set_scr"""
        # new_O2_stack = self.TrackO2(O2_SCR=O2_SCR, O2_stack=O2_stack)
        self.NO2_set_scr = self.ConvertNOx(NOx_stack=self.NOx_set_stack, O2_stack=O2_stack, O2_SCR=O2_SCR)
        return self.NO2_set_scr




def example_usage():
    # 创建实例（初始化时预处理数据）
    vfr_bias = VFR_Bias("vfr_bias_data_tab.xlsx")
    print(vfr_bias.df)
    # 高频使用：快速获取K1、K2值
    unit_load = 222
    k1, k2 = vfr_bias.get_vfr_bias_fast(unit_load)

    print(f"K1: {k1}, K2: {k2}")


def test_que():

    q = deque(maxlen=5)
    for _ in range(16):
        q.append(4)
    que_list = list(q)
    ema_values = pd.Series(que_list).ewm(
        span=10,
        min_periods=1,
        adjust=True
    ).mean()

    ema_list = ema_values.tolist()
    return ema_list


def test_m2():
    monitor = UnitLoad_Monitor2(time_sleep=2, store_time=60, interval_time=5, compare_time=8, ema_span=15, min_periods=1)
    UL = pd.read_csv('../unit_load.csv')
    ul = UL["UNITLOAD"].tolist()

    for i in ul:
        monitor.update_unit_load(unit_load=round(i, 1))
        print(monitor)


def test_m():

    monitor = UnitLoad_Monitor(store_time=600, interval_time=5, compare_time=8, ema_span=15)
    UL = pd.read_csv('../unit_load.csv')
    ul = UL["UNITLOAD"].tolist()

    for i in ul:
        monitor.update_unit_load(unit_load=round(i, 1))
        print(monitor)


def test_zheyang():
    set_nox_out = SetNOxOut()
    O2_stack = [6.2, 5.6, 7.8, 7.6, 9.2]
    O2_stack = [5] * 6
    O2_SCR = [3,4,5,6,7,8]
    set_nox_out.set_NOx_out(NOx_set_stack=45)
    for i in range(len(O2_stack)):
        NO2_set_scr = set_nox_out.update(O2_SCR=O2_SCR[i], O2_stack=O2_stack[i])
        print(NO2_set_scr)
    print('-----------------')
    set_nox_out.reset_O2_SCR()
    O2_stack = [3, 5,6,7,8,9,10]
    O2_SCR = [3] * 7
    set_nox_out.set_NOx_out(NOx_set_stack=45)
    for i in range(len(O2_stack)):
        NO2_set_scr = set_nox_out.update(O2_SCR=O2_SCR[i], O2_stack=O2_stack[i])
        print(NO2_set_scr)


if __name__ == "__main__":

    # test_m()
    # 使用示例


    test_zheyang()




