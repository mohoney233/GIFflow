#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
动画图片查看器组件
Animated Image Viewer Component
"""

import tkinter as tk
import customtkinter as ctk
from PIL import Image, ImageTk
from typing import List, Optional
import threading
import time

class AnimatedImageViewer(ctk.CTkFrame):
    """动画图片查看器组件"""
    
    def __init__(self, parent, **kwargs):
        """初始化动画图片查看器"""
        super().__init__(parent, **kwargs)
        
        self.image_frames = []
        self.current_frame = 0
        self.is_playing = False
        self.animation_speed = 100  # 毫秒
        self.zoom_level = 1.0
        
        self.setup_ui()
    
    def setup_ui(self):
        """设置用户界面"""
        # 创建标题
        self.title_label = ctk.CTkLabel(
            self,
            text="🎬 动画图片查看器",
            font=ctk.CTkFont(size=18, weight="bold")
        )
        self.title_label.pack(pady=10)
        
        # 创建控制工具栏
        self.control_frame = ctk.CTkFrame(self)
        self.control_frame.pack(fill="x", padx=10, pady=5)
        
        # 播放控制按钮
        self.play_button = ctk.CTkButton(
            self.control_frame,
            text="▶️ 播放",
            width=80,
            command=self.toggle_play
        )
        self.play_button.pack(side="left", padx=5, pady=5)
        
        self.prev_button = ctk.CTkButton(
            self.control_frame,
            text="⏮️",
            width=40,
            command=self.prev_frame
        )
        self.prev_button.pack(side="left", padx=2, pady=5)
        
        self.next_button = ctk.CTkButton(
            self.control_frame,
            text="⏭️",
            width=40,
            command=self.next_frame
        )
        self.next_button.pack(side="left", padx=2, pady=5)
        
        # 帧信息
        self.frame_info_label = ctk.CTkLabel(
            self.control_frame,
            text="帧: 0/0",
            font=ctk.CTkFont(size=12)
        )
        self.frame_info_label.pack(side="left", padx=10, pady=5)
        
        # 速度控制
        speed_label = ctk.CTkLabel(
            self.control_frame,
            text="速度:",
            font=ctk.CTkFont(size=12)
        )
        speed_label.pack(side="right", padx=5, pady=5)
        
        self.speed_var = ctk.IntVar(value=100)
        self.speed_slider = ctk.CTkSlider(
            self.control_frame,
            from_=50,
            to=500,
            variable=self.speed_var,
            width=100,
            command=self.on_speed_change
        )
        self.speed_slider.pack(side="right", padx=5, pady=5)
        
        # 缩放控制
        self.zoom_frame = ctk.CTkFrame(self)
        self.zoom_frame.pack(fill="x", padx=10, pady=5)
        
        self.zoom_out_btn = ctk.CTkButton(
            self.zoom_frame,
            text="🔍-",
            width=40,
            command=self.zoom_out
        )
        self.zoom_out_btn.pack(side="left", padx=2)
        
        self.zoom_label = ctk.CTkLabel(
            self.zoom_frame,
            text="100%",
            width=60
        )
        self.zoom_label.pack(side="left", padx=5)
        
        self.zoom_in_btn = ctk.CTkButton(
            self.zoom_frame,
            text="🔍+",
            width=40,
            command=self.zoom_in
        )
        self.zoom_in_btn.pack(side="left", padx=2)
        
        self.fit_btn = ctk.CTkButton(
            self.zoom_frame,
            text="📐 适应窗口",
            width=100,
            command=self.fit_to_window
        )
        self.fit_btn.pack(side="left", padx=10)
        
        # 动画信息
        self.info_label = ctk.CTkLabel(
            self.zoom_frame,
            text="未加载动画",
            font=ctk.CTkFont(size=12)
        )
        self.info_label.pack(side="right", padx=10)
        
        # 创建滚动区域显示动画
        self.scroll_frame = ctk.CTkScrollableFrame(self)
        self.scroll_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # 动画显示标签
        self.animation_label = ctk.CTkLabel(
            self.scroll_frame,
            text="🎬\n\n请加载动画图片\n\n支持格式: GIF, 动画WebP",
            font=ctk.CTkFont(size=16),
            text_color=("gray50", "gray70")
        )
        self.animation_label.pack(expand=True)
    
    def set_animated_image(self, image_frames: List[Image.Image]):
        """设置要显示的动画图片"""
        try:
            self.image_frames = [frame.copy() for frame in image_frames]
            self.current_frame = 0
            self.zoom_level = 1.0
            self.update_display()
            self.update_info()
        except Exception as e:
            print(f"设置动画图片失败: {e}")
    
    def update_display(self):
        """更新动画显示"""
        if not self.image_frames:
            return
        
        try:
            # 获取当前帧
            current_image = self.image_frames[self.current_frame]
            
            # 根据缩放级别调整图片大小
            if self.zoom_level != 1.0:
                new_size = (
                    int(current_image.width * self.zoom_level),
                    int(current_image.height * self.zoom_level)
                )
                display_image = current_image.resize(new_size, Image.Resampling.LANCZOS)
            else:
                display_image = current_image
            
            # 转换为CTkImage格式
            self.display_image = ctk.CTkImage(light_image=display_image, size=display_image.size)
            
            # 更新标签
            self.animation_label.configure(
                image=self.display_image,
                text=""
            )
            
            # 更新帧信息
            self.frame_info_label.configure(
                text=f"帧: {self.current_frame + 1}/{len(self.image_frames)}"
            )
            
            # 更新缩放标签
            self.zoom_label.configure(text=f"{int(self.zoom_level * 100)}%")
            
        except Exception as e:
            print(f"更新动画显示失败: {e}")
    
    def update_info(self):
        """更新动画信息"""
        if not self.image_frames:
            self.info_label.configure(text="未加载动画")
            return
        
        try:
            frame_count = len(self.image_frames)
            if frame_count > 0:
                width, height = self.image_frames[0].size
                info_text = f"尺寸: {width}×{height} | 帧数: {frame_count}"
                self.info_label.configure(text=info_text)
            
        except Exception as e:
            print(f"更新动画信息失败: {e}")
            self.info_label.configure(text="信息获取失败")
    
    def toggle_play(self):
        """切换播放状态"""
        if not self.image_frames or len(self.image_frames) <= 1:
            return
        
        self.is_playing = not self.is_playing
        
        if self.is_playing:
            self.play_button.configure(text="⏸️ 暂停")
            self.start_animation()
        else:
            self.play_button.configure(text="▶️ 播放")
    
    def start_animation(self):
        """启动动画播放"""
        def animate():
            while self.is_playing and self.image_frames:
                self.after(0, self.next_frame)
                time.sleep(self.animation_speed / 1000.0)
        
        threading.Thread(target=animate, daemon=True).start()
    
    def next_frame(self):
        """显示下一帧"""
        if not self.image_frames:
            return
        
        self.current_frame = (self.current_frame + 1) % len(self.image_frames)
        self.update_display()
    
    def prev_frame(self):
        """显示上一帧"""
        if not self.image_frames:
            return
        
        self.current_frame = (self.current_frame - 1) % len(self.image_frames)
        self.update_display()
    
    def on_speed_change(self, value):
        """速度改变事件"""
        self.animation_speed = int(value)
    
    def zoom_in(self):
        """放大动画"""
        if self.image_frames:
            self.zoom_level = min(self.zoom_level * 1.2, 5.0)
            self.update_display()
    
    def zoom_out(self):
        """缩小动画"""
        if self.image_frames:
            self.zoom_level = max(self.zoom_level / 1.2, 0.1)
            self.update_display()
    
    def fit_to_window(self):
        """适应窗口大小"""
        if not self.image_frames:
            return
        
        try:
            # 获取可用空间
            self.scroll_frame.update_idletasks()
            available_width = self.scroll_frame.winfo_width() - 40
            available_height = self.scroll_frame.winfo_height() - 40
            
            if available_width <= 0 or available_height <= 0:
                return
            
            # 计算缩放比例
            first_frame = self.image_frames[0]
            scale_x = available_width / first_frame.width
            scale_y = available_height / first_frame.height
            self.zoom_level = min(scale_x, scale_y, 1.0)
            
            self.update_display()
            
        except Exception as e:
            print(f"适应窗口失败: {e}")
    
    def stop_animation(self):
        """停止动画播放"""
        self.is_playing = False
        self.play_button.configure(text="▶️ 播放")
    
    def clear(self):
        """清空动画显示"""
        self.stop_animation()
        self.image_frames = []
        self.current_frame = 0
        self.zoom_level = 1.0
        
        self.animation_label.configure(
            image="",
            text="🎬\n\n请加载动画图片\n\n支持格式: GIF, 动画WebP"
        )
        
        self.info_label.configure(text="未加载动画")
        self.frame_info_label.configure(text="帧: 0/0")
        self.zoom_label.configure(text="100%")
