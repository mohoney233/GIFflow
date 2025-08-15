#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
资源路径管理器
Resource path manager for both development and packaged environments
"""

import os
import sys
from pathlib import Path

def get_resource_path(relative_path):
    """获取资源文件的绝对路径，支持开发环境和打包环境"""
    try:
        # PyInstaller打包后的临时目录
        base_path = sys._MEIPASS
    except Exception:
        # 开发环境，从当前文件位置找到项目根目录
        current_file = os.path.abspath(__file__)
        # src/utils/resource_manager.py -> src/utils -> src -> 项目根目录
        base_path = os.path.dirname(os.path.dirname(os.path.dirname(current_file)))
    
    return os.path.join(base_path, relative_path)

def get_icon_path():
    """获取程序图标路径 (.ico)"""
    return get_resource_path("ico_image.ico")

def get_icon_image_path():
    """获取图标图片路径 (.png)"""
    return get_resource_path("ico_image.png")

def get_app_icon():
    """获取应用图标路径，用于窗口标题栏"""
    icon_path = get_icon_path()
    if os.path.exists(icon_path):
        return icon_path
    return None

def get_about_icon():
    """获取关于对话框中的图标图片路径"""
    icon_path = get_icon_image_path()
    if os.path.exists(icon_path):
        return icon_path
    return None

# 调试函数
def debug_paths():
    """调试输出所有路径信息"""
    print("[RESOURCE DEBUG] 资源路径调试信息:")
    print(f"  - 基础路径: {get_resource_path('')}")
    print(f"  - 程序图标: {get_icon_path()}")
    print(f"  - 图标图片: {get_icon_image_path()}")
    print(f"  - 图标存在: ico={os.path.exists(get_icon_path())}, png={os.path.exists(get_icon_image_path())}")
    
    if hasattr(sys, '_MEIPASS'):
        print(f"  - 打包环境: 是 ({sys._MEIPASS})")
    else:
        print(f"  - 打包环境: 否")
