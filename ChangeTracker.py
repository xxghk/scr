
from collections import deque
import numpy as np
from scipy.signal import find_peaks

from collections import deque
import numpy as np
from scipy.signal import find_peaks


from collections import deque
import numpy as np
from scipy.signal import find_peaks


"""
单基准值追踪，应用于单一目标值 UnifiedChangeTracker
单基准单目标追踪，应用于目标值 EnhancedChangeTracker
"""


class UnifiedChangeTracker:
    def __init__(self, window_size=20, target_base_value=100):
        """
        统一变化追踪器 - 整合两个版本的功能，提供高级模式识别和处理能力

        参数:
            window_size: 分析窗口大小
            target_base_value: 目标基准值
        """
        self.window_size = window_size
        self.target_base = target_base_value
        self.last_target = target_base_value

        # 数据窗口
        self.base_window = deque(maxlen=window_size)

        # 算法选择参数
        self.algorithm_preference = "auto"  # auto, wave, steep, mixed
        self.last_algorithm_used = None

        # 性能统计
        self.algorithm_stats = {"wave": 0, "steep": 0, "mixed": 0}

        # 波动模式检测参数
        self.slope_threshold = 0.3  # 判断趋势强弱的斜率阈值
        self.z_score_threshold = 2.0  # 判断陡峭变化的Z-Score阈值
        self.volatility_ratio_threshold = 0.1  # 波动率阈值（标准差/均值）

    def identify_volatility_pattern(self, new_value):
        """
        识别当前数据的波动模式（整合自UnifiedChangeTracker2）

        返回:
            pattern: 波动模式字符串
            confidence: 模式置信度
            metrics: 详细指标字典
        """
        if len(self.base_window) < 5:
            return "insufficient_data", 0.0, {}

        window_data = list(self.base_window)
        analysis_data = window_data[-10:] if len(window_data) >= 10 else window_data

        # 计算关键指标
        metrics = self._calculate_pattern_metrics(analysis_data, new_value)

        # 模式识别决策树
        pattern, confidence = self._pattern_decision_tree(metrics, analysis_data)

        return pattern, confidence, metrics

    def _calculate_pattern_metrics(self, data, new_value):
        """计算模式识别所需的各种指标"""
        try:
            metrics = {'mean': np.mean(data), 'std': np.std(data)}
    
            # 基本统计
            metrics['cv'] = metrics['std'] / metrics['mean'] if metrics['mean'] != 0 else 0  # 变异系数
    
            # 趋势指标
            x = np.arange(len(data))
            slope, intercept = np.polyfit(x, data, 1)
            metrics['slope'] = slope
            metrics['trend_strength'] = abs(slope) / (metrics['mean'] + 1e-8)
    
            # 突变指标
            recent_mean = np.mean(data[-3:]) if len(data) >= 3 else metrics['mean']
            recent_std = np.std(data[-3:]) if len(data) >= 3 else metrics['std']
            metrics['z_score'] = abs(new_value - recent_mean) / recent_std if recent_std != 0 else 0
    
            # 波动指标
            metrics['volatility_ratio'] = metrics['std'] / metrics['mean'] if metrics['mean'] != 0 else 0
    
            # 波峰波谷检测
            if len(data) >= 5:
                peaks, _ = find_peaks(data, prominence=metrics['std'] * 0.5)
                valleys, _ = find_peaks(-np.array(data), prominence=metrics['std'] * 0.5)
                metrics['peak_count'] = len(peaks)
                metrics['valley_count'] = len(valleys)
                metrics['complexity'] = len(peaks) + len(valleys)
            else:
                metrics['peak_count'] = 0
                metrics['valley_count'] = 0
                metrics['complexity'] = 0
    
            return metrics
        except Exception as e:
            print(f"Metrics Patten error:{e}")    

    def _pattern_decision_tree(self, metrics, data):
        """模式识别决策树"""
        slope = metrics['slope']
        trend_strength = metrics['trend_strength']
        z_score = metrics['z_score']
        volatility_ratio = metrics['volatility_ratio']
        complexity = metrics['complexity']

        # 决策逻辑
        if z_score > self.z_score_threshold:
            if slope > 0:
                confidence = min(z_score / 5.0, 1.0)  # 置信度基于Z-Score
                return "steep_rise", confidence
            else:
                confidence = min(z_score / 5.0, 1.0)
                return "steep_decline", confidence

        elif trend_strength > self.slope_threshold:
            if slope > 0:
                confidence = min(trend_strength / 0.5, 1.0)  # 置信度基于趋势强度
                return "stable_rise", confidence
            else:
                confidence = min(trend_strength / 0.5, 1.0)
                return "stable_decline", confidence

        elif volatility_ratio > self.volatility_ratio_threshold:
            if complexity >= 3:  # 多个波峰波谷
                confidence = min(complexity / 5.0, 1.0)
                return "complex_volatility", confidence
            else:
                confidence = min(volatility_ratio / 0.2, 1.0)
                return "volatile_fluctuation", confidence

        else:
            # 相对平稳，但可能有轻微趋势
            if abs(slope) > trend_strength * 0.5:
                if slope > 0:
                    return "slight_rise", 0.3
                else:
                    return "slight_decline", 0.3
            else:
                return "stable", 0.5

    def wave_based_processing(self, new_value, target_input):
        """
        波动导向的处理 (增强版本，结合两个类的优点)
        """
        if len(self.base_window) < 2:
            return target_input, {"algorithm": "wave", "reason": "初始数据不足"}

        # 计算波动因子
        window_data = list(self.base_window)
        current_mean = np.mean(window_data)
        current_std = np.std(window_data)

        if current_std == 0:
            volatility_factor = 0
        else:
            volatility_factor = (new_value - current_mean) / current_std

        # 应用波动效果
        adjustment = np.tanh(volatility_factor * 0.5) * 10
        new_target = self.target_base + adjustment

        return new_target, {
            "algorithm": "wave",
            "volatility_factor": volatility_factor,
            "adjustment": adjustment
        }

    def steep_based_processing(self, new_value, target_input):
        """
        陡峭变化导向的处理 (增强版本，结合两个类的优点)
        """
        if len(self.base_window) < 3:
            return target_input, {"algorithm": "steep", "reason": "初始数据不足"}

        # 检测陡峭变化类型和强度
        window_data = list(self.base_window)
        recent_data = window_data[-3:] if len(window_data) >= 3 else window_data

        # 计算变化强度
        changes = [recent_data[i] - recent_data[i - 1] for i in range(1, len(recent_data))]
        avg_change = np.mean(changes) if changes else 0
        change_intensity = abs(avg_change) / (np.mean(window_data) + 1e-8)

        # 根据变化强度应用调整
        if avg_change > 0:  # 上升趋势
            adjustment = change_intensity * 15
        else:  # 下降趋势
            adjustment = -change_intensity * 15

        new_target = target_input + adjustment

        return new_target, {
            "algorithm": "steep",
            "change_intensity": change_intensity,
            "adjustment": adjustment
        }

    def mixed_processing(self, new_value, target_input, pattern):
        """
        混合处理逻辑 (来自UnifiedChangeTracker2)
        """
        window_data = list(self.base_window)
        if not window_data:
            return target_input, {"algorithm": "mixed", "pattern": pattern, "reason": "数据不足"}

        # 根据不同模式应用不同权重的混合策略
        if pattern in ["stable_rise", "slight_rise"]:
            # 轻微上升趋势，结合温和的波动和趋势调整
            wave_target, wave_details = self.wave_based_processing(new_value, target_input)
            steep_target, steep_details = self.steep_based_processing(new_value, target_input)
            # 更偏向波动处理，但保留部分趋势
            new_target = 0.7 * wave_target + 0.3 * steep_target
            adjustment = new_target - target_input

        elif pattern in ["stable_decline", "slight_decline"]:
            # 轻微下降趋势
            wave_target, wave_details = self.wave_based_processing(new_value, target_input)
            steep_target, steep_details = self.steep_based_processing(new_value, target_input)
            new_target = 0.7 * wave_target + 0.3 * steep_target
            adjustment = new_target - target_input

        else:  # stable模式
            # 稳定模式，小幅调整
            current_mean = np.mean(window_data)
            adjustment = (new_value - current_mean) * 0.1
            new_target = target_input + adjustment

        return new_target, {
            "algorithm": "mixed",
            "pattern": pattern,
            "adjustment": adjustment
        }

    def apply_change(self, new_base_value, new_target_input, algorithm_preference="auto"):
        """
        统一的主入口函数 - 应用变化到目标数据

        参数:
            new_base_value: 新的基准值
            new_target_input: 目标输入值
            algorithm_preference: 算法偏好 ('auto', 'wave', 'steep', 'mixed')

        返回:
            new_target_value: 应用变化后的新目标值
            processing_info: 处理详细信息
        """
        # 更新数据窗口
        self.base_window.append(new_base_value)

        # 使用传入的偏好或类默认偏好
        if algorithm_preference is None:
            algorithm_preference = self.algorithm_preference

        # 识别波动模式
        pattern, confidence, metrics = self.identify_volatility_pattern(new_base_value)

        # 决定使用的算法
        if algorithm_preference == "auto":
            # 根据模式自动选择算法
            if pattern in ["steep_rise", "steep_decline"]:
                selected_algorithm = "steep"
            elif pattern in ["complex_volatility", "volatile_fluctuation"]:
                selected_algorithm = "wave"
            else:
                selected_algorithm = "mixed"
            selection_confidence = confidence
        else:
            # 使用指定的算法
            selected_algorithm = algorithm_preference
            selection_confidence = 1.0

        # 根据选择的算法进行处理
        if selected_algorithm == "wave":
            new_target, details = self.wave_based_processing(new_base_value, new_target_input)
        elif selected_algorithm == "steep":
            new_target, details = self.steep_based_processing(new_base_value, new_target_input)
        else:  # mixed
            new_target, details = self.mixed_processing(new_base_value, new_target_input, pattern)

        # 更新统计信息
        self.algorithm_stats[selected_algorithm] += 1
        self.last_algorithm_used = selected_algorithm

        # 根据模式确定平滑因子
        smoothing_factor = self._get_smoothing_factor(pattern, confidence)
        smoothed_target = (1 - smoothing_factor) * new_target + \
                          smoothing_factor * self.last_target

        self.last_target = smoothed_target

        # 添加模式到中文提示的映射
        pattern_to_hint = {
            "steep_rise": "陡峭上升",
            "steep_decline": "陡峭下降",
            "stable_rise": "稳定上升",
            "stable_decline": "稳定下降",
            "complex_volatility": "复杂波动",
            "volatile_fluctuation": "波动变化",
            "slight_rise": "轻微上升",
            "slight_decline": "轻微下降",
            "stable": "数据稳定",
            "insufficient_data": "数据不足"
        }

        # 获取当前模式的中文提示
        pattern_hint = pattern_to_hint.get(pattern, "未知模式")

        # 组装返回信息
        processing_info = {
            "algorithm_used": selected_algorithm,
            "selection_confidence": selection_confidence,
            "algorithm_preference": algorithm_preference,
            "pattern_detected": pattern,
            "pattern_confidence": round(confidence, 3),
            "pattern_hint": pattern_hint,  # 添加中文提示
            "pattern_metrics": {
                "trend_slope": round(metrics.get('slope', 0), 4),
                "volatility_ratio": round(metrics.get('volatility_ratio', 0), 4),
                "z_score": round(metrics.get('z_score', 0), 4),
                "peak_count": metrics.get('peak_count', 0),
                "valley_count": metrics.get('valley_count', 0)
            },
            "details": details,
            "smoothing_factor": smoothing_factor
        }

        return smoothed_target, processing_info

    def _get_smoothing_factor(self, pattern, confidence):
        """根据波动模式确定平滑因子 (来自UnifiedChangeTracker2)"""
        # 对于剧烈波动模式，使用较小的平滑因子（响应更快）
        if pattern in ["steep_rise", "steep_decline"]:
            return 0.2 + (1 - confidence) * 0.3  # 置信度越低，越平滑

        # 对于复杂波动，中等平滑
        elif pattern in ["complex_volatility", "volatile_fluctuation"]:
            return 0.4

        # 稳定趋势使用较大平滑因子
        else:
            return 0.6

    def get_best_performing_algorithm(self):
        """
        根据历史性能选择最佳算法 (来自UnifiedChangeTracker)
        """
        if all(count == 0 for count in self.algorithm_stats.values()):
            return "mixed"  # 默认选择
        return max(self.algorithm_stats.items(), key=lambda x: x[1])[0]

    def set_algorithm_preference(self, preference):
        """
        设置算法偏好 (来自UnifiedChangeTracker)
        """
        valid_preferences = ["auto", "wave", "steep", "mixed"]
        if preference in valid_preferences:
            self.algorithm_preference = preference
            return True
        return False


