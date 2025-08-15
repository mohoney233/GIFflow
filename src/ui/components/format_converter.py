#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
格式转换器组件
Format Converter Component
"""

import tkinter as tk
import customtkinter as ctk
from PIL import Image
from tkinter import messagebox, filedialog
from typing import Callable, Optional
import threading
import os
from .image_preview_comparison import ImagePreviewComparison

class FormatConverter(ctk.CTkFrame):
    """格式转换器组件"""
    
    def __init__(self, parent, image_processor, on_convert: Optional[Callable] = None, **kwargs):
        """初始化格式转换器"""
        super().__init__(parent, **kwargs)
        
        self.image_processor = image_processor
        self.on_convert = on_convert
        self.current_image = None
        self.current_animated_frames = None  # 动图帧数据
        
        self.setup_ui()
    
    def setup_ui(self):
        """设置用户界面"""
        # 标题
        title_label = ctk.CTkLabel(
            self,
            text="格式转换",
            font=ctk.CTkFont(size=18, weight="bold")
        )
        title_label.pack(pady=10)
        
        # 使用滚动框架作为主要内容容器
        scroll_frame = ctk.CTkScrollableFrame(self)
        scroll_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # 主要内容区域（放在滚动框架内）
        content_frame = ctk.CTkFrame(scroll_frame)
        content_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # 添加预览组件 - 限制高度以确保操作面板可见
        preview_frame = ctk.CTkFrame(content_frame, height=300)
        preview_frame.pack(fill="x", padx=10, pady=10)
        preview_frame.pack_propagate(False)  # 防止子组件改变容器高度
        
        self.preview_comparison = ImagePreviewComparison(preview_frame, "格式转换预览")
        self.preview_comparison.pack(fill="both", expand=True, padx=10, pady=10)
        
        # 源图片信息
        self.create_source_info_section(content_frame)
        
        # 转换选项
        self.create_conversion_options(content_frame)
        
        # 操作按钮
        self.create_action_buttons(content_frame)
        
        # 进度指示器
        self.progress = ctk.CTkProgressBar(content_frame)
        self.progress.pack(fill="x", padx=20, pady=10)
        self.progress.set(0)
    
    def create_source_info_section(self, parent):
        """创建源图片信息区域"""
        info_frame = ctk.CTkFrame(parent)
        info_frame.pack(fill="x", padx=10, pady=(10, 5))
        
        info_title = ctk.CTkLabel(
            info_frame,
            text="📊 源图片信息",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        info_title.pack(pady=(10, 5))
        
        self.source_info_label = ctk.CTkLabel(
            info_frame,
            text="尚未加载图片",
            font=ctk.CTkFont(size=12),
            text_color=("gray50", "gray70")
        )
        self.source_info_label.pack(pady=(0, 10))
    
    def create_conversion_options(self, parent):
        """创建转换选项区域"""
        options_frame = ctk.CTkFrame(parent)
        options_frame.pack(fill="x", padx=10, pady=5)
        
        options_title = ctk.CTkLabel(
            options_frame,
            text="⚙️ 转换选项",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        options_title.pack(pady=(10, 15))
        
        # 目标格式选择
        format_frame = ctk.CTkFrame(options_frame)
        format_frame.pack(fill="x", padx=20, pady=5)
        
        format_label = ctk.CTkLabel(
            format_frame,
            text="目标格式:",
            font=ctk.CTkFont(size=12, weight="bold")
        )
        format_label.pack(side="left", padx=(10, 5), pady=10)
        
        self.format_var = ctk.StringVar(value="png")
        self.format_menu = ctk.CTkOptionMenu(
            format_frame,
            values=["png", "jpg", "jpeg", "gif", "webp", "bmp", "tiff"],
            variable=self.format_var,
            command=self.on_format_change
        )
        self.format_menu.pack(side="left", padx=5, pady=10)
        
        # 质量设置（仅对JPEG/WebP有效）
        quality_frame = ctk.CTkFrame(options_frame)
        quality_frame.pack(fill="x", padx=20, pady=5)
        
        self.quality_label = ctk.CTkLabel(
            quality_frame,
            text="压缩质量:",
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.quality_label.pack(side="left", padx=(10, 5), pady=10)
        
        self.quality_var = ctk.IntVar(value=85)
        self.quality_slider = ctk.CTkSlider(
            quality_frame,
            from_=1,
            to=100,
            variable=self.quality_var,
            command=self.on_quality_change
        )
        self.quality_slider.pack(side="left", fill="x", expand=True, padx=5, pady=10)
        
        self.quality_value_label = ctk.CTkLabel(
            quality_frame,
            text="85%",
            font=ctk.CTkFont(size=12)
        )
        self.quality_value_label.pack(side="right", padx=(5, 10), pady=10)
        
        # 初始设置质量控件状态
        self.update_quality_controls()
        
        # 高级选项
        advanced_frame = ctk.CTkFrame(options_frame)
        advanced_frame.pack(fill="x", padx=20, pady=(5, 15))
        
        self.optimize_var = ctk.BooleanVar(value=True)
        optimize_cb = ctk.CTkCheckBox(
            advanced_frame,
            text="优化文件大小",
            variable=self.optimize_var,
            font=ctk.CTkFont(size=12)
        )
        optimize_cb.pack(side="left", padx=10, pady=10)
        
        self.progressive_var = ctk.BooleanVar(value=False)
        progressive_cb = ctk.CTkCheckBox(
            advanced_frame,
            text="渐进式加载 (JPEG)",
            variable=self.progressive_var,
            font=ctk.CTkFont(size=12)
        )
        progressive_cb.pack(side="right", padx=10, pady=10)
        
        # GIF动图专用设置（初始隐藏）
        self.create_gif_options(options_frame)
    
    def create_gif_options(self, parent):
        """创建GIF动图专用选项"""
        self.gif_options_frame = ctk.CTkFrame(parent)
        # 初始隐藏，当选择GIF格式时显示
        
        gif_title = ctk.CTkLabel(
            self.gif_options_frame,
            text="🎬 GIF动图设置",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        gif_title.pack(pady=(10, 5))
        
        # 分辨率设置
        resolution_frame = ctk.CTkFrame(self.gif_options_frame)
        resolution_frame.pack(fill="x", padx=20, pady=5)
        
        resolution_label = ctk.CTkLabel(
            resolution_frame,
            text="输出分辨率:",
            font=ctk.CTkFont(size=12, weight="bold")
        )
        resolution_label.pack(side="left", padx=(10, 5), pady=10)
        
        self.resolution_var = ctk.StringVar(value="原始尺寸")
        self.resolution_menu = ctk.CTkOptionMenu(
            resolution_frame,
            values=["原始尺寸", "320x240", "480x360", "640x480", "800x600", "1024x768", "自定义"],
            variable=self.resolution_var,
            command=self.on_resolution_change
        )
        self.resolution_menu.pack(side="left", padx=5, pady=10)
        
        # 自定义尺寸输入框（初始隐藏）
        self.custom_size_frame = ctk.CTkFrame(resolution_frame)
        
        self.width_entry = ctk.CTkEntry(
            self.custom_size_frame,
            placeholder_text="宽度",
            width=80
        )
        self.width_entry.pack(side="left", padx=2)
        
        size_x_label = ctk.CTkLabel(self.custom_size_frame, text="×")
        size_x_label.pack(side="left", padx=2)
        
        self.height_entry = ctk.CTkEntry(
            self.custom_size_frame,
            placeholder_text="高度", 
            width=80
        )
        self.height_entry.pack(side="left", padx=2)
        
        # 帧速率设置
        fps_frame = ctk.CTkFrame(self.gif_options_frame)
        fps_frame.pack(fill="x", padx=20, pady=5)
        
        fps_label = ctk.CTkLabel(
            fps_frame,
            text="帧速率 (FPS):",
            font=ctk.CTkFont(size=12, weight="bold")
        )
        fps_label.pack(side="left", padx=(10, 5), pady=10)
        
        self.fps_var = ctk.DoubleVar(value=10.0)
        self.fps_slider = ctk.CTkSlider(
            fps_frame,
            from_=1.0,
            to=120.0,
            variable=self.fps_var,
            command=self.on_fps_change
        )
        self.fps_slider.pack(side="left", fill="x", expand=True, padx=5, pady=10)
        
        self.fps_value_label = ctk.CTkLabel(
            fps_frame,
            text="10.0 FPS",
            font=ctk.CTkFont(size=12)
        )
        self.fps_value_label.pack(side="right", padx=(5, 10), pady=10)
        
        # 平滑度设置
        smooth_frame = ctk.CTkFrame(self.gif_options_frame)
        smooth_frame.pack(fill="x", padx=20, pady=5)
        
        smooth_label = ctk.CTkLabel(
            smooth_frame,
            text="动画平滑度:",
            font=ctk.CTkFont(size=12, weight="bold")
        )
        smooth_label.pack(side="left", padx=(10, 5), pady=10)
        
        self.smooth_var = ctk.DoubleVar(value=1.0)
        self.smooth_slider = ctk.CTkSlider(
            smooth_frame,
            from_=0.1,
            to=3.0,
            variable=self.smooth_var,
            command=self.on_smooth_change
        )
        self.smooth_slider.pack(side="left", fill="x", expand=True, padx=5, pady=10)
        
        self.smooth_value_label = ctk.CTkLabel(
            smooth_frame,
            text="1.0x",
            font=ctk.CTkFont(size=12)
        )
        self.smooth_value_label.pack(side="right", padx=(5, 10), pady=10)
        
        # 循环设置
        loop_frame = ctk.CTkFrame(self.gif_options_frame)
        loop_frame.pack(fill="x", padx=20, pady=(5, 15))
        
        self.loop_var = ctk.BooleanVar(value=True)
        loop_cb = ctk.CTkCheckBox(
            loop_frame,
            text="无限循环播放",
            variable=self.loop_var,
            font=ctk.CTkFont(size=12)
        )
        loop_cb.pack(side="left", padx=10, pady=10)
    
    def create_action_buttons(self, parent):
        """创建操作按钮区域"""
        button_frame = ctk.CTkFrame(parent)
        button_frame.pack(fill="x", padx=10, pady=5)
        
        # 转换按钮
        convert_btn = ctk.CTkButton(
            button_frame,
            text="🔄 开始转换",
            command=self.convert_format,
            height=40,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=("green", "dark green")
        )
        convert_btn.pack(side="left", padx=20, pady=15)
        
        # 保存按钮
        save_btn = ctk.CTkButton(
            button_frame,
            text="💾 保存文件",
            command=self.save_converted,
            height=40,
            font=ctk.CTkFont(size=14)
        )
        save_btn.pack(side="left", padx=10, pady=15)
        
        # 复制到剪切板按钮
        copy_btn = ctk.CTkButton(
            button_frame,
            text="📋 复制到剪切板",
            command=self.copy_to_clipboard,
            height=40,
            font=ctk.CTkFont(size=14),
            fg_color=("blue", "dark blue")
        )
        copy_btn.pack(side="right", padx=20, pady=15)
    
    def set_image(self, image: Image.Image):
        """设置要转换的图片"""
        self.current_image = image.copy()
        self.current_animated_frames = None  # 清除动图数据
        
        # 更新预览组件
        self.preview_comparison.set_original_image(self.current_image)
        
        self.update_source_info()
        # 生成初始预览
        self._update_preview()
    
    def set_animated_frames(self, frames: list, durations: list = None, loop: int = 0):
        """设置动图帧数据"""
        self.current_animated_frames = {
            'frames': frames,
            'durations': durations or [100] * len(frames),  # 默认100ms每帧
            'loop': loop
        }
        
        # 使用第一帧作为静态预览
        if frames:
            self.current_image = frames[0].copy()
            self.preview_comparison.set_original_image(self.current_image)
            
            # 更新源图片信息（显示动图信息）
            self.update_animated_info()
        
        # 触发预览更新
        self._update_preview()
    
    def update_animated_info(self):
        """更新动图信息显示"""
        if not self.current_animated_frames:
            return
        
        frames = self.current_animated_frames['frames']
        durations = self.current_animated_frames['durations']
        
        if frames:
            width, height = frames[0].size
            frame_count = len(frames)
            avg_duration = sum(durations) / len(durations) if durations else 100
            fps = 1000 / avg_duration if avg_duration > 0 else 10
            
            info_text = f"动图: {width} × {height} | {frame_count} 帧 | {fps:.1f} FPS"
            self.source_info_label.configure(text=info_text)
    
    def _convert_to_animated_gif(self):
        """将动图转换为GIF格式"""
        if not self.current_animated_frames:
            raise ValueError("没有动图数据")
        
        frames = self.current_animated_frames['frames']
        durations = self.current_animated_frames['durations']
        
        # 获取GIF设置
        resolution = self.resolution_var.get()
        target_fps = self.fps_var.get()
        smooth_factor = self.smooth_var.get()
        loop_enabled = self.loop_var.get()
        
        # 处理分辨率
        processed_frames = []
        for frame in frames:
            processed_frame = self._resize_frame(frame.copy(), resolution)
            processed_frames.append(processed_frame)
        
        # 调整帧速率和平滑度
        final_frames = []
        final_durations = []
        
        # 直接根据目标FPS计算每帧持续时间（忽略原始持续时间）
        frame_duration = int(1000 / target_fps)  # 毫秒
        
        # 应用平滑因子
        adjusted_duration = int(frame_duration * smooth_factor)
        adjusted_duration = max(10, adjusted_duration)  # 最小10ms
        
        for frame in processed_frames:
            final_frames.append(frame)
            final_durations.append(adjusted_duration)
        
        return {
            'frames': final_frames,
            'durations': final_durations,
            'loop': 0 if loop_enabled else 1,
            'format': 'GIF'
        }
    
    def _resize_frame(self, frame, resolution_setting):
        """调整单帧尺寸"""
        if resolution_setting == "原始尺寸":
            return frame
        
        if resolution_setting == "自定义":
            try:
                width = int(self.width_entry.get())
                height = int(self.height_entry.get())
                return frame.resize((width, height), Image.Resampling.LANCZOS)
            except (ValueError, TypeError):
                return frame  # 如果输入无效，保持原始尺寸
        
        # 预设尺寸
        size_map = {
            "320x240": (320, 240),
            "480x360": (480, 360),
            "640x480": (640, 480),
            "800x600": (800, 600),
            "1024x768": (1024, 768)
        }
        
        if resolution_setting in size_map:
            target_size = size_map[resolution_setting]
            return frame.resize(target_size, Image.Resampling.LANCZOS)
        
        return frame
    
    def _update_preview(self):
        """更新格式转换预览"""
        if not self.current_image:
            return
            
        # 在后台线程中进行转换预览
        threading.Thread(target=self._generate_format_preview, daemon=True).start()
    
    def _generate_format_preview(self):
        """生成格式转换预览"""
        try:
            # 获取当前设置
            target_format = self.format_var.get().upper()
            quality = int(self.quality_var.get())
            
            # 复制图片进行处理
            preview_image = self.current_image.copy()
            
            # 根据目标格式进行特殊处理
            if target_format == 'JPG':
                target_format = 'JPEG'
            
            if target_format == 'JPEG' and preview_image.mode in ('RGBA', 'LA'):
                # JPEG不支持透明度，转换为RGB
                background = Image.new('RGB', preview_image.size, (255, 255, 255))
                if preview_image.mode == 'RGBA':
                    background.paste(preview_image, mask=preview_image.split()[-1])
                else:
                    background.paste(preview_image)
                preview_image = background
            
            # 设置格式信息
            preview_image.format = target_format
            
            # 在主线程中更新UI
            self.after(0, lambda: self.preview_comparison.set_preview_image(preview_image))
            
        except Exception as e:
            print(f"生成格式转换预览失败: {e}")
            self.after(0, lambda: self.preview_comparison.set_preview_image(None))
    
    def update_source_info(self):
        """更新源图片信息"""
        if not self.current_image:
            self.source_info_label.configure(text="尚未加载图片")
            return
        
        try:
            info = self.image_processor.get_image_info(self.current_image)
            width = info.get('width', 0)
            height = info.get('height', 0)
            format_name = info.get('format', '未知')
            mode = info.get('mode', '未知')
            
            info_text = (
                f"尺寸: {width} × {height} 像素\n"
                f"格式: {format_name}\n"
                f"色彩模式: {mode}\n"
            )
            
            self.source_info_label.configure(text=info_text)
            
        except Exception as e:
            self.source_info_label.configure(text=f"获取图片信息失败: {e}")
    
    def on_format_change(self, format_name):
        """格式改变事件"""
        self.update_quality_controls()
        self.update_gif_options_visibility()
        # 触发预览更新
        self._update_preview()
    
    def on_resolution_change(self, resolution):
        """分辨率改变事件"""
        if resolution == "自定义":
            self.custom_size_frame.pack(side="right", padx=5, pady=10)
        else:
            self.custom_size_frame.pack_forget()
        self._update_preview()
    
    def on_fps_change(self, value):
        """帧速率改变事件"""
        self.fps_value_label.configure(text=f"{value:.1f} FPS")
        self._update_preview()
    
    def on_smooth_change(self, value):
        """平滑度改变事件"""
        self.smooth_value_label.configure(text=f"{value:.1f}x")
        self._update_preview()
    
    def update_gif_options_visibility(self):
        """根据选择的格式显示或隐藏GIF选项"""
        format_name = self.format_var.get().lower()
        
        if format_name == 'gif':
            self.gif_options_frame.pack(fill="x", padx=20, pady=(5, 15))
        else:
            self.gif_options_frame.pack_forget()
    
    def on_quality_change(self, value):
        """质量改变事件"""
        self.quality_value_label.configure(text=f"{int(value)}%")
        # 触发预览更新
        self._update_preview()
    
    def update_quality_controls(self):
        """更新质量控制控件状态"""
        format_name = self.format_var.get().lower()
        
        if format_name in ['jpg', 'jpeg', 'webp']:
            self.quality_slider.configure(state="normal")
            self.quality_label.configure(text_color=("black", "white"))
            self.quality_value_label.configure(text_color=("black", "white"))
        else:
            self.quality_slider.configure(state="disabled")
            self.quality_label.configure(text_color=("gray50", "gray70"))
            self.quality_value_label.configure(text_color=("gray50", "gray70"))
    
    def convert_format(self):
        """执行格式转换"""
        if not self.current_image:
            messagebox.showwarning("警告", "请先加载图片")
            return
        
        def convert_thread():
            try:
                self.progress.set(0.2)
                self.update_idletasks()
                
                target_format = self.format_var.get().lower()
                
                # 如果目标格式是GIF且有动图数据
                if target_format == 'gif' and self.current_animated_frames:
                    converted_result = self._convert_to_animated_gif()
                else:
                    # 静态图片转换
                    quality = self.quality_var.get()
                    converted_result = self.image_processor.convert_format(
                        self.current_image,
                        target_format,
                        quality
                    )
                
                self.progress.set(0.8)
                self.update_idletasks()
                
                # 更新当前图片
                if isinstance(converted_result, Image.Image):
                    self.current_image = converted_result
                else:
                    # 对于动图，使用第一帧作为当前图片
                    self.current_image = converted_result['frames'][0]
                
                self.progress.set(1.0)
                self.update_idletasks()
                
                # 调用回调函数
                if self.on_convert:
                    self.after(0, lambda: self.on_convert(converted_result))
                
                # 显示成功消息
                self.after(0, lambda: messagebox.showinfo("成功", f"图片已转换为 {target_format.upper()} 格式"))
                
                # 重置进度条
                self.after(1000, lambda: self.progress.set(0))
                
            except Exception as e:
                self.after(0, lambda: messagebox.showerror("错误", f"格式转换失败:\n{e}"))
                self.after(0, lambda: self.progress.set(0))
        
        # 在后台线程中执行转换
        threading.Thread(target=convert_thread, daemon=True).start()
    
    def save_converted(self):
        """保存转换后的图片"""
        if not self.current_image:
            messagebox.showwarning("警告", "没有图片可保存")
            return
        
        try:
            target_format = self.format_var.get().lower()
            
            # 如果有动图数据且目标格式支持动图
            if self.current_animated_frames and target_format == 'gif':
                file_path = filedialog.asksaveasfilename(
                    title="保存转换后的动图",
                    defaultextension=f".{target_format}",
                    filetypes=[
                        (f"{target_format.upper()}", f"*.{target_format}"),
                        ("所有文件", "*.*")
                    ]
                )
                
                if file_path:
                    frames = self.current_animated_frames['frames']
                    durations = self.current_animated_frames['durations']
                    loop = self.current_animated_frames['loop']
                    
                    # 通过父窗口链获取图片处理器
                    main_window = self.winfo_toplevel()
                    if hasattr(main_window, 'image_processor'):
                        if main_window.image_processor.save_animated_image(frames, file_path, durations, loop):
                            messagebox.showinfo("成功", f"动图已保存为 {target_format.upper()} 格式!")
                        else:
                            messagebox.showerror("错误", "保存失败")
                    else:
                        messagebox.showerror("错误", "无法访问图片处理器")
            else:
                # 保存单张图片
                file_path = filedialog.asksaveasfilename(
                    title="保存转换后的图片",
                    defaultextension=f".{target_format}",
                    filetypes=[
                        (f"{target_format.upper()}", f"*.{target_format}"),
                        ("所有文件", "*.*")
                    ]
                )
                
                if file_path:
                    # 通过父窗口链获取图片处理器
                    main_window = self.winfo_toplevel()
                    quality = self.quality_var.get()
                    
                    if hasattr(main_window, 'image_processor'):
                        if main_window.image_processor.save_image(self.current_image, file_path, quality):
                            messagebox.showinfo("成功", f"图片已保存到:\n{file_path}")
                        else:
                            messagebox.showerror("错误", "保存图片失败")
                    else:
                        messagebox.showerror("错误", "无法访问图片处理器")
        
        except Exception as e:
            messagebox.showerror("错误", f"保存图片失败:\n{e}")
    
    def copy_to_clipboard(self):
        """复制转换后的图片到剪切板"""
        if not self.current_image:
            messagebox.showwarning("警告", "没有图片可复制")
            return
        
        try:
            # 这里需要从主窗口获取剪切板管理器
            # 暂时用简单的实现
            from ..main_window import MainWindow
            
            # 通过父窗口链获取剪切板管理器
            main_window = self.winfo_toplevel()
            if hasattr(main_window, 'clipboard_manager'):
                # 检查是否有动画数据
                if self.current_animated_frames:
                    # 复制动画到剪贴板
                    frames = self.current_animated_frames['frames']
                    durations = self.current_animated_frames['durations']
                    
                    if main_window.clipboard_manager.set_animated_image(frames, durations, 'GIF'):
                        messagebox.showinfo("成功", "动画已复制到剪切板!")
                    else:
                        messagebox.showerror("错误", "复制动画到剪切板失败")
                else:
                    # 复制静态图片
                    if main_window.clipboard_manager.set_image(self.current_image):
                        messagebox.showinfo("成功", "图片已复制到剪切板!")
                    else:
                        messagebox.showerror("错误", "复制到剪切板失败")
            else:
                messagebox.showerror("错误", "无法访问剪切板管理器")
        except Exception as e:
            messagebox.showerror("错误", f"复制到剪切板失败:\n{e}")
        
        except Exception as e:
            messagebox.showerror("错误", f"复制到剪切板失败:\n{e}")
