#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
图片剪切板编辑器 - 主应用程序
ImageClip Editor - Main Application
"""

import tkinter as tk
import customtkinter as ctk
from PIL import Image, ImageTk
import threading
import os

from .ui.main_window import MainWindow
from .core.clipboard_manager import ClipboardManager
from .utils.config import AppConfig
from .utils.resource_manager import get_app_icon

class ImageClipApp:
    """主应用程序类"""
    
    def __init__(self):
        """初始化应用程序"""
        self.config = AppConfig()
        self.clipboard_manager = ClipboardManager(self.config)  # 传递配置给clipboard_manager
        self.main_window = None
        
        # 设置应用图标路径
        self.icon_path = get_app_icon()
        
    def run(self):
        """运行应用程序"""
        try:
            # 创建主窗口
            self.main_window = MainWindow(
                config=self.config,
                clipboard_manager=self.clipboard_manager
            )
            
            # 设置窗口图标（如果存在）
            if self.icon_path and os.path.exists(self.icon_path):
                self.main_window.iconbitmap(self.icon_path)
            
            # 启动主循环
            self.main_window.mainloop()
            
        except Exception as e:
            # 记录错误到日志而不是控制台
            if hasattr(self, 'logger'):
                self.logger.error(f"应用程序运行错误: {e}")
            else:
                pass  # 静默处理启动早期错误
            raise
