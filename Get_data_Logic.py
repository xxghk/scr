
import requests, json



def Get_val(name):
    """
    从实时数据库上根据名称获取值
    :param name: 模拟点名称--T_10CCSEC701AM10机组负荷
    :return: val值
    http://11.0.29.242:8000/api/realdata/?names=T_10FBV10A1BQ001.PV   # 北京环境
    http://127.0.0.1:8000/api/realdata/?names=' + name  # 本机环境
    http://129.0.0.113:8000/api/realdata/?names=' + name  # 现场环境   106是服务器，113是数据库
    """
    url = 'http://129.0.0.113:8000/api/realdata/?names=' + name
    response = requests.get(url)
    # print('response:', response.text)
    val = response.json()['items'][0]['val']
    return val



def Post_val(name, val):
    """
    将数据写入实时数据库中
    :param name: 实时数据库中对应的名称
    :param val: 值
    :return:
    """
    url = 'http://129.0.0.113:8000/api/realdata'
    data = {"items": [{"name": name, "val": val}]}
    headers = {'Content-Type': 'application/json'}
    response = requests.post(url, data=json.dumps(data), headers=headers)
    # print('response:', response.text)



if __name__ == '__main__':

    # 测试历史数据导出
    # startTime = "2024-08-12T17:56:00"
    # endTime = "2024-08-12T17:58:34"
    # interval = 5000
    # # names = "ACKNOX1.PV"
    # names = "T1_10CCSEC701AM09.PV,T1_10CCSEC701AM10.PV,T1_10CCSEC701AM11.PV,T_10REF12GP001CE.PV"
    # data = get_hisdata(startTime, endTime, interval, names)
    # print(data)
    # data.to_excel('output.xlsx', index=False)


    Post_val('B6YHLDY8',0)
    # print(Get_val('XSTJCYW1'))

    #测试阀门反控
    # Post_val('T_10RDJ10ACVOP001', 60)

    # 测试报警
    # Post_val('A1NOXBBH', 0)
    # Post_val('A2NOXBBH', 0)
    # Post_val('A3NOXBBH', 0)
    # Post_val('A4NOXBBH', 0)
    # Post_val('A5NOXBBH', 0)
    # Post_val('A6NOXBBH', 0)
    # Post_val('B1NOXBBH', 0)


    # 测试
    # Get_val('T_10CCSEC701AM10')
    # Post_val('T_10CCSEC701AM10',12)

    # 测试稀释风机的风量是否准确
    # print('稀释风机A侧风量：', Get_val('T_10QCB10TNBF001'))
    # print('稀释风机B侧风量：', Get_val('T_10RDF20TNBG001'))
    # print('供氨流量：', Get_val('T_10QCB10TNBF001'))


    '''
    namesB = ['T_10FBV20B1BQ001', 'T_10RDG02B1BQ002', 'T_10RDG02B1BQ003', 'T_10RDG02B1BQ004', 'T_10RDG02B1BQ005', 'T_10RDG02B1BQ006', 'T_10RDG02B1BQ007', 'T_10RDG02B1BQ008', 'T_10RDG02B1BQ009', 'T_10FBV20B10BQ001']
    Input_dictB,nB = Input_dict(key='B',names=namesB)
    print('Input_dictB:',Input_dictB,'\n',nB)

    Logic_1_B = Logic_1(Input_dict=Input_dictB,n=nB)
    Output_dictB = Logic_1_B.algorithm()
    print('Output_dictB:', Output_dictB)
    
    names_Output_dictB = ['T_10RDG01B1AA001', 'T_10RDG01B2AA001', 'T_10RDG01B3AA001', 'T_10RDG01B4AA001', 'T_10RDG01B5AA001', 'T_10RDG01B6AA001', 'T_10RDG01B7AA001', 'T_10RDG01B8AA001', 'T_10RDG01B9AA001', 'T_10RDG01B10AA001']
    Output_dict(names_Output_dictB,Output_dictB)
    '''

    import time

    # while True:
    #     # 获取A侧和B侧出口Nox值
    #     namesA = ['T_10RDG10ALBQ001', 'T_10RDG10ALBQ002', 'T_10RDG10ALBQ003', 'T_10RDG10ALBQ004', 'T_10RDG10ALBQ005',
    #               'T_10RDG10ALBQ006', 'T_10RDG10ALBQ007', 'T_10RDG10ALBQ008', 'T_10RDG10ALBQ009', 'T_10RDG10ALBQ010']
    #     Input_dictA, nA = Input_dict(key='A', names=namesA)
    #     print('Input_dictA:', Input_dictA, '\n', nA)
    #
    #     # 输入数据根据逻辑一完成计算输出
    #     Logic_1_A = Logic_1(Input_dict=Input_dictA, n=nA)
    #     Output_dictA = Logic_1_A.algorithm()
    #     print('Output_dictA:', Output_dictA)
    #
    #     # 将输出结果写入实时数据库中
    #     # names_Output_dictA = ['T_10RDG01A1AA001', 'T_10RDG01A2AA001', 'T_10RDG01A3AA001', 'T_10RDG01A4AA001', 'T_10RDG01A5AA001', 'T_10RDG01A6AA001', 'T_10RDG01A7AA001', 'T_10RDG01A8AA001', 'T_10RDG01A9AA001', 'T_10RDG01A10AA001']
    #     names_Output_dictA = ['a1', 'a2', 'a3', 'a4', 'a5', 'a6', 'a7', 'a8', 'a9', 'a10']
    #     Output_dict(names_Output_dictA, Output_dictA)
    #     # time.sleep(2)