# 使用示例
def demo_unified_tracker():
    """演示整合后的统一变化追踪器的使用"""
    tracker = UnifiedChangeTracker(window_size=15, target_base_value=100)

    # 测试数据：包含不同类型变化的数据序列
    test_sequence = [
        10, 12, 14, 16, 18, 20,  # 稳定上升
        20, 18, 22, 19, 21, 20,  # 波动变化
        25, 30, 35, 40, 45, 50,  # 陡峭上升
        55, 50, 45, 40, 35, 30, 18,  # 陡峭下降
        50, 45, 55, 42, 58, 41  # 复杂波动
    ]

    print("循环 | 基准值 | 目标值 | 使用算法 | 选择置信度 | 模式置信度 | 中文提示 | 模式")
    print("-" * 100)

    for i, base_val in enumerate(test_sequence):
        target_input = 100

        # 使用自动算法选择
        new_target, info = tracker.apply_change(base_val, target_input)

        # 算法图标
        algorithm_icon = "🌊" if info["algorithm_used"] == "wave" else "📈" if info["algorithm_used"] == "steep" else "🔄"

        print(f"{i:2d}   | {base_val:6.1f} | {new_target:7.2f} | "
              f"{algorithm_icon}{info['algorithm_used']:5} | "
              f"{info['selection_confidence']:12.2f} | "
              f"{info['pattern_confidence']:11.2f} | "
              f"{info['pattern_hint']:8s} | "
              f"{info['pattern_detected']}")

        # 每6个循环显示一次统计信息
        if i % 6 == 5:
            print(f"算法统计: {tracker.algorithm_stats}")




