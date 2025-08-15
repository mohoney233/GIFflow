#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
日志管理模块
Logger Manager Module
"""

import logging
import os
import sys
import traceback
import functools
from datetime import datetime
from typing import Optional, Callable, Any, Dict

class LoggerManager:
    """日志管理器"""
    
    def __init__(self, log_dir: str = "logs", app_name: str = "ImageClip"):
        """初始化日志管理器
        
        Args:
            log_dir: 日志目录
            app_name: 应用名称
        """
        self.log_dir = log_dir
        self.app_name = app_name
        self.logger = None
        self.setup_logger()
    
    def setup_logger(self):
        """设置日志器"""
        # 创建日志目录
        if not os.path.exists(self.log_dir):
            os.makedirs(self.log_dir)
        
        # 生成日志文件名（按日期）
        log_filename = f"{self.app_name}_{datetime.now().strftime('%Y%m%d')}.log"
        log_filepath = os.path.join(self.log_dir, log_filename)
        
        # 创建日志器
        self.logger = logging.getLogger(self.app_name)
        self.logger.setLevel(logging.DEBUG)
        
        # 避免重复添加处理器
        if self.logger.handlers:
            self.logger.handlers.clear()
        
        # 创建文件处理器
        file_handler = logging.FileHandler(log_filepath, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        
        # 创建控制台处理器 - 只显示WARNING及以上级别
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.WARNING)  # 只显示警告和错误
        
        # 创建格式化器
        file_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        # 简化控制台输出格式，只显示关键信息
        console_formatter = logging.Formatter(
            '[%(levelname)s] %(message)s'
        )
        
        # 设置格式化器
        file_handler.setFormatter(file_formatter)
        console_handler.setFormatter(console_formatter)
        
        # 添加处理器
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)
        
        self.info(f"日志系统初始化完成 - 日志文件: {log_filepath}")
    
    def debug(self, message: str, *args, **kwargs):
        """记录调试信息"""
        if self.logger:
            self.logger.debug(message, *args, **kwargs)
    
    def info(self, message: str, *args, **kwargs):
        """记录信息"""
        if self.logger:
            self.logger.info(message, *args, **kwargs)
    
    def info_console(self, message: str, *args, **kwargs):
        """记录重要信息到控制台（临时提升级别）"""
        if self.logger:
            # 使用简洁格式输出到控制台
            print(f"[INFO] {message}")
            self.logger.info(message, *args, **kwargs)
    
    def success(self, message: str, *args, **kwargs):
        """记录成功操作信息"""
        if self.logger:
            print(f"[SUCCESS] {message}")
            self.logger.info(f"[SUCCESS] {message}", *args, **kwargs)
    
    def warning(self, message: str, *args, **kwargs):
        """记录警告"""
        if self.logger:
            self.logger.warning(message, *args, **kwargs)
    
    def error(self, message: str, *args, **kwargs):
        """记录错误"""
        if self.logger:
            self.logger.error(message, *args, **kwargs)
    
    def error_with_trace(self, message: str, exception: Exception = None, show_console: bool = True):
        """记录错误并包含堆栈跟踪"""
        if self.logger:
            if show_console:
                print(f"[ERROR] {message}")
            
            # 记录到文件，包含详细堆栈信息
            if exception:
                self.logger.error(f"{message} - 异常类型: {type(exception).__name__}")
                self.logger.error(f"异常详情: {str(exception)}")
                self.logger.error(f"堆栈跟踪:\n{traceback.format_exc()}")
            else:
                self.logger.error(message)
                self.logger.error(f"当前堆栈:\n{''.join(traceback.format_stack())}")
    
    def operation_start(self, operation: str, details: str = ""):
        """记录操作开始"""
        message = f"开始执行: {operation}"
        if details:
            message += f" ({details})"
        print(f"[PROGRESS] {message}")
        self.logger.info(f"[OPERATION_START] {message}")
    
    def operation_end(self, operation: str, success: bool = True, details: str = "", duration: float = None):
        """记录操作结束"""
        status = "完成" if success else "失败"
        prefix = "[SUCCESS]" if success else "[ERROR]"
        message = f"{operation} - {status}"
        
        if duration:
            message += f" (耗时: {duration:.2f}秒)"
        if details:
            message += f" - {details}"
        
        print(f"{prefix} {message}")
        
        level = "INFO" if success else "ERROR"
        self.logger.log(getattr(logging, level), f"[OPERATION_END] {message}")
    
    def critical(self, message: str, *args, **kwargs):
        """记录严重错误"""
        if self.logger:
            self.logger.critical(message, *args, **kwargs)
    
    def exception(self, message: str, *args, **kwargs):
        """记录异常信息（包含堆栈跟踪）"""
        if self.logger:
            self.logger.exception(message, *args, **kwargs)
    
    def log_operation(self, operation: str, details: str = "", success: bool = True):
        """记录操作日志
        
        Args:
            operation: 操作名称
            details: 操作详情
            success: 是否成功
        """
        level = "INFO" if success else "ERROR"
        status = "成功" if success else "失败"
        message = f"操作: {operation} - {status}"
        if details:
            message += f" - 详情: {details}"
        
        if success:
            self.info(message)
        else:
            self.error(message)
    
    def log_image_operation(self, operation: str, image_info: dict, success: bool = True, error: str = ""):
        """记录图片操作日志
        
        Args:
            operation: 操作名称（如：打开文件、粘贴图片、保存图片等）
            image_info: 图片信息字典
            success: 是否成功
            error: 错误信息
        """
        details = []
        if image_info.get('format'):
            details.append(f"格式:{image_info['format']}")
        if image_info.get('size'):
            details.append(f"尺寸:{image_info['size']}")
        if image_info.get('is_animated'):
            details.append(f"动画:{image_info.get('frame_count', 0)}帧")
        if image_info.get('file_path'):
            details.append(f"文件:{os.path.basename(image_info['file_path'])}")
        
        details_str = " ".join(details)
        if error:
            details_str += f" 错误:{error}"
        
        self.log_operation(operation, details_str, success)
    
    def get_log_summary(self, days: int = 7) -> dict:
        """获取日志摘要
        
        Args:
            days: 统计天数
            
        Returns:
            日志摘要字典
        """
        summary = {
            'total_operations': 0,
            'successful_operations': 0,
            'failed_operations': 0,
            'image_operations': 0,
            'animation_operations': 0
        }
        
        try:
            # 这里可以实现日志文件分析逻辑
            # 目前返回基本结构
            pass
        except Exception as e:
            self.error(f"获取日志摘要失败: {e}")
        
        return summary

def track_operation(operation_name: str = None, show_progress: bool = False, critical: bool = False):
    """装饰器：自动追踪方法执行
    
    Args:
        operation_name: 操作名称，如果不提供则使用函数名
        show_progress: 是否显示进度信息
        critical: 是否为关键操作（失败时显示详细错误）
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            logger = get_logger()
            op_name = operation_name or func.__name__
            
            # 记录开始
            if show_progress:
                logger.operation_start(op_name)
            
            start_time = datetime.now()
            
            try:
                result = func(*args, **kwargs)
                
                # 记录成功
                duration = (datetime.now() - start_time).total_seconds()
                if show_progress:
                    logger.operation_end(op_name, success=True, duration=duration)
                elif critical:
                    logger.success(f"{op_name} 执行成功")
                
                return result
                
            except Exception as e:
                # 记录失败
                duration = (datetime.now() - start_time).total_seconds()
                error_msg = f"{op_name} 执行失败: {str(e)}"
                
                if critical or show_progress:
                    logger.error_with_trace(error_msg, e, show_console=True)
                    if show_progress:
                        logger.operation_end(op_name, success=False, details=str(e), duration=duration)
                else:
                    logger.error(error_msg)
                
                # 重新抛出异常，让上层处理
                raise e
        
        return wrapper
    return decorator

# 全局日志管理器实例
_logger_manager: Optional[LoggerManager] = None

def get_logger() -> LoggerManager:
    """获取全局日志管理器实例"""
    global _logger_manager
    if _logger_manager is None:
        _logger_manager = LoggerManager()
    return _logger_manager

def init_logger(log_dir: str = "logs", app_name: str = "ImageClip") -> LoggerManager:
    """初始化全局日志管理器"""
    global _logger_manager
    _logger_manager = LoggerManager(log_dir, app_name)
    return _logger_manager
