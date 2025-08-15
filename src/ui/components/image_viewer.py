#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
图片查看器组件
Image Viewer Component
"""

import tkinter as tk
import customtkinter as ctk
from PIL import Image, ImageTk
from typing import Optional

class ImageViewer(ctk.CTkFrame):
    """图片查看器组件"""
    
    def __init__(self, parent, **kwargs):
        """初始化图片查看器"""
        super().__init__(parent, **kwargs)
        
        self.current_image = None
        self.display_image = None
        self.zoom_level = 1.0
        
        self.setup_ui()
    
    def setup_ui(self):
        """设置用户界面"""
        # 创建标题
        self.title_label = ctk.CTkLabel(
            self,
            text="🖼️ 图片预览",
            font=ctk.CTkFont(size=18, weight="bold")
        )
        self.title_label.pack(pady=10)
        
        # 创建工具栏
        self.toolbar = ctk.CTkFrame(self)
        self.toolbar.pack(fill="x", padx=10, pady=(0, 10))
        
        # 缩放控制
        self.zoom_out_btn = ctk.CTkButton(
            self.toolbar,
            text="🔍-",
            width=40,
            command=self.zoom_out
        )
        self.zoom_out_btn.pack(side="left", padx=2)
        
        self.zoom_label = ctk.CTkLabel(
            self.toolbar,
            text="100%",
            width=60
        )
        self.zoom_label.pack(side="left", padx=5)
        
        self.zoom_in_btn = ctk.CTkButton(
            self.toolbar,
            text="🔍+",
            width=40,
            command=self.zoom_in
        )
        self.zoom_in_btn.pack(side="left", padx=2)
        
        self.fit_btn = ctk.CTkButton(
            self.toolbar,
            text="📐 适应窗口",
            width=100,
            command=self.fit_to_window
        )
        self.fit_btn.pack(side="left", padx=10)
        
        self.actual_size_btn = ctk.CTkButton(
            self.toolbar,
            text="🎯 实际大小",
            width=100,
            command=self.actual_size
        )
        self.actual_size_btn.pack(side="left", padx=5)
        
        # 图片信息标签
        self.info_label = ctk.CTkLabel(
            self.toolbar,
            text="尺寸: - | 格式: - | 大小: -",
            font=ctk.CTkFont(size=12)
        )
        self.info_label.pack(side="right", padx=10)
        
        # 创建滚动区域
        self.scroll_frame = ctk.CTkScrollableFrame(self)
        self.scroll_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        # 图片显示标签
        self.image_label = ctk.CTkLabel(
            self.scroll_frame,
            text="\n请粘贴或打开图片文件\n\n支持格式: PNG, JPG, GIF, WebP, BMP, TIFF",
            font=ctk.CTkFont(size=16),
            text_color=("gray50", "gray70")
        )
        self.image_label.pack(expand=True)
    
    def set_image(self, image: Image.Image):
        """设置要显示的图片"""
        try:
            self.current_image = image.copy()
            self.zoom_level = 1.0
            self.update_display()
            self.update_info()
        except Exception as e:
            print(f"设置图片失败: {e}")
    
    def update_display(self):
        """更新图片显示"""
        if not self.current_image:
            return
        
        try:
            # 根据缩放级别调整图片大小
            if self.zoom_level != 1.0:
                new_size = (
                    int(self.current_image.width * self.zoom_level),
                    int(self.current_image.height * self.zoom_level)
                )
                display_image = self.current_image.resize(new_size, Image.Resampling.LANCZOS)
            else:
                display_image = self.current_image
            
            # 转换为CTkImage格式
            self.display_image = ctk.CTkImage(light_image=display_image, size=display_image.size)
            
            # 更新标签
            self.image_label.configure(
                image=self.display_image,
                text=""
            )
            
            # 更新缩放标签
            self.zoom_label.configure(text=f"{int(self.zoom_level * 100)}%")
            
        except Exception as e:
            print(f"更新图片显示失败: {e}")
    
    def update_info(self):
        """更新图片信息"""
        if not self.current_image:
            self.info_label.configure(text="尺寸: - | 格式: - | 大小: -")
            return
        
        try:
            width, height = self.current_image.size
            format_name = self.current_image.format or "未知"
            
            # 估算图片大小（字节）
            import io
            buffer = io.BytesIO()
            self.current_image.save(buffer, format='PNG')
            size_bytes = buffer.tell()
            
            if size_bytes > 1024 * 1024:
                size_text = f"{size_bytes / (1024 * 1024):.1f} MB"
            elif size_bytes > 1024:
                size_text = f"{size_bytes / 1024:.1f} KB"
            else:
                size_text = f"{size_bytes} B"
            
            info_text = f"尺寸: {width}×{height} | 格式: {format_name} | 大小: {size_text}"
            self.info_label.configure(text=info_text)
            
        except Exception as e:
            print(f"更新图片信息失败: {e}")
            self.info_label.configure(text="尺寸: - | 格式: - | 大小: -")
    
    def zoom_in(self):
        """放大图片"""
        if self.current_image:
            self.zoom_level = min(self.zoom_level * 1.2, 5.0)
            self.update_display()
    
    def zoom_out(self):
        """缩小图片"""
        if self.current_image:
            self.zoom_level = max(self.zoom_level / 1.2, 0.1)
            self.update_display()
    
    def fit_to_window(self):
        """适应窗口大小"""
        if not self.current_image:
            return
        
        try:
            # 获取可用空间
            self.scroll_frame.update_idletasks()
            available_width = self.scroll_frame.winfo_width() - 40
            available_height = self.scroll_frame.winfo_height() - 40
            
            if available_width <= 0 or available_height <= 0:
                return
            
            # 计算缩放比例
            scale_x = available_width / self.current_image.width
            scale_y = available_height / self.current_image.height
            self.zoom_level = min(scale_x, scale_y, 1.0)
            
            self.update_display()
            
        except Exception as e:
            print(f"适应窗口失败: {e}")
    
    def actual_size(self):
        """显示实际大小"""
        if self.current_image:
            self.zoom_level = 1.0
            self.update_display()
    
    def clear(self):
        """清空图片显示"""
        self.current_image = None
        self.display_image = None
        self.zoom_level = 1.0
        
        self.image_label.configure(
            image="",
            text="\n请粘贴或打开图片文件\n\n支持格式: PNG, JPG, GIF, WebP, BMP, TIFF"
        )
        
        self.info_label.configure(text="尺寸: - | 格式: - | 大小: -")
        self.zoom_label.configure(text="100%")