class EnhancedChangeTracker:
    def __init__(self, window_size=20):
        """
        增强型变化追踪器 - 支持变动的target_base_value

        参数:
            window_size: 分析窗口大小
        """
        self.window_size = window_size

        # 数据窗口 - 同时跟踪基准值和目标值
        self.base_window = deque(maxlen=window_size)
        self.target_window = deque(maxlen=window_size)

        self.last_target = None

        # 算法选择参数
        self.algorithm_preference = "auto"  # auto, wave, steep, mixed, adaptive
        self.last_algorithm_used = None

        # 性能统计
        self.algorithm_stats = {"wave": 0, "steep": 0, "mixed": 0, "adaptive": 0}

        # 波动模式检测参数
        self.slope_threshold = 0.05  # 降低阈值，使用相对变化率而非绝对变化
        self.z_score_threshold = 2.0
        self.volatility_ratio_threshold = 0.1

        # 新增：关系分析参数
        self.correlation_threshold = 0.7  # base和target的相关性阈值
        self.adaptation_factor = 0.5  # 适应target变化的因子

    def identify_volatility_pattern(self, data_series, is_target=False):
        """
        识别数据序列的波动模式

        参数:
            data_series: 数据序列
            is_target: 是否为目标值序列
        """
        if len(data_series) < 5:
            return "insufficient_data", 0.0, {}

        # 使用最近的数据进行分析，避免历史数据影响当前判断
        recent_data = list(data_series)[-5:] if len(data_series) >= 5 else list(data_series)
        analysis_data = list(data_series)[-10:] if len(data_series) >= 10 else list(data_series)

        # 计算关键指标
        metrics = self._calculate_pattern_metrics(analysis_data, recent_data)

        # 模式识别决策树 - 可根据is_target调整阈值
        pattern, confidence = self._pattern_decision_tree(metrics, analysis_data, is_target)

        return pattern, confidence, metrics

    def _calculate_pattern_metrics(self, data, recent_data):
        """
        计算模式识别所需的各种指标
        改进：使用相对变化率而非绝对斜率
        """
        metrics = {}

        # 基础统计
        metrics['mean'] = np.mean(data)
        metrics['std'] = np.std(data)
        metrics['volatility_ratio'] = metrics['std'] / (metrics['mean'] + 1e-10)

        # 趋势分析 - 计算相对斜率（相对于均值的变化率）
        x = np.arange(len(data))
        slope_coefficients = np.polyfit(x, data, 1)
        absolute_slope = slope_coefficients[0]
        # 计算相对斜率（斜率相对于均值的百分比）
        metrics['slope'] = absolute_slope / (metrics['mean'] + 1e-10)

        # 最近数据的趋势分析
        if len(recent_data) > 1:
            x_recent = np.arange(len(recent_data))
            recent_slope_coefficients = np.polyfit(x_recent, recent_data, 1)
            recent_abs_slope = recent_slope_coefficients[0]
            recent_mean = np.mean(recent_data)
            metrics['recent_slope'] = recent_abs_slope / (recent_mean + 1e-10)
        else:
            metrics['recent_slope'] = 0

        # 峰值谷值分析
        peaks, _ = find_peaks(data)
        valleys, _ = find_peaks([-x for x in data])
        metrics['peak_count'] = len(peaks)
        metrics['valley_count'] = len(valleys)

        # 变化强度
        if len(data) > 1:
            metrics['avg_change'] = np.mean(np.abs(np.diff(data)))
            metrics['max_change'] = np.max(np.abs(np.diff(data)))
            # 计算相对变化率
            metrics['avg_rel_change'] = np.mean(np.abs(np.diff(data) / (np.array(data[:-1]) + 1e-10)))

        # Z-Score分析（相对于均值的偏离）
        if metrics['std'] > 0:
            metrics['z_scores'] = [(x - metrics['mean']) / metrics['std'] for x in data]
            metrics['max_z_score'] = np.max(np.abs(metrics['z_scores']))

        return metrics

    def _pattern_decision_tree(self, metrics, data, is_target=False):
        """
        基于指标的模式决策树
        改进：优先考虑最近数据的趋势，使用更合理的阈值
        """
        # 可根据is_target调整阈值
        slope_threshold = self.slope_threshold * (0.8 if is_target else 1.0)
        volatility_threshold = self.volatility_ratio_threshold * (1.2 if is_target else 1.0)

        # 使用最近数据的斜率进行判断，优先级高于整体斜率
        slope_to_use = metrics.get('recent_slope', metrics.get('slope', 0))

        # 陡峭上升/下降检测 - 使用更小的阈值
        if abs(slope_to_use) > slope_threshold * 10:
            if slope_to_use > 0:
                return "steep_rise", 0.9
            else:
                return "steep_decline", 0.9

        # 稳定上升/下降检测
        elif abs(slope_to_use) > slope_threshold * 2:
            if metrics['volatility_ratio'] < volatility_threshold:
                if slope_to_use > 0:
                    return "stable_rise", 0.8
                else:
                    return "stable_decline", 0.8
            else:
                if slope_to_use > 0:
                    return "slight_rise", 0.7
                else:
                    return "slight_decline", 0.7

        # 轻微上升/下降检测 - 新增更低阈值的判断
        elif abs(slope_to_use) > slope_threshold:
            if slope_to_use > 0:
                return "slight_rise", 0.6
            else:
                return "slight_decline", 0.6

        # 波动检测
        elif metrics['volatility_ratio'] > volatility_threshold * 2:
            if metrics.get('peak_count', 0) + metrics.get('valley_count', 0) > 4:
                return "complex_volatility", 0.85
            else:
                return "volatile_fluctuation", 0.8

        # 稳定检测
        else:
            # 检查最近数据是否真的稳定
            if len(data) >= 5:
                recent_mean = np.mean(data[-5:])
                recent_std = np.std(data[-5:])
                recent_variation = recent_std / (recent_mean + 1e-10)
                if recent_variation < 0.05:  # 最近数据非常稳定
                    return "stable", 0.95
            return "stable", 0.9

    def analyze_base_target_relationship(self):
        """
        分析基准值和目标值之间的关系
        """
        if len(self.base_window) < 5 or len(self.target_window) < 5:
            return {"correlation": 0, "relationship_type": "insufficient_data"}

        # 检查标准差是否为0，避免除以零错误
        base_std = np.std(self.base_window)
        target_std = np.std(self.target_window)

        # 如果任一序列的标准差为0，相关性无法计算
        if base_std == 0 or target_std == 0:
            # 计算简单的趋势关系
            base_data = list(self.base_window)
            target_data = list(self.target_window)

            # 计算基本统计和斜率
            base_mean = np.mean(base_data)
            target_mean = np.mean(target_data)

            # 使用最近数据计算斜率
            if len(base_data) > 1:
                x = np.arange(len(base_data))
                base_slope = np.polyfit(x, base_data, 1)[0]
                target_slope = np.polyfit(x, target_data, 1)[0]
            else:
                base_slope = 0
                target_slope = 0

            # 确定关系类型
            relationship_type = "neutral"
            if base_std == 0 and target_std == 0:
                relationship_type = "both_stable"
            elif base_std == 0:
                relationship_type = "base_stable"
            elif target_std == 0:
                relationship_type = "target_stable"

            return {
                "correlation": 0,
                "relationship_type": relationship_type,
                "base_slope": base_slope,
                "target_slope": target_slope
            }

        # 正常情况下计算相关性
        correlation = np.corrcoef(list(self.base_window), list(self.target_window))[0, 1]

        # 分析关系类型
        base_metrics = self._calculate_pattern_metrics(list(self.base_window), list(self.base_window)[-5:])
        target_metrics = self._calculate_pattern_metrics(list(self.target_window), list(self.target_window)[-5:])
        base_slope = base_metrics['slope']
        target_slope = target_metrics['slope']

        relationship_type = "neutral"
        if abs(correlation) > self.correlation_threshold:
            if base_slope * target_slope > 0:
                relationship_type = "positive_correlation"
            else:
                relationship_type = "negative_correlation"
        elif abs(target_slope) > abs(base_slope) * 2:
            relationship_type = "target_dominated"

        return {
            "correlation": correlation,
            "relationship_type": relationship_type,
            "base_slope": base_slope,
            "target_slope": target_slope
        }

    def wave_based_processing(self, new_value, target_input):
        """
        基于波动分析的处理逻辑
        """
        window_data = list(self.base_window)
        if not window_data:
            return target_input, {"algorithm": "wave", "reason": "数据不足"}

        # 计算波动指标
        mean_val = np.mean(window_data)
        std_val = np.std(window_data)

        # 如果有足够的数据，考虑最近变化
        if len(window_data) > 5:
            recent_mean = np.mean(window_data[-5:])
            trend_factor = 0.5 if (recent_mean - mean_val) / (mean_val + 1e-10) > 0.05 else 0.2
        else:
            trend_factor = 0.3

        # 计算与均值的偏差
        deviation = new_value - mean_val

        # 根据波动程度调整
        volatility_factor = min(1.0, std_val / (mean_val + 1e-10) * 2)

        # 应用调整
        adjustment = deviation * trend_factor * (1.0 - volatility_factor * 0.5)
        new_target = target_input + adjustment

        return new_target, {
            "algorithm": "wave",
            "mean": mean_val,
            "std": std_val,
            "deviation": deviation,
            "volatility_factor": volatility_factor,
            "adjustment": adjustment
        }

    def steep_based_processing(self, new_value, target_input):
        """
        基于陡峭变化的处理逻辑
        """
        window_data = list(self.base_window)
        if not window_data:
            return target_input, {"algorithm": "steep", "reason": "数据不足"}

        # 计算变化强度
        if len(window_data) > 1:
            recent_values = window_data[-5:] if len(window_data) >= 5 else window_data
            avg_change = np.mean(np.diff(recent_values))

            # 归一化变化强度
            current_mean = np.mean(window_data)
            change_intensity = abs(avg_change) / (current_mean + 1e-10)
            change_intensity = min(change_intensity, 0.5)  # 限制最大值
        else:
            change_intensity = 0

        # 根据变化强度应用调整
        if avg_change > 0:  # 上升趋势
            adjustment = change_intensity * 15
        else:  # 下降趋势
            adjustment = -change_intensity * 15

        new_target = target_input + adjustment

        return new_target, {
            "algorithm": "steep",
            "change_intensity": change_intensity,
            "adjustment": adjustment
        }

    def mixed_processing(self, new_value, target_input, pattern):
        """
        混合处理逻辑
        """
        window_data = list(self.base_window)
        if not window_data:
            return target_input, {"algorithm": "mixed", "pattern": pattern, "reason": "数据不足"}

        # 根据不同模式应用不同权重的混合策略
        if pattern in ["stable_rise", "slight_rise"]:
            # 轻微上升趋势，结合温和的波动和趋势调整
            wave_target, wave_details = self.wave_based_processing(new_value, target_input)
            steep_target, steep_details = self.steep_based_processing(new_value, target_input)
            # 更偏向波动处理，但保留部分趋势
            new_target = 0.7 * wave_target + 0.3 * steep_target
            adjustment = new_target - target_input

        elif pattern in ["stable_decline", "slight_decline"]:
            # 轻微下降趋势
            wave_target, wave_details = self.wave_based_processing(new_value, target_input)
            steep_target, steep_details = self.steep_based_processing(new_value, target_input)
            new_target = 0.7 * wave_target + 0.3 * steep_target
            adjustment = new_target - target_input

        else:  # stable模式
            # 稳定模式，小幅调整
            current_mean = np.mean(window_data)
            adjustment = (new_value - current_mean) * 0.1
            new_target = target_input + adjustment

        return new_target, {
            "algorithm": "mixed",
            "pattern": pattern,
            "adjustment": adjustment
        }

    def _get_smoothing_factor(self, pattern, confidence):
        """
        根据模式和置信度确定平滑因子
        """
        # 基础平滑因子映射
        base_smoothing = {
            "steep_rise": 0.2,
            "steep_decline": 0.2,
            "stable_rise": 0.4,
            "stable_decline": 0.4,
            "complex_volatility": 0.6,
            "volatile_fluctuation": 0.5,
            "slight_rise": 0.5,
            "slight_decline": 0.5,
            "stable": 0.7,
            "insufficient_data": 0.8
        }

        # 获取基础平滑因子
        smoothing = base_smoothing.get(pattern, 0.5)

        # 根据置信度调整
        # 置信度越高，平滑因子越小（越相信当前模式）
        smoothing = smoothing * (1 - confidence * 0.3)

        # 确保在合理范围内
        return max(0.1, min(0.9, smoothing))

    def adaptive_processing(self, new_base_value, new_target_input, base_pattern, target_pattern, relationship):
        """
        自适应处理逻辑 - 根据base和target的关系动态调整
        """
        # 获取关系信息
        correlation = relationship.get("correlation", 0)
        relationship_type = relationship.get("relationship_type", "neutral")

        # 基础调整（基于base变化）
        base_mean = np.mean(self.base_window) if self.base_window else new_base_value
        base_adjustment = (new_base_value - base_mean) * 0.1

        # 目标趋势调整
        if self.target_window:
            target_mean = np.mean(self.target_window)
            target_trend_factor = 0.2 if abs(relationship.get("target_slope", 0)) > 0.1 else 0.05
            target_adjustment = (new_target_input - target_mean) * target_trend_factor
        else:
            target_adjustment = 0

        # 根据关系类型调整权重
        if relationship_type == "positive_correlation":
            # 正相关：base和target同向变化
            final_adjustment = base_adjustment * 0.7 + target_adjustment * 0.3
        elif relationship_type == "negative_correlation":
            # 负相关：base和target反向变化
            final_adjustment = -base_adjustment * 0.7 + target_adjustment * 0.3
        elif relationship_type == "target_dominated":
            # 目标主导：优先跟随target变化
            final_adjustment = base_adjustment * 0.3 + target_adjustment * 0.7
        else:
            # 中性：平衡考虑
            final_adjustment = base_adjustment * 0.5 + target_adjustment * 0.5

        # 计算新目标值
        new_target = new_target_input + final_adjustment

        return new_target, {
            "algorithm": "adaptive",
            "relationship": relationship_type,
            "correlation": correlation,
            "base_adjustment": base_adjustment,
            "target_adjustment": target_adjustment,
            "final_adjustment": final_adjustment
        }

    def _get_adaptive_smoothing_factor(self, base_pattern, target_pattern, relationship):
        """
        根据base和target的模式动态确定平滑因子
        """
        # 基础平滑因子
        base_smoothing = {
            "steep_rise": 0.2,
            "steep_decline": 0.2,
            "stable_rise": 0.4,
            "stable_decline": 0.4,
            "complex_volatility": 0.6,
            "volatile_fluctuation": 0.5,
            "slight_rise": 0.5,
            "slight_decline": 0.5,
            "stable": 0.7,
            "insufficient_data": 0.8
        }.get(base_pattern, 0.5)

        # 目标平滑因子
        target_smoothing = {
            "steep_rise": 0.1,
            "steep_decline": 0.1,
            "stable_rise": 0.3,
            "stable_decline": 0.3,
            "complex_volatility": 0.7,
            "volatile_fluctuation": 0.6,
            "slight_rise": 0.4,
            "slight_decline": 0.4,
            "stable": 0.8,
            "insufficient_data": 0.9
        }.get(target_pattern, 0.5)

        # 根据关系调整
        relationship_factor = 0.5
        if relationship.get("relationship_type") == "target_dominated":
            relationship_factor = 0.7  # 更多权重给target平滑
        elif abs(relationship.get("correlation", 0)) > self.correlation_threshold:
            relationship_factor = 0.3  # 更多权重给base平滑

        # 计算最终平滑因子
        smoothing_factor = (1 - relationship_factor) * base_smoothing + relationship_factor * target_smoothing

        # 确保在合理范围内
        return max(0.1, min(0.9, smoothing_factor))

    def apply_change(self, new_base_value, new_target_input, algorithm_preference=None):
        """
        统一的主入口函数 - 应用变化到目标数据
        """
        # 更新数据窗口
        self.base_window.append(new_base_value)
        self.target_window.append(new_target_input)

        # 使用传入的偏好或类默认偏好
        if algorithm_preference is None:
            algorithm_preference = self.algorithm_preference

        # 识别波动模式
        base_pattern, base_confidence, base_metrics = self.identify_volatility_pattern(self.base_window,
                                                                                       is_target=False)
        target_pattern, target_confidence, target_metrics = self.identify_volatility_pattern(self.target_window,
                                                                                             is_target=True)

        # 分析base和target的关系
        relationship = self.analyze_base_target_relationship()

        # 决定使用的算法
        if algorithm_preference == "auto":
            # 增强的自动算法选择逻辑
            if relationship.get("relationship_type") == "target_dominated" or target_pattern in ["steep_rise",
                                                                                                 "steep_decline"]:
                # 目标值主导或目标值剧烈变化时，使用自适应算法
                selected_algorithm = "adaptive"
            elif base_pattern in ["steep_rise", "steep_decline"]:
                selected_algorithm = "steep"
            elif base_pattern in ["complex_volatility", "volatile_fluctuation"]:
                selected_algorithm = "wave"
            else:
                selected_algorithm = "mixed"
            selection_confidence = min(base_confidence, target_confidence)
        else:
            # 使用指定的算法
            selected_algorithm = algorithm_preference
            selection_confidence = 1.0

        # 根据选择的算法进行处理
        if selected_algorithm == "wave":
            new_target, details = self.wave_based_processing(new_base_value, new_target_input)
        elif selected_algorithm == "steep":
            new_target, details = self.steep_based_processing(new_base_value, new_target_input)
        elif selected_algorithm == "mixed":
            new_target, details = self.mixed_processing(new_base_value, new_target_input, base_pattern)
        else:  # adaptive
            # 使用新增的自适应处理
            new_target, details = self.adaptive_processing(
                new_base_value, new_target_input, base_pattern, target_pattern, relationship
            )

        # 更新统计信息
        self.algorithm_stats[selected_algorithm] += 1
        self.last_algorithm_used = selected_algorithm

        # 根据base和target模式确定平滑因子
        if selected_algorithm == "adaptive":
            smoothing_factor = self._get_adaptive_smoothing_factor(base_pattern, target_pattern, relationship)
        else:
            # 保留原有的平滑因子逻辑
            smoothing_factor = self._get_smoothing_factor(base_pattern, base_confidence)

        # 应用平滑（如果有历史target值）
        if self.last_target is not None:
            smoothed_target = (1 - smoothing_factor) * new_target + smoothing_factor * self.last_target
        else:
            smoothed_target = new_target

        self.last_target = smoothed_target

        # 添加模式到中文提示的映射
        pattern_to_hint = {
            "steep_rise": "陡峭上升",
            "steep_decline": "陡峭下降",
            "stable_rise": "稳定上升",
            "stable_decline": "稳定下降",
            "complex_volatility": "复杂波动",
            "volatile_fluctuation": "波动变化",
            "slight_rise": "轻微上升",
            "slight_decline": "轻微下降",
            "stable": "数据稳定",
            "insufficient_data": "数据不足"
        }

        # 获取当前模式的中文提示
        base_hint = pattern_to_hint.get(base_pattern, "未知模式")
        target_hint = pattern_to_hint.get(target_pattern, "未知模式")

        # 关系提示
        relationship_to_hint = {
            "positive_correlation": "正相关",
            "negative_correlation": "负相关",
            "target_dominated": "目标主导",
            "neutral": "无明显关系",
            "insufficient_data": "数据不足"
        }
        relationship_hint = relationship_to_hint.get(relationship.get("relationship_type"), "未知关系")

        # 组装返回信息
        processing_info = {
            "algorithm_used": selected_algorithm,
            "selection_confidence": selection_confidence,
            "algorithm_preference": algorithm_preference,
            "base_pattern": base_pattern,
            "base_hint": base_hint,
            "target_pattern": target_pattern,
            "target_hint": target_hint,
            "relationship": relationship.get("relationship_type"),
            "relationship_hint": relationship_hint,
            "correlation": round(relationship.get("correlation", 0), 3),
            "base_metrics": {
                "trend_slope": round(base_metrics.get('slope', 0), 4),
                "volatility_ratio": round(base_metrics.get('volatility_ratio', 0), 4),
                "peak_count": base_metrics.get('peak_count', 0)
            },
            "target_metrics": {
                "trend_slope": round(target_metrics.get('slope', 0), 4),
                "volatility_ratio": round(target_metrics.get('volatility_ratio', 0), 4),
                "peak_count": target_metrics.get('peak_count', 0)
            },
            "details": details,
            "smoothing_factor": smoothing_factor
        }

        return smoothed_target, processing_info



