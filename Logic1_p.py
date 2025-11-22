
from Valve import Valve
from ValveTotal import ValveTotal
from Get_data_Logic import Get_val, Post_val
import yaml
import os
import numpy as np
import time
from mean_output import EWMA_SMOOTHED, MEDIAN_SMOOTHED
from SCR_AICS_Monitor import VFR_Bias
from supply_ratio import ValveInputEWMA



def get_NSR(Q, cIn, cOut, cNH3_lisp, mNH3_supply, temp):
    """
    Ratio of NH3 consumption / NH3 supplement
    :param Q:[Nm3/hr dry 6%O2]烟气流量
    :param cIn:[mg/Nm3 dry 6%O2]入口
    :param cOut:[mg/Nm3 dry 6%O2]出口
    :param cNH3_lisp: [mg/Nm3 dry 6%O2]出口
    :param mNH3_supply: [kg/hr] 液氨供给流量
    :return:list[Actual],[Target],unit=[molar/molar]
    """
    deNOx_effi = 1 - cOut / cIn
    if cNH3_lisp == 0 or cNH3_lisp is None:
        lisp = 3    # unit=[ppm v]
        cNH3_lisp = lisp / 22.078
    # Q = Q * 1000 / 3600 * 273.15 / (273.15 + temp)
    mol_NH3_lisp = cNH3_lisp * Q * 10 ** -6 / 17.0304
    # 计算NH3_supply
    mol_NH3_supply = mNH3_supply / 17.0304
    # 计算NOx折算到NO2的molar
    iNO_kg = (0.95 * cIn) * Q * 10 ** -6 * 30.0061 / 46.0055
    iNO2_kg = (0.05 * cIn) * Q * 10 ** -6
    deNO_kg = iNO_kg * deNOx_effi
    deNO2_kg = iNO2_kg * deNOx_effi
    deNO_molar = deNO_kg / 30.0061
    deNO2_molar = deNO2_kg / 46.0055
    mol_NOx = deNO_molar + deNO2_molar + mol_NH3_lisp
    if cIn > cOut:
        return mol_NH3_supply / mol_NOx
    else:
        return 0

def get_NSR2(cIn, cOut, cNH3_lisp=3):
    """
    Ratio of NH3 consumption / NH3 supplement
    :param cIn:[mg/Nm3 dry 6%O2]入口
    :param cOut:[mg/Nm3 dry 6%O2]出口
    :param cNH3_lisp: [mg/Nm3 dry 6%O2]出口
    :return:list[Actual],[Target],unit=[mole/mole]
    """

    deNOx_effi = 1 - cOut / cIn

    if cNH3_lisp == 0 or cNH3_lisp is None:
        lisp = 3  # unit=[ppm v]

        cNH3_lisp = lisp / 22.078

    mol_NH3_lisp = cNH3_lisp / 17.0304

    # 计算NOx折算到NO2的molar
    iNO_kg = (0.95 * cIn) * 30.0061 / 46.0055
    iNO2_kg = (0.05 * cIn)

    deNO_kg = iNO_kg * deNOx_effi
    deNO2_kg = iNO2_kg * deNOx_effi

    deNO_molar = deNO_kg / 30.0061
    deNO2_molar = deNO2_kg / 46.0055

    mol_NOx = deNO_molar + deNO2_molar + mol_NH3_lisp

    mol_in = cIn / 46.0055

    eta = mol_NOx / mol_in
    # print(f"Original effi={deNOx_effi:.6f}")
    # print(f"Calc effi={eta:.6f}")
    if cIn > cOut:
        if eta > deNOx_effi:
            return eta / deNOx_effi
        else:
            return 1
    else:
        return 0



    

def Fx(unit_load):
    '''
    根据最小二乘法获得方程，输入unit_load机组负荷 输出烟气量
    :param unit_load:
    :return:
    '''
    x = np.array([0, 50, 100, 150, 250, 350, 400, 450, 500, 550, 600, 630, 640, 660])  # 后面需要取实际历史数据进行拟合
    y = np.array([0.1, 0.4, 0.46, 0.5, 0.6, 0.65, 0.7, 0.76, 0.8, 0.88, 0.98, 1, 1.028, 1.06])
    coefficients = np.polyfit(x, y, 1)
    slope, intercept = coefficients
    fit_value = unit_load * slope + intercept
    return fit_value


