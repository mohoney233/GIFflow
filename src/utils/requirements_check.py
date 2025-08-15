#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
依赖包检查模块
Requirements Check Module
"""

import sys
import importlib
import subprocess
from tkinter import messagebox

def check_requirements():
    """检查必要的依赖包是否已安装"""
    required_packages = {
        'customtkinter': 'customtkinter>=5.2.0',
        'PIL': 'Pillow>=9.5.0',
        'pyperclip': 'pyperclip>=1.8.2',
        'win32clipboard': 'pywin32>=306'
    }
    
    missing_packages = []
    
    for package_name, package_spec in required_packages.items():
        try:
            importlib.import_module(package_name)
        except ImportError:
            missing_packages.append(package_spec)
    
    if missing_packages:
        message = (
            "缺少以下必要的依赖包:\n\n" +
            "\n".join(missing_packages) +
            "\n\n请在命令行中运行以下命令安装:\n" +
            "pip install -r requirements.txt\n\n" +
            "或者手动安装:\n" +
            "pip install " + " ".join(missing_packages)
        )
        
        messagebox.showerror("依赖缺失", message)
        return False
    
    return True

def install_requirements():
    """尝试自动安装依赖包"""
    try:
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "-r", "requirements.txt"
        ])
        messagebox.showinfo("安装成功", "依赖包安装完成，请重新启动程序。")
        return True
    except subprocess.CalledProcessError as e:
        messagebox.showerror(
            "安装失败", 
            f"自动安装失败:\n{e}\n\n请手动在命令行运行:\npip install -r requirements.txt"
        )
        return False
    except Exception as e:
        messagebox.showerror("安装错误", f"安装过程中出现错误:\n{e}")
        return False