# 丰富的测试数据：包含多种模式和变化类型
test_sequence = [
    # 1. 初始稳定期
    10, 10, 10, 10, 10, 10,
    # 2. 轻微上升
    11, 12, 13, 14, 15, 16,
    # 3. 小幅波动
    16, 15, 17, 16, 17, 16,
    # 4. 稳定上升
    17, 18, 19, 20, 21, 22, 23, 24,
    # 5. 中等幅度波动
    25, 22, 26, 23, 27, 24, 26, 23,
    # 6. 陡峭上升
    24, 28, 32, 36, 40, 44, 48,
    # 7. 大幅波动
    50, 40, 60, 35, 65, 30, 70,
    # 8. 陡峭下降
    65, 60, 55, 50, 45, 40, 35, 30,
    # 9. 快速变化
    30, 45, 25, 50, 20, 55,
    # 10. 稳定下降
    50, 48, 46, 44, 42, 40, 38, 36,
    # 11. 缓慢恢复
    37, 38, 39, 40, 41, 42,
    # 12. 复杂波动（模拟实际环境中的不规则变化）
    43, 41, 45, 39, 47, 42, 46, 44, 48, 43,
    # 13. 长时间稳定
    45, 45, 45, 45, 45, 45, 45,
    # 14. 小幅上升后波动
    46, 47, 48, 47, 49, 48, 50, 49,
    # 15. 阶梯式变化
    50, 50, 50, 55, 55, 55, 60, 60, 60
]


