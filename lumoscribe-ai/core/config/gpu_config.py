#!/usr/bin/env python3
"""
GPU加速配置
支持CUDA和OpenCL加速的文档处理
"""

import os
import logging
from typing import Optional, Dict, Any
from pathlib import Path

try:
    import torch
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False

try:
    import cupy as cp
    CUPY_AVAILABLE = True
except ImportError:
    CUPY_AVAILABLE = False

try:
    import numba
    NUMBA_AVAILABLE = True
except ImportError:
    NUMBA_AVAILABLE = False


class GPUConfig:
    """GPU加速配置类"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.gpu_available = False
        self.gpu_type = None
        self.gpu_memory = None
        self.gpu_count = 0
        self.cuda_available = False
        self.opencl_available = False
        
        # 检测GPU可用性
        self._detect_gpu()
    
    def _detect_gpu(self):
        """检测GPU可用性"""
        try:
            # 检测CUDA
            if TORCH_AVAILABLE and torch.cuda.is_available():
                self.cuda_available = True
                self.gpu_type = "CUDA"
                self.gpu_count = torch.cuda.device_count()
                self.gpu_memory = torch.cuda.get_device_properties(0).total_memory / 1024**3  # GB
                self.gpu_available = True
                self.logger.info(f"检测到CUDA GPU: {self.gpu_count}个设备，总内存: {self.gpu_memory:.1f}GB")
                return
            
            # 检测其他GPU加速库
            if CUPY_AVAILABLE:
                self.gpu_available = True
                self.gpu_type = "CuPy"
                self.gpu_count = 1
                self.logger.info("检测到CuPy GPU加速支持")
                return
            
            if NUMBA_AVAILABLE:
                self.gpu_available = True
                self.gpu_type = "Numba"
                self.gpu_count = 1
                self.logger.info("检测到Numba GPU加速支持")
                return
            
            self.logger.info("未检测到GPU加速支持，将使用CPU处理")
            
        except Exception as e:
            self.logger.warning(f"GPU检测失败: {e}")
    
    def get_gpu_info(self) -> Dict[str, Any]:
        """获取GPU信息"""
        return {
            "gpu_available": self.gpu_available,
            "gpu_type": self.gpu_type,
            "gpu_count": self.gpu_count,
            "gpu_memory": self.gpu_memory,
            "cuda_available": self.cuda_available,
            "torch_available": TORCH_AVAILABLE,
            "cupy_available": CUPY_AVAILABLE,
            "numba_available": NUMBA_AVAILABLE
        }
    
    def enable_gpu_acceleration(self) -> bool:
        """启用GPU加速"""
        if not self.gpu_available:
            self.logger.warning("GPU不可用，无法启用GPU加速")
            return False
        
        try:
            # 设置环境变量启用GPU
            if self.cuda_available:
                os.environ["CUDA_VISIBLE_DEVICES"] = "0"
                os.environ["TORCH_CUDA_ARCH_LIST"] = "7.5,8.0,8.6"  # 支持的CUDA架构
                
                # 设置PyTorch内存分配策略
                torch.cuda.empty_cache()
                torch.backends.cudnn.benchmark = True
                torch.backends.cudnn.deterministic = False
                
                self.logger.info("CUDA GPU加速已启用")
                return True
            
            elif CUPY_AVAILABLE:
                # CuPy设置
                cp.cuda.Device(0).use()
                self.logger.info("CuPy GPU加速已启用")
                return True
            
            elif NUMBA_AVAILABLE:
                # Numba设置
                from numba import cuda
                if cuda.is_available():
                    self.logger.info("Numba GPU加速已启用")
                    return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"启用GPU加速失败: {e}")
            return False
    
    def get_optimal_batch_size(self, base_size: int = 32) -> int:
        """根据GPU内存获取最优批处理大小"""
        if not self.gpu_available or not self.gpu_memory:
            return base_size
        
        # 根据GPU内存调整批处理大小
        if self.gpu_memory >= 16:  # 16GB+
            return base_size * 4
        elif self.gpu_memory >= 8:  # 8GB+
            return base_size * 2
        elif self.gpu_memory >= 4:  # 4GB+
            return base_size
        else:  # <4GB
            return max(base_size // 2, 8)
    
    def optimize_for_gpu(self, enable: bool = True):
        """为GPU优化处理参数"""
        if not enable or not self.gpu_available:
            return {
                "use_gpu": False,
                "batch_size": 16,
                "num_workers": 4
            }
        
        batch_size = self.get_optimal_batch_size()
        
        return {
            "use_gpu": True,
            "gpu_type": self.gpu_type,
            "batch_size": batch_size,
            "num_workers": min(8, os.cpu_count()),
            "pin_memory": self.cuda_available,
            "non_blocking": self.cuda_available
        }


# 全局GPU配置实例
gpu_config = GPUConfig()


def get_gpu_config() -> GPUConfig:
    """获取GPU配置实例"""
    return gpu_config


def enable_gpu_if_available() -> bool:
    """如果GPU可用则启用GPU加速"""
    return gpu_config.enable_gpu_acceleration()


def get_gpu_optimized_params() -> Dict[str, Any]:
    """获取GPU优化参数"""
    return gpu_config.optimize_for_gpu()