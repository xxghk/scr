# 阀门类


import yaml
import os
import math
from Get_data_Logic import Get_val, Post_val
import datetime
from collections import deque

from supply_ratio import S  # BCZ 补偿值
from pid1_20250903 import PID
from SCR_AICS_Monitor import UnitLoad_Monitor, SetNOxOut



class ValveTotal(object):
    def __init__(self, dictname: str, aics='AICS_config.yaml', pid_params=None):
        # with open('AICS_config.yaml', 'r', encoding='utf-8') as file:
        #     self.config_data = yaml.safe_load(file)
        self.G_value = None
        self.valve_id = dictname  # 阀门编号
        # self.str1 = self.config_data['self.valve_id']['GetVals']['set_opening'][0]['name']  # 对应阀门开度控制量，点位对应的值是PID算出来的
        self.str1 = None  # 对应阀门开度控制量
        self.str2 = None  # 对应阀门开度反馈量
        self.str3 = None  # 对应阀门故障代码
        self.str4 = None  # 对应出口烟气浓度，此处表示仪表读数，定义为阀门的属性,此处取的是折氧值，数据库中已进行计算
        self.str5 = None  # 对应阀门的氧含量仪表点位
        self.str6 = None  # 阀门故障复位点位，页面点击复位，点位的值置为1/  也表示阀是否可用，1表示可用，0表示不可用
        self.str7 = None  # 对应阀门的NOX入口折氧浓度
        # self.str5 = None
        self.e0 = None  # 对应PLC回传的阀门故障点位
        self.e1 = None  # 对应阀门故障报警
        self.e2 = None  # 对应3次不变化故障报警
        self.e3 = None  # 输出/反馈开度差值>1%故障报警
        self.e4 = None  # 输出开度<=50%故障报警
        self.e5 = None  # 对应氧含量>8%故障报警

        self.aics = aics

        self.p_min = None  # 仪表量程下限
        self.p_max = None  # 仪表量程上限
        self.v_min = None  # 阀门量程下限
        self.v_max = None  # 阀门量程上限
        self.adjust_accuracy = None
        self.setvalue_save = None  # 上一次阀门计算的设定值，用于比较阀门开度
        self.bias = None  # 阀门设定值与实际执行值的偏差值，一般设定为1%,配置文件里添加偏差设定值
        self.alpha = None  # 阀门开度的调整比例，对应数据库的点位值

        self.current_opening = None  # 当前开度
        self.failure_code = 0  # 故障代码
        self.last_nox_values_1 = []  # 用于存储最近的NOx值以检查是否变化
        self.last_nox_values_2 = []  # 用于存储最近的NOx值以检查是否变化

        # self.pid_controller = None
        self.NSR = None
        self.outputlimit = None  # 主调输出限幅
        self.a_part_out_nox_mean = None  # A分区出口氮氧化物折氧后均值
        self.b_part_out_nox_mean = None  # B分区出口氮氧化物折氧后均值
        self.a_part_in_nox_mean = None  # A分区入口氮氧化物折氧后均值
        self.b_part_in_nox_mean = None  # B分区入口氮氧化物折氧后均值

        self.Q = None
        self.dt = None
        self.Kp = None  # PID的参数
        self.Kd = None
        self.Ki = None
        self.valve_con_error = None
        self.k = 1  # 理论喷氨量的调整系数
        self.k_unit = 1  # 烟气量和负荷的调整系数

        self.setNOxOut = SetNOxOut(interval_sec_scr_stack=240)

        self.unitload_monitor = UnitLoad_Monitor(
            store_time=600,
            interval_time=5,
            compare_time=8,
            ema_span=15,
            min_periods=1)


        self.controller = PID(200, 1, 80, 0, 5, -5)    # 20251030 initial PID as one instance
        # self.G = PID(100, TIME_SLEEP, 20, 5, 0.25, -0.25)    # 20251030 initial PID as one instance

        # 比例带PT保持200：维持较低的比例增益，保证系统稳定性
        # 积分时间TI增加到120秒：大幅减弱积分作用，避免积分饱和导致的长时间震荡
        # 微分时间TD增加到8秒：增强微分作用，提高系统对误差变化的敏感度，加快响应速度
        # 20251105    PID(200, TIME_SLEEP, 40, 2, 0.25, -0.25)  -> PID(200, TIME_SLEEP, 120, 8, 0.25, -0.25)
        # 20251121 PID(210, TIME_SLEEP, 170,4, 0.3, -0.3)
        self.G = PID(
            PT=210,
            CP=self.unitload_monitor.time_sleep,
            TI=170,
            TD=4,
            OT=0.325, OB=-0.325)       # 20251030 initial PID as one instance


        self.BCZ = S(
            time_sleep=self.unitload_monitor.time_sleep,
            ctrl_type="HARD")



        self._read_Pars()


    def _read_Pars(self, cfg="AICS_config.yaml"):
        xx = os.path.exists(cfg)
        if not xx:
            raise ValueError('cfg is not exists.')
        f = open(cfg, 'r', encoding='utf-8')
        f_str = f.read()
        z = yaml.safe_load(f_str)
        f.close()
        y = z.get(self.valve_id, "Default Value")
        self.alpha = z.get('alpha')
        self.adjust_accuracy = z.get('adjust_accuracy')
        self.outputlimit = z.get('outputLimit')
        self.set_nox_out_a = z.get('set_nox_out_a')   # A区出口NOx设定值
        self.set_nox_out_b = z.get('set_nox_out_b')   # B区出口NOx设定值
        self.NSR = z.get('NSR')
        self.bias = z.get('bias')
        self.unit_load = z['Boiler']['GetVals']['UnitLoad']
        self.a_part_out_nox_mean = z.get('a_part_out_nox_mean')  # A分区出口氮氧化物折氧后均值
        self.b_part_out_nox_mean = z.get('b_part_out_nox_mean')  # B分区出口氮氧化物折氧后均值
        self.a_part_in_nox_mean = z.get('a_part_in_nox_mean')  # A分区入口氮氧化物折氧后均值
        self.b_part_in_nox_mean = z.get('b_part_in_nox_mean')  # B分区入口氮氧化物折氧后均值

        self.Q = y['Q']
        # self.Q_b = None

        self.p_max = y.get('p_max')
        self.p_min = y.get('p_min')
        self.v_max = y.get('v_max')
        self.v_min = y.get('v_min')
        self.str6 = y.get('Enable')  # 获取阀门状态，是否可用,还是建议加个点位，复位后置为1
        self.dt = y.get('dt')
        self.Kp = y.get('Kp')  # PID的参数
        self.Kd = y.get('Kd')
        self.Ki = y.get('Ki')
        self.valve_con_error = y.get('valve_con_error')
        self.nh3_th = y.get('nh3_th')

        w = y.get('GetVals')
        self.str1 = w['set_opening']['name']
        self.str11 = w['set_opening1']['name']
        self.str2 = w['get_opening']['name']
        self.str4_1 = w['nox_in1']['name']  # 入口1nox浓度
        self.str4_2 = w['nox_in2']['name']  # # 入口2nox浓度
        self.str5_1 = w['o2_in1']['name']  # 入口1o2浓度
        self.str5_2 = w['o2_in2']['name']  # 入口2o2浓度

        error = y.get('Errors')
        self.e0 = error.get('e0')
        self.e1 = error.get('e1')
        self.e2_1 = error.get('e2_1')
        self.e2_2 = error.get('e2_2')
        self.e3 = error.get('e3')
        self.e4 = error.get('e4')
        self.e5_1 = error.get('e5_1')
        self.e5_2 = error.get('e5_2')

        self.unitload_monitor.init_load(unit_load=Get_val(self.unit_load))


    def ond_in(self):  # 入口氧折算
        o2_correction = (Get_val(self.str5_1) + Get_val(self.str5_2))/2
        if o2_correction > 6:
            o2_correction = 6
        return o2_correction


    def update_load_analysis(self, unitload):

        self.unitload_monitor.update_unit_load(unitload)
        print(self.valve_id, self.unitload_monitor)
        eu_lo = 1.8
        eu_hi = 1.0
        pv_raw_lo = 200
        pv_raw_hi = 585

        if self.unitload_monitor.unit_load_state == -1:
            # self.k_unit = 1.3  # 降负荷阶段，比例系数设为1.2
            self.k_unit = eu_lo + (unitload - pv_raw_lo) * (eu_hi - eu_lo) / (pv_raw_hi - pv_raw_lo)
        else:
            self.k_unit = 1.0  # 正常阶段，比例系数恢复为1.0

        return self.k_unit



    def nh3_su(self):
        if 'a' in self.valve_id or 'A' in self.valve_id:
            return Get_val('BY211008') * 0.285    # 氨流量实际值,供氨量的单位是kg/h A24FT02A
        else:
            return Get_val('BY213801') * 0.285    # T_10QCB20TNBF001  A24FT02B

    def partition(self, a_out_set, b_out_set):   # 总阀控制需要设定值
        # value_to_avg2 = out_list  # 取到b1-7的所有值
        # out_no_mean = np.mean(value_to_avg2)  # 出口均值
        # H = self.out_limiting()
        # K = 17 / 46 * 10 ** -6 * self.NSR
        # I = K *
        if 'a' in self.valve_id or 'A' in self.valve_id:
            out_no_mean = a_out_set
            NOX_SD = Get_val(self.set_nox_out_a)   # NOX_SD为设定值`
        else:
            # y = Get_val(self.b_part_in_nox_mean)
            out_no_mean = b_out_set
            NOX_SD = Get_val(self.set_nox_out_b)  # NOX_SD为设定值`

        valve_ins = self.nh3_su()
        # valve_ins = Get_val('Amine flow')   # 此处应为喷氨流量需要对应的数据库点位号，氨流量实际值
        valve_kaidu = self.get_opening()
        # NOX_ZPK_PJ = Get_val('ZPKNOXJZ_10')  # 总排口测量值
        current_time = datetime.datetime.now()
        # NOX_SD = Get_val(self.set_nox_out_a)
        NOX_ZPK_SH = Get_val('ZPK_NOX_SHZ')   # 瞬时值

        self.BCZ.update_set_value(set_value=NOX_SD)
        self.BCZ.update_dead(0.05)
        self.k = self.BCZ.update_k(ssv=NOX_ZPK_SH)

        print(self.valve_id, self.BCZ)

        out_no_mean = out_no_mean * self.k
        Post_val(self.nh3_th, out_no_mean)  # 小于50不调整，out_no_mean为理论喷氨量计算值，L1和L2
        '''
        if NOX_ZPK_PJ < NOX_SD:
            Post_val(self.nh3_th, out_no_mean)   # 小于50不调整，out_no_mean为理论喷氨量计算值，L1和L2
        elif 30 < current_time.minute < 55:
            out_no_mean_correction = out_no_mean + (NOX_ZPK_PJ - NOX_SD) / NOX_SD * out_no_mean * 1.2  # 超过50以后按照比例增加，44是总排口的设定值
            Post_val(self.nh3_th, out_no_mean_correction)   # out_no_mean_correction为理论喷氨量的校正值
        else:
            out_no_mean_correction = out_no_mean  # 超过50以后按照比例增加，44是总排口的设定值
            Post_val(self.nh3_th, out_no_mean_correction)
        '''
        error = out_no_mean - valve_ins  # 设定值与实际值的偏差
        # print('-----e--------error:', error)

        # print(self.nh3_th, out_no_mean_correction)
        # name = int(list('name')[1])  # 把b1后面的1取出来
        if abs(error) > self.adjust_accuracy:
            # controller = PID(Get_val(self.dt), self.p_max, self.p_min,
            # Get_val(self.Kp), Get_val(self.Kd), Get_val(self.Ki))
            # controller = PID(200, 1, 80, 0, 5, -5)  # 将PID实例化  20250422，主要是因为PID的几个参数都没有使用，参考dcs的值，固定下来
            # inc = controller.calculate(out_no_mean, valve_ins)

            inc = self.controller.calculate(out_no_mean, valve_ins)
            Post_val(self.valve_con_error, inc)
            # print('----------inc:', inc)
            # B1_re =   # B1阀门反馈值
            # print(f'{name}阀门当前开度{valve_failure}')
            if abs(inc / (100 - 0) * self.alpha * 100) < 1:  # 通过仪表读数计算出阀门变化量，然后计算阀门的控制量
                controller_re = valve_kaidu
            else:
                controller_re = math.ceil(
                    inc / (100 - 0) * self.alpha * 100) + valve_kaidu  # A1电动阀反馈值, 其中100-0是出口的量程差，max-min
                # print('controller_re:', controller_re)
            # if controller_re < 0:
            #     controller_re = 0
            return controller_re
        return valve_kaidu


    def out_limiting(self, A_out_avg, A_in_avg, B_out_avg, B_in_avg):
        """
        如果从PID得出的结果在范围内则添加上进行调节，如果从PID得出的结果不在范围内则不动
        :param F:PV实际效率
        :param G:从PID1获取得到的数据
        :param a:自定义参数，eg输出做限幅±0.5（根据现场调整）
        :return:
        """

        try:
            if 'a' in self.valve_id or 'A' in self.valve_id:
                x_in = A_in_avg
                # x_out = Get_val(self.set_nox_out_a)  # 烟气出s口设定值
                # todo 20251120 add function: stack --> SCR O2 NOx
                self.setNOxOut.set_NOx_out(NOx_set_stack=Get_val(self.set_nox_out_a))
                x_out = self.setNOxOut.update(O2_stack=Get_val('T_A81ACQ01ACQAA2'), O2_SCR=self.ond_in())
            else:
                x_in = B_in_avg
                # x_out = Get_val(self.set_nox_out_b)  # 烟气出口设定值
                # todo 20251120 add function: stack --> SCR O2 NOx
                self.setNOxOut.set_NOx_out(NOx_set_stack=Get_val(self.set_nox_out_b))
                x_out = self.setNOxOut.update(O2_stack=Get_val('T_A81ACQ01ACQAA2'), O2_SCR=self.ond_in())
            # x = Get_val(self.str4)  # 仪表出口烟气折氧浓度，按照公式看应该为入口的均值123580


            # 检查分母x是否为0
            if x_in == 0:
                raise ValueError("分母不能为0，无法计算理论效率E")
            E = (x_in - x_out) / x_in  # 理论效率
            if 'a' in self.valve_id or 'A' in self.valve_id:
                y = A_in_avg
                y1 = A_out_avg
            else:
                y = B_in_avg
                y1 = B_out_avg

            # todo 20251120 add print: NOx at scr inlet / outlet
            print(f"SCR [{self.valve_id}] NOx inlet [{x_in:.1f}] Setting [{x_out:.2f}] outlet [{y1:.2f}]")
            # 检查分母是否为0
            if y == 0:
                raise ValueError("分母不能为0，无法计算实际效率F")
            F = (y - y1) / y
            # print(Get_val(self.dt))
            # print(self.v_max)
            # print(self.v_min)
            # self.G = PID(100, TIME_SLEEP, 20, 5, 0.25, -0.25)
            self.G_value = self.G.calculate(E, F)
            print(f"SCR [{self.valve_id}] 入口NOx实际值: {x_in:.1f}, 出口NOx设定值: {x_out:.1f}, 出口NOx实际值: {y1:1f}, 效率设定理论{E * 100:.2f}% 效率{F * 100:.2f}% HARD偏差{(E - F) * 100:.2f}% PID偏差{self.G_value * 100:.2f}%")

            # print('self.valve_id, G_value', self.valve_id, self.G_value)
            if -self.outputlimit <= self.G_value < self.outputlimit:
                return F + self.G_value
            else:
                return F
        except ZeroDivisionError as e:
            # 这里可以记录错误信息，或者抛出一个自定义的异常等
            print(f"发生除0错误: {e}")
            return 0.97  # 实际效率大概为95
        except Exception as e:
            # 处理其他可能的异常
            print(f"发生异常: {e}")
            return 0.97  # 实际效率大概为95

    def get_opening(self):  # str是数据库中的点位值
        """获取阀门开度"""
        # self.str = str
        if self.str6:  # 先判断阀门故障复位点位值是否为0，为0表示复位，可以使用，为1表示故障，不取数
            return Get_val(self.str2)
        else:
            print('阀门未复位')

    def get_instrument(self):
        """获取仪表读数,NO化物浓度"""
        return Get_val(self.str4_1), Get_val(self.str4_2)

    def set_opening(self, a_out_set, b_out_set):
        """设置阀门开度"""
        if self.check_alarms():  # 后续应该增加其他故障判断
            print(f"阀门 {self.valve_id} 故障，无法操作！")
            return
        else:
            setvalue = self.partition(a_out_set, b_out_set)  # 调用PID的计算结果，后面改
            # print(f"阀门 {self.valve_id} 开度的设定值 {setvalue}.")
            # Post_val(self.str1, setvalue)   # 测试阶段，先不往阀门里写数据
            # Post_val(self.str11, setvalue)   # 测试阶段，先不往阀门里写数据
            self.setvalue_save = setvalue

    def is_failed(self):
        """检查阀门本身是否故障，该故障代码由PLC传给数据库，再从数据库中读取"""
        # if Get_val(self.e0) == '6XXXX':
        #     Post_val(self.e1, 1)
        #     print(f"阀门 {self.valve_id} 故障报警!")
        #     # trigger_vavle_failure_alarm()
        #     self.failure_code = 1
            # return self.failure_code
        pass


    def is_nox_unchanged(self):
        """检查NOx值是否长时间未变化"""
        nox_in1, nox_in2 = self.get_instrument()
        self.last_nox_values_1.append(nox_in1)
        self.last_nox_values_2.append(nox_in2)
        if len(self.last_nox_values_1) > 3:
            self.last_nox_values_1.pop(0)  # 移除最旧的值
        if len(self.last_nox_values_1) == 1:  # di yi ci yun xing
            pass
        elif len(set(self.last_nox_values_1)) == 1:
            Post_val(self.e2_1, 1)
            print(f"阀门 {self.valve_id} NOx未变化报警!")
            self.failure_code = 2
        else:
            Post_val(self.e2_1, 0)
        if len(self.last_nox_values_2) > 3:
            self.last_nox_values_2.pop(0)  # 移除最旧的值
        if len(self.last_nox_values_1) == 1:  # di yi ci yun xing
            pass
        elif len(set(self.last_nox_values_2)) == 1:
            Post_val(self.e2_2, 1)
            print(f"阀门 {self.valve_id} NOx未变化报警!")
            # self.failure_code = 2
        else:
            Post_val(self.e2_2, 0)

    def is_output_deviation(self):
        """检查输出偏差是否过大"""
        x = self.get_opening()
        self.setvalue_save = x  # 先不判断这个了
        if (self.setvalue_save - x) > self.bias:
            print(f"阀门 {self.valve_id} 输出偏差报警!")
            Post_val(self.e3, 1)
            self.failure_code = 3
        else:
            Post_val(self.e3, 0)

            # return self.failure_code
    def opening_too_small(self):
        """检查阀门开度是否过小"""
        x = self.get_opening()
        if x <= 5:
            print(f"阀门 {self.valve_id} 开度过小报警!")
            Post_val(self.e4, 1)
            self.failure_code = 4
        else:
            Post_val(self.e4, 0)

    def is_oxygen_content_high(self):
        """检查氧含量是否过高"""
        x1, x2 = Get_val(self.str5_1), Get_val(self.str5_2)
        if x1 > 8:
            print(f"{self.valve_id} 氧含量过高报警!")
            Post_val(self.e5_1, 1)
            self.failure_code = 5
        else:
            Post_val(self.e5_1, 0)
        if x2 > 8:
            print(f"{self.valve_id} 氧含量过高报警!")
            Post_val(self.e5_2, 1)
            self.failure_code = 5
        else:
            Post_val(self.e5_2, 0)

    # def clear_failure(self):
    #     """清除阀门故障状态"""
    #     if Get_val('self.str6') == 1:  # 阀门故障复位
    #         self.failure_code = None
    # def out_mean(self):  # 首先检查仪表是不是坏了，如果坏了，就把仪表值去掉，重新计算均值
    #     if Get_val(self.e2):
    #
    def alarms_reset(self):
        Post_val(self.e0, 0)
        Post_val(self.e1, 0)
        Post_val(self.e2_1, 0)
        # print('self.e2_1', Get_val(self.e2_1))
        Post_val(self.e2_2, 0)
        # print('self.e2_2', Get_val(self.e2_2))
        Post_val(self.e3, 0)
        Post_val(self.e4, 0)
        Post_val(self.e5_1, 0)
        # print('self.e5_1', Get_val(self.e5_1))
        Post_val(self.e5_2, 0)
        # print('self.e5_2', Get_val(self.e5_2))


    def check_alarms(self):
        """检查报警"""
        if self.is_failed():
            return
        elif self.is_output_deviation():
            return
        elif self.is_nox_unchanged():
            return
        elif self.is_oxygen_content_high():
            return
        elif self.opening_too_small():
            return

    def create_moving_average(his_length=5):
        """
        创建一个滑动窗口均值计算器。

        Args:
            his_length (int): 滑动窗口的大小

        Returns:
            function: 可调用的函数，输入新值，返回当前均值
        """
        his_values = deque(maxlen=his_length)

        def get_mean(target_value):
            his_values.append(target_value)
            mean_value = sum(his_values) / len(his_values)
            return round(mean_value, 5)

        return get_mean




# if __name__ == '__main__':
#     x = Valve('A1')
#     x1 = x.get_opening()
#     print(x1)
#     x2 = x.get_instrument()
#     print(x2)
#     x.set_opening()
#     # x.is_nox_unchanged()
#     # x.is_output_deviation()
#     # x.opening_too_small()
#     # x.is_oxygen_content_high()
#     x.check_alarms()


