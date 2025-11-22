from datetime import datetime, timedelta
import iso8601
import pandas as pd

# 初始化变量
startTime = "2024-06-22T15:22:34"
endTime = "2024-06-22T15:25:37"
interval = 10000  # 毫秒

# 将ISO8601格式的时间字符串转换为datetime对象
start_dt = iso8601.parse_date(startTime)
end_dt = iso8601.parse_date(endTime)

# 创建一个空列表来存储时间步
time_steps = []

# 当前时间设置为开始时间
current_dt = start_dt

# 循环添加时间步，直到达到或超过结束时间
while current_dt <= end_dt:
	# 将当前时间添加到列表中
	time_steps.append(current_dt.isoformat())

	# 计算下一个时间点
	current_dt += timedelta(milliseconds=interval)

# 创建一个字典，键名为'time'，值为时间步列表
time_dict = {'time': time_steps}
time_dict['time'] = [t.replace('+00:00', '') for t in time_dict['time']]

# 打印结果
print(time_dict)
df = pd.DataFrame(time_dict)

print(df)