def demo_enhanced_tracker():
    """
    演示增强型变化追踪器的使用 - 支持变动的target_base_value
    """
    tracker = EnhancedChangeTracker(window_size=15)

    # 测试数据：同时包含变动的base和target
    # 测试数据：同时包含变动的base和target，包含更多组合模式
    base_sequence = [
        10, 12, 14, 16, 18, 20,  # 稳定上升
        20, 20, 20, 20, 20, 20,  # 稳定不变
        25, 30, 35, 40, 45, 50,  # 陡峭上升
        50, 48, 46, 44, 42, 40,  # 稳定下降
        35, 40, 45, 50, 55, 60,  # 基准值上升 + 目标值下降的准备
        60, 65, 70, 75, 80, 85,  # 基准值继续上升
        85, 83, 87, 84, 86, 85,  # 小幅波动
        80, 75, 70, 65, 60, 55,  # 陡峭下降
        55, 58, 56, 60, 57, 62,  # 中等波动
        62, 60, 58, 56, 54, 52,  # 缓慢下降
        50, 52, 54, 56, 58, 60,  # 缓慢上升
        60, 50, 70, 40, 80, 30  # 剧烈波动
    ]

    # 模拟变动的target输入，特别加入基准值上升而目标值下降的情况
    target_sequence = [
        100, 105, 110, 115, 120, 125,  # 稳定上升
        125, 123, 127, 124, 126, 125,  # 小幅波动
        180, 175, 170, 165, 160, 155,  # 基准值上升，目标值下降（关键组合1）
        150, 145, 140, 135, 130, 125,  # 稳定下降
        125, 120, 115, 110, 105, 100,  # 基准值上升，目标值继续下降（关键组合2）
        100, 95, 90, 85, 80, 75,  # 基准值上升，目标值大幅下降（关键组合3）
        75, 78, 76, 80, 77, 82,  # 目标值开始回升
        85, 90, 95, 100, 105, 110,  # 目标值稳定上升
        110, 108, 112, 109, 111, 110,  # 目标值平稳波动
        110, 115, 120, 125, 130, 135,  # 基准值下降，目标值上升（组合4）
        135, 133, 137, 134, 136, 135,  # 小幅波动
        135, 140, 135, 145, 130, 150  # 剧烈波动
    ]
    print("循环 | 基准值 | 目标输入 | 处理后目标 | 算法 | 基准模式 | 目标模式 | 关系")
    print("-" * 100)

    for i, (base_val, target_val) in enumerate(zip(base_sequence, target_sequence)):
        new_target, info = tracker.apply_change(base_val, target_val, algorithm_preference="auto")

        print(f"{i:4d} | {base_val:6.2f} | {target_val:9.2f} | {new_target:11.2f} | "
              f"{info['algorithm_used']:8s} | {info['base_hint']:8s} | {info['target_hint']:8s} | "
              f"{info['relationship_hint']:8s}")


if __name__ == "__main__":
    demo_unified_tracker()

    # 运行演示
    demo_enhanced_tracker()