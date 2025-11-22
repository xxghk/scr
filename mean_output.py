# *-coding: utf-8 -*-
# Author: LANEJOU
# created: 2025/11/05

from collections import deque
import numpy as np



class EWMA_SMOOTHED:
    def __init__(self, alpha=0.5):
        self.alpha = alpha
        self.smoothed_value = None

    def update(self, new_value):
        if self.smoothed_value is None:
            self.smoothed_value = new_value
        else:
            self.smoothed_value = self.alpha * new_value + (1 - self.alpha) * self.smoothed_value
        return self.smoothed_value




class MEDIAN_SMOOTHED:
    def __init__(self, max_length=3):
        self.smoothed_value_his = deque(maxlen=max_length)
        self.smoothed_value = None

    def update(self, new_value):
        if self.smoothed_value is None:
            self.smoothed_value = new_value
        else:
            self.smoothed_value_his.append(new_value)
            self.smoothed_value = np.median(list(self.smoothed_value_his))

        return self.smoothed_value
