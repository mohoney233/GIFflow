#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
图片剪切板编辑器 - 主程序入口
ImageClip Editor - Main Entry Point

作者: 免费软件 请勿收费
版本: 1.0.0
"""

import os
import sys
import tkinter as tk
from tkinter import messagebox

# 添加项目根目录到Python路径
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

try:
    import customtkinter as ctk
    from src.app import ImageClipApp
    from src.utils.requirements_check import check_requirements
    from src.core.logger_manager import init_logger
except ImportError as e:
    messagebox.showerror(
        "依赖缺失", 
        f"缺少必要的依赖包:\n{e}\n\n请运行 pip install -r requirements.txt 安装依赖"
    )
    sys.exit(1)

def main():
    """主程序入口"""
    try:
        # 初始化日志系统
        logger = init_logger()
        logger.info("=== GIFflow 启动 ===")
        logger.info(f"Python版本: {sys.version}")
        logger.info(f"工作目录: {current_dir}")
        
        # 检查依赖
        logger.info("开始检查依赖包")
        if not check_requirements():
            logger.error("依赖检查失败")
            return
        logger.info("依赖检查完成")
        
        # 设置CustomTkinter外观模式
        ctk.set_appearance_mode("dark")  # 暗色主题
        ctk.set_default_color_theme("blue")  # 蓝色主题
        logger.info("UI主题设置完成")
        
        # 创建并运行应用
        logger.info("开始创建应用实例")
        app = ImageClipApp()
        logger.info("应用创建成功，开始运行")
        app.run()
        
    except Exception as e:
        error_msg = f"程序启动失败: {e}"
        print(error_msg)  # 确保错误信息能输出到控制台
        messagebox.showerror("启动错误", error_msg)
        sys.exit(1)

if __name__ == "__main__":
    main()
