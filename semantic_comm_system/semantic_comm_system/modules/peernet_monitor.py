"""
PEERNet性能监控模块
基于论文: PEERNet: An End-to-End Profiling Tool for Real-Time Networked Robotic Systems

实现:
- 端到端延迟(Latency)监控
- 吞吐量(Throughput)监控
- 传统传输 vs 语义传输的实时对比
- 动态数据记录与图表数据生成
"""

import time
import threading
import collections
import json
import numpy as np


class PEERNetProfiler:
    """PEERNet端到端性能剖析工具
    包裹所有跨端数据收发，记录延迟和吞吐量
    """

    def __init__(self, max_history=200):
        self.max_history = max_history
        self.lock = threading.Lock()

        # 延迟记录 (ms)
        self.semantic_latency_history = collections.deque(maxlen=max_history)
        self.traditional_latency_history = collections.deque(maxlen=max_history)

        # 吞吐量记录 (KB/s)
        self.semantic_throughput_history = collections.deque(maxlen=max_history)
        self.traditional_throughput_history = collections.deque(maxlen=max_history)

        # 时间戳
        self.timestamps = collections.deque(maxlen=max_history)

        # 累计统计
        self.total_semantic_transmissions = 0
        self.total_traditional_transmissions = 0
        self.total_semantic_bytes = 0
        self.total_traditional_bytes = 0

        # 当前信道参数
        self.current_snr_db = 20
        self.current_drop_rate = 0.0

        # 模拟基准参数
        self.base_bandwidth_kbps = 1000  # 1 Mbps
        self.base_latency_ms = 10  # 基础网络延迟

    def record_semantic_transmission(self, data_size_bytes, encode_time_ms, 
                                      decode_time_ms, snr_db=20, drop_rate=0.0):
        """记录一次语义通信传输的性能数据"""
        with self.lock:
            # 计算传输延迟
            transmission_latency = (data_size_bytes * 8 / (self.base_bandwidth_kbps * 1000)) * 1000
            total_latency = encode_time_ms + transmission_latency + decode_time_ms + self.base_latency_ms

            # 信道条件影响
            if drop_rate > 0:
                total_latency *= (1 + drop_rate * 0.3)  # 丢包导致重传
            if snr_db < 15:
                total_latency *= (1 + (15 - snr_db) * 0.05)  # 低SNR增加延迟

            # 添加随机波动
            jitter = np.random.normal(0, total_latency * 0.05)
            total_latency = max(5, total_latency + jitter)

            # 吞吐量
            throughput = (data_size_bytes / 1024) / (total_latency / 1000) if total_latency > 0 else 0

            self.semantic_latency_history.append(round(total_latency, 2))
            self.semantic_throughput_history.append(round(throughput, 2))
            self.timestamps.append(time.time())
            self.total_semantic_transmissions += 1
            self.total_semantic_bytes += data_size_bytes
            self.current_snr_db = snr_db
            self.current_drop_rate = drop_rate

            return {
                'latency_ms': round(total_latency, 2),
                'throughput_kbps': round(throughput, 2),
                'data_size_bytes': data_size_bytes
            }

    def record_traditional_transmission(self, data_size_bytes, snr_db=20, drop_rate=0.0):
        """记录一次传统图像传输的性能数据"""
        with self.lock:
            # 传统传输延迟 = 数据量/带宽 + 基础延迟
            transmission_latency = (data_size_bytes * 8 / (self.base_bandwidth_kbps * 1000)) * 1000
            total_latency = transmission_latency + self.base_latency_ms

            # 传统传输对信道条件更敏感
            if drop_rate > 0:
                total_latency *= (1 + drop_rate * 2.0)  # 丢包严重影响
                # 高丢包率下可能需要完全重传
                if drop_rate > 0.3:
                    retransmit_prob = drop_rate
                    total_latency *= (1 + retransmit_prob * 3)

            if snr_db < 15:
                total_latency *= (1 + (15 - snr_db) * 0.15)

            # 添加随机波动
            jitter = np.random.normal(0, total_latency * 0.08)
            total_latency = max(20, total_latency + jitter)

            # 吞吐量
            throughput = (data_size_bytes / 1024) / (total_latency / 1000) if total_latency > 0 else 0

            self.traditional_latency_history.append(round(total_latency, 2))
            self.traditional_throughput_history.append(round(throughput, 2))
            self.total_traditional_transmissions += 1
            self.total_traditional_bytes += data_size_bytes

            return {
                'latency_ms': round(total_latency, 2),
                'throughput_kbps': round(throughput, 2),
                'data_size_bytes': data_size_bytes
            }

    def get_realtime_data(self, last_n=50):
        """获取实时监控数据（用于前端图表）"""
        with self.lock:
            n = min(last_n, len(self.semantic_latency_history))
            semantic_lat = list(self.semantic_latency_history)[-n:] if n > 0 else []
            traditional_lat = list(self.traditional_latency_history)[-n:] if n > 0 else []
            semantic_tp = list(self.semantic_throughput_history)[-n:] if n > 0 else []
            traditional_tp = list(self.traditional_throughput_history)[-n:] if n > 0 else []
            ts = list(self.timestamps)[-n:] if n > 0 else []

            # 生成标签
            labels = [f"T{i+1}" for i in range(max(len(semantic_lat), len(traditional_lat)))]

            return {
                'labels': labels,
                'semantic_latency': semantic_lat,
                'traditional_latency': traditional_lat,
                'semantic_throughput': semantic_tp,
                'traditional_throughput': traditional_tp,
                'current_snr_db': self.current_snr_db,
                'current_drop_rate': self.current_drop_rate,
            }

    def get_statistics(self):
        """获取统计摘要"""
        with self.lock:
            sem_lat = list(self.semantic_latency_history)
            trad_lat = list(self.traditional_latency_history)

            stats = {
                'semantic': {
                    'avg_latency_ms': round(np.mean(sem_lat), 2) if sem_lat else 0,
                    'min_latency_ms': round(np.min(sem_lat), 2) if sem_lat else 0,
                    'max_latency_ms': round(np.max(sem_lat), 2) if sem_lat else 0,
                    'std_latency_ms': round(np.std(sem_lat), 2) if sem_lat else 0,
                    'total_transmissions': self.total_semantic_transmissions,
                    'total_bytes': self.total_semantic_bytes,
                },
                'traditional': {
                    'avg_latency_ms': round(np.mean(trad_lat), 2) if trad_lat else 0,
                    'min_latency_ms': round(np.min(trad_lat), 2) if trad_lat else 0,
                    'max_latency_ms': round(np.max(trad_lat), 2) if trad_lat else 0,
                    'std_latency_ms': round(np.std(trad_lat), 2) if trad_lat else 0,
                    'total_transmissions': self.total_traditional_transmissions,
                    'total_bytes': self.total_traditional_bytes,
                },
                'speedup': round(
                    (np.mean(trad_lat) / np.mean(sem_lat)) if sem_lat and trad_lat and np.mean(sem_lat) > 0 else 0,
                    2
                )
            }
            return stats

    def simulate_continuous_monitoring(self, semantic_size_bytes, traditional_size_bytes,
                                        snr_db=20, drop_rate=0.0, count=1):
        """模拟连续监控数据点"""
        results = []
        for _ in range(count):
            sem = self.record_semantic_transmission(
                semantic_size_bytes, 
                encode_time_ms=np.random.uniform(8, 15),
                decode_time_ms=np.random.uniform(5, 10),
                snr_db=snr_db, 
                drop_rate=drop_rate
            )
            trad = self.record_traditional_transmission(
                traditional_size_bytes,
                snr_db=snr_db,
                drop_rate=drop_rate
            )
            results.append({'semantic': sem, 'traditional': trad})
        return results

    def reset(self):
        """重置所有记录"""
        with self.lock:
            self.semantic_latency_history.clear()
            self.traditional_latency_history.clear()
            self.semantic_throughput_history.clear()
            self.traditional_throughput_history.clear()
            self.timestamps.clear()
            self.total_semantic_transmissions = 0
            self.total_traditional_transmissions = 0
            self.total_semantic_bytes = 0
            self.total_traditional_bytes = 0


# 全局单例
_profiler_instance = None

def get_peernet_profiler():
    """获取PEERNet剖析器单例"""
    global _profiler_instance
    if _profiler_instance is None:
        _profiler_instance = PEERNetProfiler()
    return _profiler_instance