def NH3limit():
    stan = 0.2836*Get_val('供氨流量')/17.0304*22.4
    fan_v = Get_val('风机风量')
    if stan/fan_v < 0.05 and fan_v > 5700:
        return


NOx_In_A = EWMA_SMOOTHED(alpha=0.7)
NOx_In_B = EWMA_SMOOTHED(alpha=0.7)

# NOx_In_A = MEDIAN_SMOOTHED(max_length=3)
# NOx_In_B = MEDIAN_SMOOTHED(max_length=3)


vfr_bias = VFR_Bias("vfr_bias_data_tab.xlsx")
valve_ewma1 = ValveInputEWMA(time_sleep=2, stable_time=15)
valve_ewma2 = ValveInputEWMA(time_sleep=2, stable_time=15)


if __name__ == '__main__':
    while True:
        try:
            print('--------------------- CTRL START -------------------')  
            # t = range(150)
            A1 = Valve('A1')
            A2 = Valve('A2')
            A3 = Valve('A3')
            A4 = Valve('A4')
            A5 = Valve('A5')
            A6 = Valve('A6')
            AI = ValveTotal('AI')
            B1 = Valve('B1')
            B2 = Valve('B2')
            B3 = Valve('B3')
            B4 = Valve('B4')
            B5 = Valve('B5')
            B6 = Valve('B6')
            BI = ValveTotal('BI')

            # 下面先计算均值
            A1_t = A1.get_instrument()
            A2_t = A2.get_instrument()
            A3_t = A3.get_instrument()
            A4_t = A4.get_instrument()
            A5_t = A5.get_instrument()
            A6_t = A6.get_instrument()
            AI_t1, AI_t2 = AI.get_instrument()
            AI.alarms_reset()
            B1_t = B1.get_instrument()
            B2_t = B2.get_instrument()
            B3_t = B3.get_instrument()
            B4_t = B4.get_instrument()
            B5_t = B5.get_instrument()
            B6_t = B6.get_instrument()
            BI_t1, BI_t2 = BI.get_instrument()
            BI.alarms_reset()
            # 重点：怎么判断仪表是否可用，不可用的情况下，计算均值的时候就不带这个了
            cfg = "AICS_config.yaml"
            xx = os.path.exists(cfg)
            if not xx:
                raise ValueError('cfg is not exists.')
            f = open(cfg, 'r', encoding='utf-8')
            f_str = f.read()
            z = yaml.safe_load(f_str)
            f.close()

        # A侧均值计算
            A_alarm_detection = [A1, A2, A3, A4, A5, A6]
            for i in A_alarm_detection:
                i.check_alarms()
            in1 = Get_val(A1.e2) or Get_val(A1.e5)
            in2 = Get_val(A2.e2) or Get_val(A2.e5)
            in3 = Get_val(A3.e2) or Get_val(A3.e5)
            in4 = Get_val(A4.e2) or Get_val(A4.e5)
            in5 = Get_val(A5.e2) or Get_val(A5.e5)
            in6 = Get_val(A6.e2) or Get_val(A6.e5)
            in_state = [in1, in2, in3, in4, in5, in6]
            object_a = [A1, A2, A3, A4, A5, A6]   # 主要用来检测，如果哪个仪表出现问题了，直接将该阀门的开度重置为60%
            for i in range(0, 6):
                if in_state[i] == 1:
                    object_a[i].opening_reset()

            # working_ins = [ins for ins in in_state if not True]
            # if not working_ins:
            #     print("所有仪表全坏")
            # average = sum(working_ins)/len(working_ins)
            # print(average)
            all_6 = [Get_val(A1.str4), Get_val(A2.str4), Get_val(A3.str4), Get_val(A4.str4), Get_val(A5.str4), Get_val(A6.str4)]
            # 19.77815805455166

            i = len(all_6) - 1
            for i in range(len(all_6) - 1, -1, -1):
                if in_state[i] == 1:
                    all_6.pop(i)
            average_nox_out_a = np.mean(all_6)  # 计算得到氮氧化物的出口平均值
            # print('average_nox_out_a:', average_nox_out_a)
            Post_val('ACKNOXAVE', average_nox_out_a)
            std_dev1 = np.std(all_6, ddof=1)
            rsd1 = (std_dev1/average_nox_out_a) * 100
            # print('rsd1', rsd1)                 
            Post_val('ACFQCKXDBZPC', rsd1)  # 计算得到A的rsd偏差
            Post_val(AI.a_part_out_nox_mean, average_nox_out_a / 100)
            # print(average)

            ins_in_1 = Get_val(AI.e2_1) or Get_val(AI.e5_1)
            ins_in_2 = Get_val(AI.e2_2) or Get_val(AI.e5_2)
            # print('Get_val(AI.e2_1):', Get_val(AI.e2_1))
            # print('Get_val(AI.e5_1):', Get_val(AI.e5_1))
            # print('Get_val(AI.e2_2):', Get_val(AI.e2_2))
            # print('Get_val(AI.e5_2):', Get_val(AI.e5_2))
            in_state_total = [ins_in_1, ins_in_2]
            # print('in_state_total:', in_state_total)
            # all_2 = []
            all_2 = [Get_val(AI.str4_1), Get_val(AI.str4_2)]
            i = len(all_2)-1
            for i in range(len(all_2)-1, -1, -1):
                if in_state_total[i] == 1:
                    all_2.pop(i)
            # average_nox_in_a = np.mean(all_2) * 1 # 计算得到氮氧化物的入口平均值

            average_nox_in_a = NOx_In_A.update(np.mean(all_2))

            # print('average_nox_in_a', average_nox_in_a)
            Post_val(AI.a_part_in_nox_mean, average_nox_in_a)

        # B侧均值计算
            B_alarm_detection = [B1, B2,B3, B4, B5, B6]
            for i in B_alarm_detection:
                i.check_alarms()
            bin1 = Get_val(B1.e2) or Get_val(B1.e5)
            bin2 = Get_val(B2.e2) or Get_val(B2.e5)
            bin3 = Get_val(B3.e2) or Get_val(B3.e5)
            bin4 = Get_val(B4.e2) or Get_val(B4.e5)
            bin5 = Get_val(B5.e2) or Get_val(B5.e5)
            bin6 = Get_val(B6.e2) or Get_val(B6.e5)
            bin_state = [bin1, bin2, bin3, bin4, bin5, bin6]
            object_b = [B1, B2, B3, B4, B5, B6]  # todo 主要用来检测，如果哪个仪表出现问题了，直接将该阀门的开度重置为100%
            for i in range(0, 6):  #
                if bin_state[i] == 1:
                    object_b[i].opening_reset()
            # working_ins = [ins for ins in in_state if not True]
            # if not working_ins:
            #     print("所有仪表全坏")
            # average = sum(working_ins)/len(working_ins)
            # print(average)
            all_6b = [Get_val(B1.str4), Get_val(B2.str4), Get_val(B3.str4), Get_val(B4.str4), Get_val(B5.str4), Get_val(B6.str4)]
            i = len(all_6b) - 1
            for i in range(len(all_6b) - 1, -1, -1):
                if in_state[i] == 1:
                    all_6b.pop(i)
            average_nox_out_b = np.mean(all_6b)  # 计算得到氮氧化物的出口平均值
            # print('!!!B氮氧化物的出口平均值',  average_nox_out_b)
            std_dev2 = np.std(all_6b, ddof=1)
            rsd2 = (std_dev2 / average_nox_out_b) * 100
            Post_val('BCFQCKXDBZPC', rsd2)
            Post_val(BI.b_part_out_nox_mean, average_nox_out_b)
            Post_val('BCKNOXAVE', average_nox_out_b)

            # print(average)
            ins_in_1 = Get_val(BI.e2_1) or Get_val(BI.e5_1)
            ins_in_2 = Get_val(BI.e2_2) or Get_val(BI.e5_2)
            in_state_total = [ins_in_1, ins_in_2]
            # all_2 = []
            all_2 = [Get_val(BI.str4_1), Get_val(BI.str4_2)]
            i = len(all_2) - 1
            for i in range(len(all_2) - 1, -1, -1):
                if in_state_total[i] == 1:
                    all_2.pop(i)
            # average_nox_in_b = np.mean(all_2)  * 1 # 计算得到氮氧化物的入口平均值
            average_nox_in_b = NOx_In_B.update(np.mean(all_2))

            # print('average_nox_in_b:', average_nox_in_b)

            Post_val(BI.b_part_in_nox_mean, average_nox_in_b)
           

            #  分区阀门控制计算，用于调整分区阀门喷氨量
            # A侧风机风量和供氨混合风浓度限制，比例小于0.05后，不进行调整，以防超过极限浓度发生爆炸
            if Get_val('ACTXSDKZ') == 0:  # 确定手动还是自动，如果是手动，pass，否则执行else部分。数据库中手动为0，自动为1
                # A1.opening_reset(), A2.opening_reset(), A3.opening_reset(), A4.opening_reset(), A5.opening_reset(), A6.opening_reset()
                pass
            else:
                stan = 0.2836 * Get_val('BY211008') / 17.0304 * 22.4   # A侧风量和供氨流量
                fan_v1 = Get_val('XSFLL1A')
                # fan_v_stan1 = fan_v1*273.15/(273.15+Get_val('BY214006'))*(101325+Get_val('BY211406'))/101325  # 不再进行折算，直接用fan_v1
                if fan_v1 <= 5700:
                    A1.opening_reset(), A2.opening_reset(), A3.opening_reset(), A4.opening_reset(), A5.opening_reset(), A6.opening_reset()
                if stan / (fan_v1-stan) < 0.05 and fan_v1 > 5700:
                    for i in range(0, 6):  #
                        if in_state[i] == 0:
                            object_a[i].set_opening(average_nox_out_a, average_nox_out_b)

            if Get_val('BCTXSDKZ') == 0:  # 确定手动还是自动，如果是手动，pass，否则执行else部分，数据库中手动为0，自动为1
                # B1.opening_reset(), B2.opening_reset(), B3.opening_reset(), B4.opening_reset(), B5.opening_reset(), B6.opening_reset()
                pass
            else:
                stan = 0.2836 * Get_val('BY213801') / 17.0304 * 22.4   # B侧风量和供氨流量
                fan_v2 = Get_val('XSFLL1B')
                # fan_v_stan2 = fan_v2 * 273.15 / (273.15 + Get_val('BY214007')) * (101325 + Get_val('BY211505')) / 101325
                if fan_v2 <= 5700:
                    B1.opening_reset(), B2.opening_reset(), B3.opening_reset(), B4.opening_reset(), B5.opening_reset(), B6.opening_reset()
                if stan / (fan_v2-stan) < 0.05 and fan_v2 > 5700:
                    for i in range(0, 6):  #
                        if bin_state[i] == 0:
                            object_b[i].set_opening(average_nox_out_a, average_nox_out_b)

                    # print('B6出口NOX值：', B6_t)
                    # print('average_nox_out_b:', average_nox_out_b)

            # 统一机组负荷
            unit_load = Get_val(AI.unit_load)

            # 计算vfr_bias
            k1, k2 = vfr_bias.get_vfr_bias_fast(unit_load)    # k1 k2 替代3.85
            # k1 = 3.85 / 2
            # k2 = 3.85 / 2

            # A侧控制
            #  总量阀门控制计算，用于调整总阀喷氨量
            H1 = AI.out_limiting(average_nox_out_a, average_nox_in_a, average_nox_out_b, average_nox_in_b)

            o2_factor_a = (21 - AI.ond_in()) / 15
            J1_unit_load = AI.update_load_analysis(unit_load) * k1 * 1000 * unit_load
            J1_actual_test = Get_val(AI.Q) * 1000
            J1 = J1_unit_load * o2_factor_a
            # print("H1:", H1)
            A_NSR = get_NSR(J1, average_nox_in_a, average_nox_out_a, 3, AI.nh3_su(), 0)  # 需确认AI.cNH3_lisp这个数据是什么
            # print("A_NSR=", A_NSR)
            # K1 = 17 / 46 * 10 ** - 6 * A_NSR   # NSR 需要计算出来
            K1 = 17 / 46 * 10 ** - 6 * get_NSR2(average_nox_in_a, average_nox_out_a, 3)   # NSR 需要计算出来
            # K1 = 17 / 46 * 10 ** - 6 * 1  # NSR 需要计算出来
            Post_val('ACSSNSR', A_NSR)
            I1 = K1*average_nox_in_a  # nox入口浓度均值

            L1 = I1 * H1 * J1  # 氨流量理论值
            L1 = valve_ewma1.update(L1)
            # print("L1:", L1)
            # M1 = Get_val('')  # 喷氨流量需要对应的数据库点位号，氨流量实际值

            # B侧控制
            H2 = BI.out_limiting(average_nox_out_a, average_nox_in_a, average_nox_out_b, average_nox_in_b)
            o2_factor_b = (21 - BI.ond_in()) / 15
            J2_unit_load = BI.update_load_analysis(unit_load) * k2 * 1000 * unit_load
            J2_actual_test = Get_val(BI.Q) * 1000
            # J2 = J2_unit_load * vfr_bias_b + J2_actual_test * (1 - vfr_bias_b)  # 此值可以用烟气流量和负荷折算的平均值直接替代，J1 = Get_val
            J2 = J2_unit_load * o2_factor_b
            # print("H2:", H2)
            B_NSR = get_NSR(J2, average_nox_in_b, average_nox_out_b, 3, BI.nh3_su(), 0)  # 需确认BI.cNH3_lisp这个数据是什么
            # print("B_NSR=", B_NSR)
            Post_val('BCSSNSR', B_NSR)
            K2 = 17 / 46 * 10 ** - 6 * get_NSR2(average_nox_in_b, average_nox_out_b, 3)
            # K2 = 17 / 46 * 10 ** - 6
            I2 = K2 * average_nox_in_b  # nox入口浓度均值

            L2 = I2 * H2 * J2  # 氨流量理论值123
            L2 = valve_ewma2.update(L2)

            AI.set_opening(L1, L2)
            BI.set_opening(L1, L2)

            fff = f"""
           [                    Q/J]        [NOxin]/[NOxout]/[I=K*NOxin]    [H]   [K]   [Supply NH3 L]       [G value]     [k_unit]
   A side: {J1_unit_load:.0f}/{J1_actual_test:.0f}/{J1:.0f}    {average_nox_in_a:.2f}/{average_nox_out_a:.2f}/{I1 / (17 / 46 * 10 ** - 6):.2f}    {H1 * 100:.2f}%  {I1:.2e}  {L1:.2f}  {AI.G_value:.2e}    {AI.k_unit}  
   B side: {J2_unit_load:.0f}/{J2_actual_test:.0f}/{J2:.0f}    {average_nox_in_b:.2f}/{average_nox_out_b:.2f}/{I2 / (17 / 46 * 10 ** - 6):.2f}    {H2 * 100:.2f}%  {I2:.2e}  {L2:.2f}  {BI.G_value:.2e}    {BI.k_unit}
       """
            print(fff)
            print('--------------------- CTRL END -------------------')
            time.sleep(AI.unitload_monitor.time_sleep)
        except Exception as e:
            print(f'错误信息:{e}')


        # # A1.check_alarms()



        #
        #     print(H1)

        # 只有总阀门计算的时候，才用到氨流量和以下的公式，分区计算直接调用函数即可
        # K1 = 17 / 46 * 10 ** -6 * Get_val(A1.NSR)
        # I = K1*average_nox_in_a  # nox入口浓度均值
        # J = Fx(Get_val(A1.unit_load))
        # L = I*H*J
        # M = Get_val('Amine_flow')
        #
        # print(K1)



