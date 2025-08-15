#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具面板组件
Tool Panel Component
"""

import tkinter as tk
import customtkinter as ctk
from typing import Callable, Optional

class ToolPanel(ctk.CTkFrame):
    """工具面板组件"""
    
    def __init__(self, parent, 
                 on_paste_click: Optional[Callable] = None,
                 on_open_click: Optional[Callable] = None,
                 on_save_click: Optional[Callable] = None,
                 on_copy_click: Optional[Callable] = None,
                 **kwargs):
        """初始化工具面板"""
        super().__init__(parent, **kwargs)
        
        self.on_paste_click = on_paste_click
        self.on_open_click = on_open_click
        self.on_save_click = on_save_click
        self.on_copy_click = on_copy_click
        
        self.setup_ui()
    
    def setup_ui(self):
        """设置用户界面"""
        # 去掉固定宽度，使用自适应
        self.configure(corner_radius=10)
        
        # 标题 - 减小字体和间距
        title_label = ctk.CTkLabel(
            self,
            text="🛠️ 工具",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        title_label.pack(pady=(5, 10))
        
        # 文件操作区域
        self.create_file_section()
        
        # 分隔线
        separator1 = ctk.CTkFrame(self, height=1, fg_color=("gray80", "gray20"))
        separator1.pack(fill="x", padx=10, pady=5)
        
        # 剪切板操作区域
        self.create_clipboard_section()
        
        # 分隔线
        separator2 = ctk.CTkFrame(self, height=1, fg_color=("gray80", "gray20"))
        separator2.pack(fill="x", padx=10, pady=5)
        
        # 快捷操作区域
        self.create_shortcuts_section()
    
    def create_file_section(self):
        """创建文件操作区域"""
        file_frame = ctk.CTkFrame(self, corner_radius=8)
        file_frame.pack(fill="x", padx=5, pady=2)
        
        # 区域标题
        file_title = ctk.CTkLabel(
            file_frame,
            text="📁 文件",
            font=ctk.CTkFont(size=12, weight="bold")
        )
        file_title.pack(pady=(5, 3))
        
        # 打开文件按钮
        open_btn = ctk.CTkButton(
            file_frame,
            text="📂 打开",
            command=self._on_open_click,
            height=30,
            font=ctk.CTkFont(size=11),
            corner_radius=6
        )
        open_btn.pack(fill="x", padx=8, pady=2)
        
        # 保存文件按钮
        save_btn = ctk.CTkButton(
            file_frame,
            text="💾 保存",
            command=self._on_save_click,
            height=30,
            font=ctk.CTkFont(size=11),
            corner_radius=6
        )
        save_btn.pack(fill="x", padx=8, pady=(2, 8))
    
    def create_clipboard_section(self):
        """创建剪切板操作区域"""
        clipboard_frame = ctk.CTkFrame(self, corner_radius=8)
        clipboard_frame.pack(fill="x", padx=5, pady=2)
        
        # 标题区域 - 包含标题和帮助按钮，居中对齐，减少高度
        title_frame = ctk.CTkFrame(clipboard_frame, fg_color="transparent", height=25)
        title_frame.pack(fill="x", pady=(3, 2))
        title_frame.pack_propagate(False)  # 固定高度
        
        # 左侧占位
        left_spacer = ctk.CTkFrame(title_frame, fg_color="transparent", width=1)
        left_spacer.pack(side="left", expand=True, fill="x")
        
        # 区域标题 - 居中
        clipboard_title = ctk.CTkLabel(
            title_frame,
            text="📋 剪切板",
            font=ctk.CTkFont(size=12, weight="bold")
        )
        clipboard_title.pack(side="left")
        
        # 帮助按钮 - 更小尺寸
        self.help_button = ctk.CTkButton(
            title_frame,
            text="❓",
            width=16,
            height=16,
            font=ctk.CTkFont(size=8),
            fg_color=("gray70", "gray30"),
            hover_color=("gray60", "gray40"),
            corner_radius=3
        )
        self.help_button.pack(side="left", padx=(3, 0))
        
        # 右侧占位
        right_spacer = ctk.CTkFrame(title_frame, fg_color="transparent", width=1)
        right_spacer.pack(side="right", expand=True, fill="x")
        
        # 创建悬停提示
        self.create_tooltip()
        
        # 从剪切板粘贴按钮
        paste_btn = ctk.CTkButton(
            clipboard_frame,
            text="📥 粘贴",
            command=self._on_paste_click,
            height=30,
            font=ctk.CTkFont(size=11),
            fg_color=("green", "dark green"),
            corner_radius=6
        )
        paste_btn.pack(fill="x", padx=8, pady=2)
        
        # 复制到剪切板按钮
        copy_btn = ctk.CTkButton(
            clipboard_frame,
            text="📤 复制",
            command=self._on_copy_click_with_confirm,
            height=30,
            font=ctk.CTkFont(size=11),
            fg_color=("blue", "dark blue"),
            corner_radius=6,
            state="normal"
        )
        copy_btn.pack(fill="x", padx=8, pady=(2, 8))
    
    def create_tooltip(self):
        """创建悬停提示"""
        self.tooltip = None
        
        # 绑定鼠标事件
        self.help_button.bind("<Enter>", self.show_tooltip)
        self.help_button.bind("<Leave>", self.hide_tooltip)
    
    def show_tooltip(self, event=None):
        """显示提示窗口"""
        if self.tooltip is not None:
            return
            
        x = self.help_button.winfo_rootx() + 25
        y = self.help_button.winfo_rooty() - 10
        
        # 创建提示窗口
        self.tooltip = tk.Toplevel(self)
        self.tooltip.wm_overrideredirect(True)
        self.tooltip.wm_geometry(f"+{x}+{y}")
        
        # 创建提示内容
        tooltip_frame = ctk.CTkFrame(
            self.tooltip,
            fg_color=("gray90", "gray20"),
            border_width=1,
            border_color=("gray60", "gray40")
        )
        tooltip_frame.pack(padx=2, pady=2)
        
        # 三行提示文字，对齐显示
        tips = [
            "💡 可直接将输出图片复制到剪切板中",
            "📥 支持粘贴: PNG, JPG, GIF, WebP, BMP",
            "🌐 网页WebP: 右键图片→复制链接→粘贴到程序"
        ]
        
        for tip in tips:
            tip_label = ctk.CTkLabel(
                tooltip_frame,
                text=tip,
                font=ctk.CTkFont(size=10),
                text_color=("black", "white"),
                anchor="w",
                justify="left"
            )
            tip_label.pack(anchor="w", padx=8, pady=2)
    
    def hide_tooltip(self, event=None):
        """隐藏提示窗口"""
        if self.tooltip is not None:
            self.tooltip.destroy()
            self.tooltip = None
    
    def create_shortcuts_section(self):
        """创建快捷操作区域"""
        shortcuts_frame = ctk.CTkFrame(self, corner_radius=8)
        shortcuts_frame.pack(fill="x", padx=5, pady=2)
        
        # 区域标题
        shortcuts_title = ctk.CTkLabel(
            shortcuts_frame,
            text="⚡ 快捷键",
            font=ctk.CTkFont(size=12, weight="bold")
        )
        shortcuts_title.pack(pady=(5, 3))
        
        # 快捷键说明 - 使用更紧凑的显示
        shortcuts_info = ctk.CTkLabel(
            shortcuts_frame,
            text="Ctrl+V: 粘贴\nCtrl+O: 打开\nCtrl+S: 保存\nCtrl+C: 复制\nF11: 全屏",
            font=ctk.CTkFont(size=9),
            text_color=("gray60", "gray40"),
            justify="left"
        )
        shortcuts_info.pack(padx=8, pady=(0, 8))
    
    def _on_copy_click_with_confirm(self):
        """带确认的复制点击事件"""
        if self.on_copy_click:
            self.on_copy_click()
    
    def _on_paste_click(self):
        """粘贴按钮点击事件"""
        if self.on_paste_click:
            self.on_paste_click()
    
    def _on_open_click(self):
        """打开按钮点击事件"""
        if self.on_open_click:
            self.on_open_click()
    
    def _on_save_click(self):
        """保存按钮点击事件"""
        if self.on_save_click:
            self.on_save_click()
    
    def _on_copy_click(self):
        """复制按钮点击事件"""
        if self.on_copy_click:
            self.on_copy_click()
