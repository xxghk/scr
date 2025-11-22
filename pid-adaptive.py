import numpy as np
import pandas as pd


pd.set_option('display.width', None)  # 自动检测列宽
# 1.显示行列数
pd.set_option('display.max_columns', None)  # 显示所有列


kf1 = 40
kf2 = 10
mean = 30
max = 150
min = 0


# Generate 100 random numbers between 0 and 150
# list array
ori = []
for i in range(min, max):
    ori.append(i)


def fk(f):
    r = 0
    if abs(f - mean) > 5 and (f > mean):
        r = kf1 * (f - mean) / (max - mean)
    elif abs(f - mean) > 5 and (f < mean):
        r = kf2 * (f - mean) / (mean - min)
    else:
        r = 0
    return r


re1, re2 = [], []

for i in ori:
    re1.append(round(fk(i), 3))
    re2.append(round(fk(i), 0))

# print(re)

d = [ori, re1, re2]

# Create a DataFrame
df = pd.DataFrame({
    'origin': ori,
    'pid': re1,
    'xiang': re2
})

file_path = 'try.xlsx'

# Save the DataFrame to an Excel file
df.to_excel(file_path, index=False)
