#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
关于对话框组件
About Dialog Component
"""

import tkinter as tk
import customtkinter as ctk
from typing import Dict, Any
import webbrowser
import os
from PIL import Image
from ...utils.resource_manager import get_about_icon

class AboutDialog(ctk.CTkToplevel):
    """关于对话框"""
    
    def __init__(self, parent, author_info: Dict[str, Any]):
        """初始化关于对话框"""
        super().__init__(parent)
        
        self.parent_window = parent
        self.author_info = author_info
        self.setup_dialog()
        self.create_content()
        
        # 模态对话框
        self.transient(parent)
        self.grab_set()
        self.focus_set()
        
        # 添加键盘绑定 - ESC键关闭对话框
        self.bind("<Escape>", lambda event: self.destroy())
        self.bind("<Return>", lambda event: self.destroy())  # Enter键也可以关闭
        
        # 居中显示
        self.center_dialog()
    
    def setup_dialog(self):
        """设置对话框属性"""
        self.title("关于 GIFflow")
        self.geometry("500x600")
        self.resizable(False, False)
        
        # 注释：已移除窗口图标设置，使用系统默认图标
    
    def center_dialog(self):
        """对话框居中显示"""
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")
    
    def create_content(self):
        """创建对话框内容"""
        # 创建主滚动框架
        scrollable_frame = ctk.CTkScrollableFrame(self)
        scrollable_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # 应用图标和标题
        self.create_header(scrollable_frame)
        
        # 应用信息
        self.create_info_section(scrollable_frame)
        
        # 作者信息
        self.create_author_section(scrollable_frame)
        
        # 免费声明
        self.create_disclaimer_section(scrollable_frame)
    
    def create_header(self, parent):
        """创建头部区域"""
        header_frame = ctk.CTkFrame(parent)
        header_frame.pack(fill="x", pady=(0, 20))
        
        # 应用图标 - 使用真实图片
        try:
            icon_path = get_about_icon()
            if icon_path and os.path.exists(icon_path):
                # 加载并调整图标大小
                icon_img = Image.open(icon_path)
                icon_img = icon_img.resize((64, 64), Image.Resampling.LANCZOS)  # 调整为64x64
                
                # 创建CTkImage
                ctk_icon = ctk.CTkImage(light_image=icon_img, size=(64, 64))
                
                icon_label = ctk.CTkLabel(
                    header_frame,
                    image=ctk_icon,
                    text=""  # 清空文本
                )
                icon_label.pack(pady=(20, 10))
                icon_label.image = ctk_icon  # 保持引用
            else:
                # 备用文本图标
                icon_label = ctk.CTkLabel(
                    header_frame,
                    text="🎬",
                    font=ctk.CTkFont(size=48)
                )
                icon_label.pack(pady=(20, 10))
                
        except Exception as e:
            # 静默处理图标加载失败，使用备用图标
            icon_label = ctk.CTkLabel(
                header_frame,
                text="🎬",
                font=ctk.CTkFont(size=48)
            )
            icon_label.pack(pady=(20, 10))
        
        # 应用标题
        title_label = ctk.CTkLabel(
            header_frame,
            text="GIFflow",
            font=ctk.CTkFont(size=24, weight="bold")
        )
        title_label.pack()
        
        # 版本信息
        version_label = ctk.CTkLabel(
            header_frame,
            text=f"版本 {self.author_info.get('version', '1.0.0')}",
            font=ctk.CTkFont(size=14),
            text_color=("gray50", "gray70")
        )
        version_label.pack(pady=(5, 20))
    
    def create_info_section(self, parent):
        """创建应用信息区域"""
        info_frame = ctk.CTkFrame(parent)
        info_frame.pack(fill="x", pady=(0, 15))
        
        info_title = ctk.CTkLabel(
            info_frame,
            text="应用简介",
            font=ctk.CTkFont(size=16, weight="bold")
        )
        info_title.pack(pady=(15, 10))
        
        description = self.author_info.get('description', '拯救你的表情包')
        
        info_text = ctk.CTkTextbox(
            info_frame,
            height=80,
            font=ctk.CTkFont(size=12)
        )
        info_text.pack(fill="x", padx=15, pady=(0, 15))
        
        full_description = (
            "GIFflow 是一款开源的动图处理工具，支持剪切板操作、"
            "格式转换、图片压缩等多种功能，你可以在这里生成你想要的动图表情包。"
        )
        
        info_text.insert("0.0", full_description)
        info_text.configure(state="disabled")
    
    def create_author_section(self, parent):
        """创建作者信息区域"""
        author_frame = ctk.CTkFrame(parent)
        author_frame.pack(fill="x", pady=(0, 15))
        
        author_title = ctk.CTkLabel(
            author_frame,
            text="开发信息",
            font=ctk.CTkFont(size=16, weight="bold")
        )
        author_title.pack(pady=(15, 10))
        
        # 作者信息文本 - 使用可复制的文本框
        author_info_text = ctk.CTkTextbox(
            author_frame,
            height=80,
            font=ctk.CTkFont(size=12),
            wrap="word"
        )
        author_info_text.pack(fill="x", padx=15, pady=(0, 15))
        
        # 插入作者信息
        info_content = (
            "开发作者：bilibili@残雪Ethereal\n"
            "Github地址：https://github.com/mohoney233/GIFflow\n"
            f"许可证: {self.author_info.get('license', 'MIT License - 完全免费使用')}"
        )
        
        author_info_text.insert("0.0", info_content)
        author_info_text.configure(state="disabled")  # 设置为只读但可选择
    
    def create_disclaimer_section(self, parent):
        """创建免费声明区域"""
        disclaimer_frame = ctk.CTkFrame(parent)
        disclaimer_frame.pack(fill="x", pady=(0, 15))
        
        disclaimer_title = ctk.CTkLabel(
            disclaimer_frame,
            text="开源声明",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=("red", "orange")
        )
        disclaimer_title.pack(pady=(15, 10))
        
        disclaimer_text = ctk.CTkTextbox(
            disclaimer_frame,
            height=120,  # 增加高度以显示完整内容
            font=ctk.CTkFont(size=12),
            text_color=("red", "orange")
        )
        disclaimer_text.pack(fill="x", padx=15, pady=(0, 15))
        
        disclaimer_content = (
            "本软件完全免费，请勿用于商业收费用途！\n"
            "允许：个人使用、学习研究、非盈利组织使用\n"
            "禁止：商业销售、收费使用、去除版权信息\n\n"
            "如发现任何人收费销售本软件，请举报！\n"
            "软件开源，欢迎贡献代码和建议。"
        )
        
        disclaimer_text.insert("0.0", disclaimer_content)
        disclaimer_text.configure(state="disabled")
    
    def on_link_click(self, url):
        """链接点击事件"""
        try:
            webbrowser.open(url)
        except Exception:
            # 静默处理链接打开失败
            pass
