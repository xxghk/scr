# 阀门类
# import numpy as np
# from pid1 import PID
import yaml
import os
import math
from Get_data_Logic import Get_val, Post_val
# class Instrument:
#     def __int__(self, name):
#         self.name = name


class Valve(object):
    def __init__(self, dictname: str, aics='AICS_config.yaml', pid_params=None):
        # with open('AICS_config.yaml', 'r', encoding='utf-8') as file:
        #     self.config_data = yaml.safe_load(file)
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
        self.last_nox_values = []  # 用于存储最近的NOx值以检查是否变化
        # self.pid_controller = None
        self.NSR = None
        self.outputlimit = None  # 主调输出限幅
        self.dt = None
        self.Kp = None  # PID的参数
        self.Kd = None
        self.Ki = None
        self.kf1 = None
        self.kf2 = None
        # self.last_nox_values = []



        #
        # if pid_params:
        #     self.pid_controller = PID(*pid_params)  # 初始化PID控制器
        # else:
        #     self.pid_controller = None

        self._read_Pars()
    # #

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
        self.set_nox_out = z.get('set_nox_out')   # A区出口NOx设定值
        self.NSR = z.get('NSR')
        self.bias = z.get('bias')
        self.kf1 = z.get('kf1')
        self.kf2 = z.get('kf2')
        self.unit_load = z['Boiler']['GetVals']['UnitLoad']
        # self.a_part_out_nox_mean = z.get('a_part_out_nox_mean')  # A分区出口氮氧化物折氧后均值
        # self.b_part_out_nox_mean = z.get('b_part_out_nox_mean')  # B分区出口氮氧化物折氧后均值
        # self.a_part_in_nox_mean = z.get('a_part_in_nox_mean')  # A分区入口氮氧化物折氧后均值
        # self.b_part_in_nox_mean = z.get('b_part_in_nox_mean')  # B分区入口氮氧化物折氧后均值

        self.p_max = y.get('p_max')
        self.p_min = y.get('p_min')
        self.v_max = y.get('v_max')
        self.v_min = y.get('v_min')
        self.Q = y.get('Q')
        self.str6 = y.get('Enable')  # 获取阀门状态，是否可用,还是建议加个点位，复位后置为1
        self.dt = y.get('dt')
        self.Kp = y.get('Kp')  # PID的参数
        self.Kd = y.get('Kd')
        self.Ki = y.get('Ki')
        # self.timeinterval = y.get('timeinterval')
        w = y.get('GetVals')
        self.str1 = w['set_opening']['name']
        self.str2 = w['get_opening']['name']
        self.str4 = w['nox_out']['name']
        self.str5 = w['o2_out']['name']

        error = y.get('Errors')
        # self.e0 = error.get('e0')
        self.e1 = error.get('e1')
        self.e2 = error.get('e2')
        self.e3 = error.get('e3')
        self.e4 = error.get('e4')
        self.e5 = error.get('e5')

    # def timeinterval(self):
    #     self.timeinterval =

    def pid_adp(self, A_out_avg, B_out_avg):  # 阀门自适应调节参数计算,  下午继续改这个PID的输出，与下面的函数整合
        # if list(self.valve_id) == 'a' or 'A':
        if 'a' in self.valve_id.lower():
            out_no_mean = A_out_avg
        else:
            # y = Get_val(self.b_part_in_nox_mean)
            out_no_mean = B_out_avg
        max = 150  # 分区阀门浓度最大值
        min = 5 # 分区阀门浓度最小值
        r = 0
        f = self.get_instrument()
        k = self.get_opening()
        if abs(f - out_no_mean) > 5 and (f > out_no_mean):
            # r = self.kf1 * (f - out_no_mean) / (max - out_no_mean)
            r = (96-k) * (f - out_no_mean) / (max - out_no_mean)  # 自适应调节
        elif abs(f - out_no_mean) > 5 and (f < out_no_mean):
            # r = self.kf2 * (f - out_no_mean) / (out_no_mean - min)
            r = (k-45) * (f - out_no_mean) / (out_no_mean - min)  # 自适应调节
        else:
            r = 0
        return math.ceil(r)

    def partition(self, A_out_avg, B_out_avg):  # 出口均值是需要主函数进行计算的
        # value_to_avg2 = out_list  # 取到b1-7的所有值
        # out_no_mean = np.mean(value_to_avg2)  # 出口均值
        # H = self.out_limiting()
        # K = 17 / 46 * 10 ** -6 * self.NSR
        # I = K *
        # controller_re = 45
        # if list(self.valve_id)[0] == 'a' or 'A':
        if 'a' in self.valve_id.lower():
            out_no_mean = A_out_avg
        else:
            # y = Get_val(self.b_part_in_nox_mean)
            out_no_mean = B_out_avg
        valve_ins = self.get_instrument()
        valve_kaidu = self.get_opening()
        if valve_kaidu > 95:
            valve_kaidu = 95
        error = out_no_mean - valve_ins  # 各出口值与均值的偏差
        # print(f'{self.valve_id}的out_no_mean:', out_no_mean)
        # print(f'{self.valve_id}valve_ins:', valve_ins)
        # name = int(list('name')[1])  # 把b1后面的1取出来
        if out_no_mean < 2 and valve_ins < 4:
            return 60
        if abs(error) > self.adjust_accuracy:
            # controller = PID(self.dt, self.p_max, self.p_min,
                             # Get_val(self.Kp), Get_val(self.Kd), Get_val(self.Ki))  # 将PID实例化
            # inc = controller.calculate(out_no_mean, valve_ins)
            inc2 = self.pid_adp(A_out_avg, B_out_avg)
            # B1_re =   # B1阀门反馈值
            # print(f'{name}阀门当前开度{valve_failure}')
            if abs(inc2) < 0.1:  # 通过仪表读数计算出阀门变化量，然后计算阀门的控制量,self.alpha是一个调节系数，目前直接在文件中配置，可以改为点位输入
                # controller_re = valve_kaidu
                pass
            else:
                # inc = self.pid_adp(A_out_avg, B_out_avg)
                controller_re = math.ceil(inc2 * self.alpha) + valve_kaidu  # A1电动阀反馈值, 其中100-0是出口的量程差，max-min
                # print('error', error)
                # print('inc2', inc2)
                # print('controller_re', controller_re)
                if controller_re < 50:  # 分区阀门的开度最小50%
                    controller_re = 50
                if controller_re > 95:
                    controller_re = 95
            # if controller_re < 0:
            #     controller_re = 0
                return controller_re
        return valve_kaidu  # 或者是返回self.setvalue_save

    # def rsd(self,A_out_avg, B_out_avg):



    # def out_limiting(self, A_out_avg, A_in_avg, B_out_avg, B_in_avg):  #分区控制，不需要调节效率
    #     '''
    #     如果从PID得出的结果在范围内则添加上进行调节，如果从PID得出的结果不在范围内则不动
    #     :param F:PV实际效率
    #     :param G:从PID1获取得到的数据
    #     :param a:自定义参数，eg输出做限幅±0.5（根据现场调整）
    #     :return:
    #     '''
    #
    #     try:
    #         if 'a' in self.valve_id.lower():
    #             x_in = A_in_avg
    #         else:
    #             x_in = B_in_avg
    #         # x = Get_val(self.str4)  # 仪表出口烟气折氧浓度，按照公式看应该为入口的均值，但是分区的计算没有入口值
    #         x_out = Get_val(self.set_nox_out)  # 烟气出口设定值，对于分区调平来说，是均值
    #
    #         # 检查分母x是否为0
    #         if x_in == 0:
    #             raise ValueError("分母不能为0，无法计算理论效率E")
    #         E = (x_in - x_out) / x_in  # 理论效率
    #         if 'a' in self.valve_id.lower():
    #             y = A_in_avg
    #             y1 = A_out_avg
    #         else:
    #             y = B_in_avg
    #             y1 = B_out_avg
    #
    #         # 检查分母是否为0
    #         if y == 0:
    #             raise ValueError("分母不能为0，无法计算实际效率F")
    #         F = (y - y1) / y
    #         G = PID(Get_val(self.dt), self.p_max, self.p_min, Get_val(self.Kp),
    #                 Get_val(self.Kd), Get_val(self.Ki)).calculate(E, F)  # 12个电动阀门，每个阀门都要配置对应的点位，4个。
    #         if self.outputlimit <= G < (self.outputlimit + 1):
    #             return F + G
    #         else:
    #             return F
    #     except ZeroDivisionError as e:
    #         # 这里可以记录错误信息，或者抛出一个自定义的异常等
    #         print(f"发生除0错误: {e}")
    #         return 0.95   # 实际效率大概为95
    #     except Exception as e:
    #         # 处理其他可能的异常
    #         print(f"发生异常: {e}")
    #         return 0.95  # 实际效率大概为95

    def get_opening(self):  # str是数据库中的点位值
        """获取阀门开度"""
        # self.str = str
        if self.str6:  # 先判断阀门故障复位点位值是否为0，为0表示复位，可以使用，为1表示故障，不取数
            return Get_val(self.str2)
        else:
            print('阀门未复位')

    def get_instrument(self):
        """获取仪表读数,NO化物浓度"""
        return Get_val(self.str4)


    def opening_reset(self):  # 分区阀门复位，直接置为60%, 2025.2.18日改为100了
        Post_val(self.str1, 95)

    def set_opening(self, a_out_avg, b_out_avg):
        """设置阀门开度"""
        if self.check_alarms():  # 后续应该增加其他故障判断
            self.opening_reset()
            # print(f"阀门 {self.valve_id} 报警，无法操作！")
            # return
        else:
            setvalue = self.partition(a_out_avg, b_out_avg)  # 调用PID的计算结果，后面改
            # print(f"阀门 {self.valve_id} 开度的设定值 {setvalue}.")
            Post_val(self.str1, setvalue)   # 测试阶段，先不往阀门里写数据/
            self.setvalue_save = setvalue

    # def is_failed(self):
    #     """检查阀门本身是否故障，该故障代码由PLC传给数据库，再从数据库中读取"""
    #     pass
    #     # if Get_val(self.e0) == '6XXXX':
    #     #     Post_val(self.e1, 1)
    #     #     print(f"阀门 {self.valve_id} 故障报警!")
    #     #     # trigger_vavle_failure_alarm()
    #     #     self.failure_code = 1
    #     #     # return self.failure_code

    def is_nox_unchanged(self):
        """检查NOx值是否长时间未变化"""
        # for i in range(3):
        in_nox = self.get_instrument()
        self.last_nox_values.append(in_nox)
        # print('self.last_nox_values:', self.last_nox_values)
        if len(self.last_nox_values) == 1 or 2:
            return
        # if len(self.last_nox_values) == 2:
        #     if len(set(self.last_nox_values)) == 1:
        #         Post_val(self.e2, 1)
        if len(self.last_nox_values) > 3:
            self.last_nox_values.pop(0)  # 移除最旧的值
        if len(set(self.last_nox_values)) == 1:
            Post_val(self.e2, 1)

            print(f"阀门 {self.valve_id} NOx未变化报警!")
            self.failure_code = 2
        else:
            Post_val(self.e2, 0)
            # return self.failure_code

    def is_output_deviation(self):
        """检查输出偏差是否过大"""
        x = self.get_opening()
        if self.setvalue_save is None:
            self.setvalue_save = x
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
        if x < 40:
            print(f"阀门 {self.valve_id} 开度过小报警!")
            Post_val(self.e4, 1)
            self.failure_code = 4
        else:
            Post_val(self.e4, 0)

    def is_oxygen_content_high(self):
        """检查氧含量是否过高"""
        x = Get_val(self.str5)
        if 1 < x < 8:
            Post_val(self.e5, 0)
        else:
            print(f"{self.valve_id} 氧含量报警!")
            Post_val(self.e5, 1)
            self.failure_code = 5

    # def clear_failure(self):
    #     """清除阀门故障状态"""
    #     if Get_val('self.str6') == 1:  # 阀门故障复位
    #         self.failure_code = None
    # def out_mean(self):  # 首先检查仪表是不是坏了，如果坏了，就把仪表值去掉，重新计算均值
    #     if Get_val(self.e2):
    #
    # def




    def check_alarms(self):
        """检查报警"""
        # conditions = [self.is_failed, self.is_output_deviation, self.is_nox_unchanged, self.is_oxygen_content_high, self.opening_too_small]
        # for condition in conditions:
        #     # 检查条件是否为可调用的函数或方法
        #     if condition():
        #         # 如果是可调用的，则执行它并获取结果
        #         result = condition()
        #     else:
        #         # 如果不是可调用的，则假设它是一个布尔值并直接使用
        #         result = condition
        #     return result
        # if self.is_failed():
        #     return
        if self.is_output_deviation():
            return
        elif self.is_nox_unchanged():
            return
        elif self.is_oxygen_content_high():
            return
        elif self.opening_too_small():
            return




if __name__ == '__main__':
    x = Valve('A1')
    x1 = x.get_opening()
    print(x1)
    x2 = x.get_instrument()
    print(x2)
    # x.set_opening()
    # x.is_nox_unchanged()
    # x.is_output_deviation()
    # x.opening_too_small()
    # x.is_oxygen_content_high()
    x.check_alarms()


