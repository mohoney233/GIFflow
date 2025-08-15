#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
优化后的智能图片查看器 - 自动检测并显示静态或动画内容
Optimized Smart Image Viewer - Automatically detect and display static or animated content
"""

import tkinter as tk
import customtkinter as ctk
from PIL import Image, ImageTk
import threading
import time
import io
from typing import List, Optional, Tuple

class SmartImageViewer(ctk.CTkFrame):
    """优化后的智能图片查看器，支持静态和动画图片"""
    
    def __init__(self, parent):
        super().__init__(parent)
        
        # 状态变量
        self.current_image: Optional[Image.Image] = None
        self.current_frames: List[Image.Image] = []
        self.frame_durations: List[int] = []
        self.loop_count: int = 0
        self.is_animated: bool = False
        
        # 动画控制
        self.current_frame_index: int = 0
        self.is_playing: bool = False
        self.animation_thread: Optional[threading.Thread] = None
        self.stop_animation: bool = False
        self.speed_factor: float = 1.0
        
        # 线程管理器引用
        self.thread_manager = None
        self.animation_id = f"smart_viewer_{id(self)}"
        
        # 缩放控制
        self.zoom_factor: float = 1.0
        self.min_zoom: float = 0.1
        self.max_zoom: float = 2.5  # 修改最大缩放为250%
        self.auto_fit: bool = True
        
        # 缩放输入控制状态
        self.zoom_editing: bool = False
        self.zoom_original_value: str = "100%"
        
        # after调用跟踪（用于清理）
        self._after_ids: List = []
        
        self.setup_ui()
    
    def setup_ui(self):
        """设置用户界面"""
        # 禁用复杂的线程管理器以避免关闭时卡死
        self.thread_manager = None
        self.animation_optimizer = None
        self.thread_optimizer = None
        
        # 1. 图片信息栏 - 始终在最上方，显示所有详细信息
        self.info_frame = ctk.CTkFrame(self, height=50)
        self.info_frame.pack(fill="x", padx=5, pady=(5, 2))
        self.info_frame.pack_propagate(False)
        
        # 图片详细信息标签
        self.info_text = ctk.CTkLabel(
            self.info_frame,
            text="📊 未加载图片 | 尺寸: - | 大小: - | 格式: - | 色彩模式: - | 像素数: -",
            font=ctk.CTkFont(size=11),
            text_color=("gray70", "gray50"),
            anchor="w",
            justify="left"
        )
        self.info_text.pack(fill="both", expand=True, padx=10, pady=5)
        
        # 2. 缩放控件栏 - 简约风格，独立区域
        self.zoom_frame = ctk.CTkFrame(self, height=40)
        self.zoom_frame.pack(fill="x", padx=5, pady=2)
        self.zoom_frame.pack_propagate(False)
        
        # 左侧缩放控制组
        self.zoom_controls = ctk.CTkFrame(self.zoom_frame, fg_color="transparent")
        self.zoom_controls.pack(side="left", fill="y", padx=10, pady=5)
        
        # 缩小按钮
        self.zoom_out_btn = ctk.CTkButton(
            self.zoom_controls,
            text="－",
            width=30,
            height=30,
            font=ctk.CTkFont(size=14),
            command=self.zoom_out
        )
        self.zoom_out_btn.pack(side="left", padx=(0, 5))
        
        # 可编辑缩放显示标签
        self.zoom_display = ctk.CTkEntry(
            self.zoom_controls,
            width=50,
            height=24,
            font=ctk.CTkFont(size=10, weight="bold"),
            justify="center",
            fg_color=("gray90", "gray20"),
            border_width=1,
            border_color=("gray70", "gray30"),
            corner_radius=5
        )
        self.zoom_display.insert(0, "100%")  # 使用 insert 而不是 set
        self.zoom_display.pack(side="left", padx=2, pady=2)
        
        # 绑定事件
        self.zoom_display.bind("<Return>", self.on_zoom_input_confirm)
        self.zoom_display.bind("<FocusIn>", self.on_zoom_input_focus_in)
        self.zoom_display.bind("<FocusOut>", self.on_zoom_input_focus_out)
        self.zoom_display.bind("<KeyPress>", self.on_zoom_input_keypress)
        
        # 标记编辑状态
        self.zoom_editing = False
        self.zoom_original_value = "100%"
        
        # 放大按钮
        self.zoom_in_btn = ctk.CTkButton(
            self.zoom_controls,
            text="＋",
            width=30,
            height=30,
            font=ctk.CTkFont(size=14),
            command=self.zoom_in
        )
        self.zoom_in_btn.pack(side="left", padx=(5, 0))
        
        # 中间缩放滑块
        self.zoom_slider = ctk.CTkSlider(
            self.zoom_frame,
            from_=10,      # 10%
            to=250,        # 250%
            number_of_steps=48,
            width=200,
            height=20,
            command=self.on_zoom_change
        )
        self.zoom_slider.set(100)  # 默认100%
        self.zoom_slider.pack(side="left", fill="x", expand=True, padx=(20, 20), pady=10)
        
        # 右侧适应窗口按钮
        self.fit_btn = ctk.CTkButton(
            self.zoom_frame,
            text="适应窗口",
            width=70,
            height=30,
            font=ctk.CTkFont(size=11),
            command=self.fit_to_window
        )
        self.fit_btn.pack(side="right", padx=10, pady=5)
        
        # 3. 图片显示区域 - 使用Canvas替代CTkScrollableFrame以支持更好的滚动
        self.scroll_container = ctk.CTkFrame(self, fg_color=("gray95", "gray15"))
        self.scroll_container.pack(fill="both", expand=True, padx=5, pady=(2, 5))
        
        # 创建Canvas和滚动条
        self.canvas = ctk.CTkCanvas(
            self.scroll_container, 
            bg="#f0f0f0" if ctk.get_appearance_mode() == "Light" else "#2b2b2b",
            highlightthickness=0
        )
        
        # 垂直滚动条
        self.v_scrollbar = ctk.CTkScrollbar(
            self.scroll_container,
            orientation="vertical",
            command=self.canvas.yview
        )
        
        # 水平滚动条
        self.h_scrollbar = ctk.CTkScrollbar(
            self.scroll_container,
            orientation="horizontal", 
            command=self.canvas.xview
        )
        
        # 配置Canvas滚动
        self.canvas.configure(
            yscrollcommand=self.v_scrollbar.set,
            xscrollcommand=self.h_scrollbar.set
        )
        
        # 布局滚动条和Canvas
        self.v_scrollbar.pack(side="right", fill="y")
        self.h_scrollbar.pack(side="bottom", fill="x")
        self.canvas.pack(fill="both", expand=True)
        
        # 创建图片显示框架
        self.image_frame = ctk.CTkFrame(self.canvas, fg_color="transparent")
        self.canvas_window = self.canvas.create_window(0, 0, window=self.image_frame, anchor="nw")
        
        # 图片标签
        self.image_label = ctk.CTkLabel(
            self.image_frame,
            text="点击\"粘贴图片\"或\"打开文件\"加载图片",
            font=ctk.CTkFont(size=16),
            text_color=("gray60", "gray50")
        )
        self.image_label.pack(expand=True, pady=50)
        
        # 绑定Canvas和滚动事件
        self.setup_canvas_bindings()
        
        # 4. 底部动画控制面板（初始隐藏）- 调整高度适应增大的控件
        self.control_frame = ctk.CTkFrame(self, height=65)  # 从55增加到65
        # 注意：不在初始化时pack，而是在需要显示时才pack
        self.control_frame.pack_propagate(False)

        # 主控制框架 - 将播放控件和速度控件放在同一排
        self.main_control_frame = ctk.CTkFrame(self.control_frame, fg_color="transparent")
        self.main_control_frame.pack(fill="x", padx=5, pady=5)

        # 播放控制按钮区域（左侧）
        self.button_frame = ctk.CTkFrame(self.main_control_frame, fg_color="transparent")
        self.button_frame.pack(side="left", padx=(0, 10))

        # 上一帧按钮
        self.prev_button = ctk.CTkButton(
            self.button_frame,
            text="⏮️",
            width=40,
            height=35,
            font=ctk.CTkFont(size=14),
            command=self.prev_frame,
            hover_color=("gray70", "gray30")
        )
        self.prev_button.pack(side="left", padx=2)

        # 播放/暂停按钮
        self.play_button = ctk.CTkButton(
            self.button_frame,
            text="▶️",
            width=45,
            height=35,
            font=ctk.CTkFont(size=16),
            command=self.toggle_play,
            fg_color=("green", "darkgreen"),
            hover_color=("lightgreen", "forestgreen")
        )
        self.play_button.pack(side="left", padx=2)

        # 下一帧按钮
        self.next_button = ctk.CTkButton(
            self.button_frame,
            text="⏭️",
            width=40,
            height=35,
            font=ctk.CTkFont(size=14),
            command=self.next_frame,
            hover_color=("gray70", "gray30")
        )
        self.next_button.pack(side="left", padx=2)

        # 帧信息标签
        self.frame_info_label = ctk.CTkLabel(
            self.button_frame,
            text="",
            font=ctk.CTkFont(size=11),
            width=80
        )
        self.frame_info_label.pack(side="left", padx=(5, 0))

        # 速度控制区域（右侧）- 移到同一排
        self.speed_frame = ctk.CTkFrame(self.main_control_frame, fg_color="transparent")
        self.speed_frame.pack(side="right", padx=(10, 0))

        # 速度标签
        speed_label = ctk.CTkLabel(
            self.speed_frame,
            text="速度:",
            font=ctk.CTkFont(size=11)
        )
        speed_label.pack(side="left", padx=(0, 5))

        # 速度预设按钮组
        speed_presets_frame = ctk.CTkFrame(self.speed_frame, fg_color="transparent")
        speed_presets_frame.pack(side="left", padx=2)

        # 0.5x按钮 - 增大尺寸
        speed_05_btn = ctk.CTkButton(
            speed_presets_frame,
            text="0.5×",
            width=40,     # 从32增加到40
            height=30,    # 从25增加到30
            font=ctk.CTkFont(size=10, weight="bold"),  # 增大字体
            command=lambda: self.set_speed_preset(0.5)
        )
        speed_05_btn.pack(side="left", padx=2)  # 增加间距

        # 1x按钮 - 增大尺寸
        speed_1_btn = ctk.CTkButton(
            speed_presets_frame,
            text="1×",
            width=35,     # 从28增加到35
            height=30,    # 从25增加到30
            font=ctk.CTkFont(size=10, weight="bold"),  # 增大字体
            command=lambda: self.set_speed_preset(1.0),
            fg_color=("blue", "darkblue"),  # 突出显示正常速度
            hover_color=("lightblue", "navy")
        )
        speed_1_btn.pack(side="left", padx=2)

        # 2x按钮 - 增大尺寸
        speed_2_btn = ctk.CTkButton(
            speed_presets_frame,
            text="2×",
            width=35,     # 从28增加到35
            height=30,    # 从25增加到30
            font=ctk.CTkFont(size=10, weight="bold"),  # 增大字体
            command=lambda: self.set_speed_preset(2.0)
        )
        speed_2_btn.pack(side="left", padx=2)

        # 速度滑块 - 增大尺寸
        self.speed_slider = ctk.CTkSlider(
            self.speed_frame,
            from_=0.1,      
            to=5.0,         
            number_of_steps=49,
            width=130,      # 从100增加到130
            height=20,      # 增加高度
            command=self.on_speed_change
        )
        self.speed_slider.set(1.0)
        self.speed_slider.pack(side="left", padx=8)  # 增加间距

        # 速度显示标签 - 增大尺寸
        self.speed_label = ctk.CTkLabel(
            self.speed_frame,
            text="1.0×",
            font=ctk.CTkFont(size=12, weight="bold"),  # 从11增加到12
            width=50,      # 从40增加到50
            height=30,     # 增加高度
            fg_color=("gray85", "gray25"),
            corner_radius=6  # 增加圆角
        )
        self.speed_label.pack(side="left", padx=5)    # 缩放控制方法
    def zoom_in(self):
        """放大"""
        current_zoom = self.zoom_slider.get()
        new_zoom = min(current_zoom + 25, 250)  # 最大250%
        self.zoom_slider.set(new_zoom)
        self.on_zoom_change(new_zoom)
    
    def zoom_out(self):
        """缩小"""
        current_zoom = self.zoom_slider.get()
        new_zoom = max(current_zoom - 25, 10)
        self.zoom_slider.set(new_zoom)
        self.on_zoom_change(new_zoom)
    
    def fit_to_window(self):
        """适应窗口大小"""
        self.auto_fit = True
        if self.current_image or self.current_frames:
            self.display_current_frame()
            self.update_scroll_region()
            self.center_image_delayed()
    
    def on_zoom_change(self, value):
        """缩放滑块变化处理"""
        try:
            self.zoom_factor = float(value) / 100.0  # 转换为0.1-2.5范围
            self.auto_fit = False  # 手动缩放时关闭自适应
            
            # 更新缩放显示控件（仅在非编辑状态下）
            if not self.zoom_editing and hasattr(self, 'zoom_display') and self.zoom_display.winfo_exists():
                try:
                    self.zoom_display.delete(0, "end")
                    self.zoom_display.insert(0, f"{int(value)}%")
                    self.zoom_original_value = f"{int(value)}%"
                except:
                    pass  # 显示更新失败时静默忽略
            
            # 更新显示
            if self.current_image or self.current_frames:
                self.display_current_frame()
                self.update_scroll_region()
                self.center_image_delayed()
                
        except Exception as e:
            # 记录异常但不影响程序运行
            if hasattr(self, 'logger'):
                self.logger.warning(f"缩放变化处理异常: {e}")
            else:
                print(f"缩放变化处理异常: {e}")
    
    def on_zoom_input_focus_in(self, event=None):
        """缩放输入框获得焦点时的处理"""
        try:
            self.zoom_editing = True
            # 选中所有文本便于编辑
            self.zoom_display.select_range(0, "end")
        except Exception as e:
            print(f"缩放输入获得焦点异常: {e}")
    
    def on_zoom_input_focus_out(self, event=None):
        """缩放输入框失去焦点时的处理"""
        try:
            self.zoom_editing = False
            # 如果没有确认输入，恢复原值
            current_text = self.zoom_display.get().strip()
            if not current_text or current_text == self.zoom_original_value:
                self.zoom_display.delete(0, "end")
                self.zoom_display.insert(0, self.zoom_original_value)
            else:
                # 尝试应用输入的值
                self.on_zoom_input_confirm()
        except Exception as e:
            print(f"缩放输入失去焦点异常: {e}")
    
    def on_zoom_input_keypress(self, event=None):
        """缩放输入框按键处理"""
        try:
            # ESC键取消编辑
            if event and event.keysym == "Escape":
                self.zoom_display.delete(0, "end")
                self.zoom_display.insert(0, self.zoom_original_value)
                self.focus()  # 移除焦点
        except Exception as e:
            print(f"缩放输入按键异常: {e}")
    
    def on_zoom_input_confirm(self, event=None):
        """确认缩放输入"""
        try:
            if not hasattr(self, 'zoom_display') or not self.zoom_display.winfo_exists():
                return
            
            value_str = self.zoom_display.get().strip()
            if not value_str:
                # 空值时恢复原值
                self.zoom_display.delete(0, "end")
                self.zoom_display.insert(0, self.zoom_original_value)
                return
            
            # 尝试解析输入值
            if value_str.endswith('%'):
                zoom_value = float(value_str[:-1])
            else:
                zoom_value = float(value_str)
            
            # 限制缩放范围 10% - 250%
            zoom_value = max(10, min(250, zoom_value))
            
            # 更新显示
            formatted_value = f"{int(zoom_value)}%"
            self.zoom_display.delete(0, "end")
            self.zoom_display.insert(0, formatted_value)
            self.zoom_original_value = formatted_value
            
            # 检查滑块是否可用并更新
            if hasattr(self, 'zoom_slider') and self.zoom_slider.winfo_exists():
                self.zoom_slider.set(zoom_value)
                self.on_zoom_change(zoom_value)
            
            # 移除焦点
            self.focus()
            self.zoom_editing = False
            
        except ValueError:
            # 输入无效时恢复原值
            try:
                self.zoom_display.delete(0, "end")
                self.zoom_display.insert(0, self.zoom_original_value)
                self.focus()
                self.zoom_editing = False
            except:
                pass
        except Exception as e:
            # 记录其他异常但不影响程序运行
            if hasattr(self, 'logger'):
                self.logger.warning(f"缩放输入确认异常: {e}")
            else:
                print(f"缩放输入确认异常: {e}")
    
    # 保持旧方法以防其他地方调用
    def on_zoom_entry(self, event=None):
        """处理手动输入的缩放比例 - 兼容性方法"""
        return self.on_zoom_input_confirm(event)
    
    def get_detailed_image_info(self, image: Image.Image) -> str:
        """获取图片详细信息"""
        try:
            width, height = image.size
            mode = image.mode
            
            # 计算文件大小
            buffer = io.BytesIO()
            format_name = getattr(image, 'format', 'PNG') or 'PNG'
            image.save(buffer, format=format_name)
            size_bytes = buffer.tell()
            
            # 格式化大小
            if size_bytes < 1024:
                size_str = f"{size_bytes}B"
            elif size_bytes < 1024 * 1024:
                size_str = f"{size_bytes/1024:.1f}KB"
            else:
                size_str = f"{size_bytes/(1024*1024):.1f}MB"
            
            # 像素数量
            pixels = width * height
            if pixels < 1000000:
                pixels_str = f"{pixels/1000:.1f}K"
            else:
                pixels_str = f"{pixels/1000000:.1f}M"
            
            # 色彩模式说明
            mode_desc = {
                'RGB': 'RGB彩色',
                'RGBA': 'RGBA彩色+透明',
                'L': '灰度',
                'P': '调色板',
                '1': '黑白',
                'CMYK': 'CMYK'
            }.get(mode, mode)
            
            # 动画信息
            anim_info = ""
            if self.is_animated:
                total_frames = len(self.current_frames)
                anim_info = f" | 帧: {self.current_frame_index + 1}/{total_frames}"
            
            return f"📊 尺寸: {width}×{height} | 大小: {size_str} | 格式: {format_name} | 色彩: {mode_desc} | 像素: {pixels_str}像素{anim_info}"
            
        except Exception as e:
            return f"📊 获取图片信息失败: {str(e)}"
    
    def display_current_frame(self):
        """显示当前帧"""
        if not self.current_frames:
            return
        
        try:
            frame = self.current_frames[self.current_frame_index].copy()
            img_width, img_height = frame.size
            
            # 计算缩放比例
            if self.auto_fit:
                # 自适应模式：适应窗口大小
                display_width = max(self.image_frame.winfo_width() - 40, 200)
                display_height = max(self.image_frame.winfo_height() - 40, 150)
                
                scale_w = display_width / img_width
                scale_h = display_height / img_height
                scale = min(scale_w, scale_h, 1.0)  # 不放大，只缩小
                
                # 更新滑块位置
                zoom_percent = int(scale * 100)
                self.zoom_slider.set(zoom_percent)
                self.zoom_factor = scale
                # 安全同步更新缩放显示（仅在非编辑状态）
                if not self.zoom_editing and hasattr(self, 'zoom_display') and self.zoom_display.winfo_exists():
                    try:
                        self.zoom_display.delete(0, "end")
                        self.zoom_display.insert(0, f"{zoom_percent}%")
                        self.zoom_original_value = f"{zoom_percent}%"
                    except:
                        pass  # 显示更新失败时静默忽略
            else:
                # 手动缩放模式
                scale = self.zoom_factor
            
            # 应用缩放
            if scale != 1.0:
                new_width = max(int(img_width * scale), 1)
                new_height = max(int(img_height * scale), 1)
                frame = frame.resize((new_width, new_height), Image.Resampling.LANCZOS)
            
            # 转换为CTkImage并显示
            ctk_image = ctk.CTkImage(light_image=frame, size=frame.size)
            self.image_label.configure(image=ctk_image, text="")
            self.image_label.image = ctk_image  # 保持引用
            
            # 更新滚动区域并居中图片
            self.update_scroll_region()
            self.center_image_delayed()
            
            # 更新图片信息
            self.update_image_info()
            
            # 更新动画帧信息
            if self.is_animated:
                self.update_frame_info()
                
        except Exception as e:
            print(f"显示图片失败: {e}")
    
    def update_image_info(self):
        """更新图片信息显示"""
        if not self.current_frames:
            self.info_text.configure(text="📊 未加载图片 | 尺寸: - | 大小: - | 格式: - | 色彩模式: - | 像素数: -")
            return
        
        current_frame = self.current_frames[self.current_frame_index]
        info_text = self.get_detailed_image_info(current_frame)
        self.info_text.configure(text=info_text)
    
    def update_frame_info(self):
        """更新动画帧信息标签"""
        if self.is_animated:
            total_frames = len(self.current_frames)
            info_text = f"帧 {self.current_frame_index + 1}/{total_frames}"
            self.frame_info_label.configure(text=info_text)
    
    def set_image(self, image: Image.Image):
        """设置静态图片"""
        self.stop_animation_playback()
        
        self.current_image = image
        self.current_frames = [image]
        self.frame_durations = [100]
        self.is_animated = False
        self.current_frame_index = 0
        
        # 确保缩放控件正确初始化
        try:
            if hasattr(self, 'zoom_display') and self.zoom_display.winfo_exists():
                current_zoom = int(self.zoom_slider.get())
                if not self.zoom_editing:
                    self.zoom_display.delete(0, "end")
                    self.zoom_display.insert(0, f"{current_zoom}%")
                    self.zoom_original_value = f"{current_zoom}%"
        except:
            pass  # 初始化失败时不影响图片加载
        
        # 隐藏控制面板
        self.control_frame.pack_forget()
        
        # 显示图片
        self.display_current_frame()
        
        # 更新滚动区域并居中图片
        self.update_scroll_region()
        self.center_image_delayed()
    
    def set_frames(self, frames: List[Image.Image], durations: List[int] = None, loop: int = 0):
        """设置动画帧"""
        self.stop_animation_playback()
        
        self.current_frames = frames
        self.frame_durations = durations or [100] * len(frames)
        self.loop_count = loop
        self.is_animated = len(frames) > 1
        self.current_frame_index = 0
        
        # 确保缩放控件正确初始化
        try:
            if hasattr(self, 'zoom_display') and self.zoom_display.winfo_exists():
                current_zoom = int(self.zoom_slider.get())
                if not self.zoom_editing:
                    self.zoom_display.delete(0, "end")
                    self.zoom_display.insert(0, f"{current_zoom}%")
                    self.zoom_original_value = f"{current_zoom}%"
        except:
            pass  # 初始化失败时不影响图片加载
        
        if self.is_animated:
            # 显示控制面板 - 使用安全方法
            self.show_control_panel()
        else:
            # 隐藏控制面板
            self.hide_control_panel()
        
        # 显示第一帧
        self.display_current_frame()
        
        # 更新滚动区域并居中图片
        self.update_scroll_region()
        self.center_image_delayed()
        
        # 如果是动画，自动开始播放
        if self.is_animated:
            self.play()
    
    def show_control_panel(self):
        """安全地显示控制面板"""
        try:
            # 先检查控制面板是否已经被pack
            if not self.control_frame.winfo_manager():  # 如果没有被pack
                self.control_frame.pack(fill="x", padx=5, pady=(0, 5))
            elif not self.control_frame.winfo_viewable():  # 如果已pack但不可见
                self.control_frame.pack(fill="x", padx=5, pady=(0, 5))
        except Exception as e:
            print(f"显示控制面板时出错: {e}")
            # 尝试强制显示
            try:
                self.control_frame.pack(fill="x", padx=5, pady=(0, 5))
            except:
                pass
    
    def hide_control_panel(self):
        """安全地隐藏控制面板"""
        try:
            if self.control_frame.winfo_manager():  # 如果已经被pack过
                self.control_frame.pack_forget()
        except Exception as e:
            print(f"隐藏控制面板时出错: {e}")
            # 尝试强制隐藏
            try:
                self.control_frame.pack_forget()
            except:
                pass

    def clear(self):
        """清空显示"""
        try:
            self.stop_animation_playback()
            
            # 清理图像数据
            self.current_image = None
            self.current_frames = []
            self.frame_durations = []
            self.is_animated = False
            self.current_frame_index = 0
            
            # 隐藏控制面板
            self.hide_control_panel()
            
            # 恢复默认显示
            if hasattr(self, 'image_label') and self.image_label.winfo_exists():
                try:
                    self.image_label.configure(
                        image=None,
                        text="点击\"粘贴图片\"或\"打开文件\"加载图片"
                    )
                    self.image_label.image = None
                except:
                    pass  # 标签配置失败时静默忽略
            
            # 更新信息显示
            try:
                self.update_image_info()
            except:
                pass  # 信息更新失败时静默忽略
                
        except Exception as e:
            # 清理过程中的异常不应影响程序运行
            if hasattr(self, 'logger'):
                self.logger.warning(f"清理显示异常: {e}")
            else:
                print(f"清理显示异常: {e}")
    
    # 动画控制方法
    def toggle_play(self):
        """切换播放状态"""
        if not self.is_animated:
            return
        
        if self.is_playing:
            self.pause()
        else:
            self.play()
    
    def play(self):
        """播放动画"""
        if not self.is_animated or self.is_playing:
            return
        
        self.is_playing = True
        self.play_button.configure(text="⏸️")
        self.start_animation()
    
    def pause(self):
        """暂停动画"""
        self.is_playing = False
        self.play_button.configure(text="▶️")
        self.stop_animation_playback()
    
    def prev_frame(self):
        """上一帧 - 优化版"""
        if not self.current_frames:
            return
        
        # 暂停播放以便手动控制
        was_playing = self.is_playing
        if self.is_playing:
            self.pause()
        
        self.current_frame_index = (self.current_frame_index - 1) % len(self.current_frames)
        self.display_current_frame()
        
        # 如果之前在播放，短暂延迟后继续播放
        if was_playing:
            self.after(500, self.play)  # 500ms延迟
    
    def next_frame(self):
        """下一帧 - 优化版"""
        if not self.current_frames:
            return
        
        # 暂停播放以便手动控制
        was_playing = self.is_playing
        if self.is_playing:
            self.pause()
        
        self.current_frame_index = (self.current_frame_index + 1) % len(self.current_frames)
        self.display_current_frame()
        
        # 如果之前在播放，短暂延迟后继续播放
        if was_playing:
            self.after(500, self.play)  # 500ms延迟
    
    def set_speed_preset(self, speed: float):
        """设置预设播放速度"""
        self.speed_slider.set(speed)
        self.on_speed_change(speed)
    
    def start_animation(self):
        """启动动画线程 - 简化版本"""
        # 直接使用最基本的线程方式，避免复杂的线程管理器
        if self.animation_thread and self.animation_thread.is_alive():
            return
        
        self.stop_animation = False
        self.is_playing = True
        self.animation_thread = threading.Thread(target=self._animation_loop, daemon=True)
        self.animation_thread.start()
    
    def stop_animation_playback(self):
        """停止动画播放 - 简化版，避免线程管理器卡死"""
        # 立即设置所有停止标志
        self.stop_animation = True
        self.is_playing = False
        
        # 跳过所有复杂的线程管理器，直接处理基础线程
        # 不调用任何可能导致卡死的线程管理器方法
        
        # 简单处理原生线程
        if hasattr(self, 'animation_thread') and self.animation_thread:
            try:
                # 设置为daemon线程，程序退出时自动终止
                self.animation_thread.daemon = True
                # 不等待join，立即置空引用
                self.animation_thread = None
            except:
                pass
        
        # 取消pending的after调用
        try:
            if hasattr(self, '_after_ids'):
                for after_id in self._after_ids:
                    try:
                        self.after_cancel(after_id)
                    except:
                        pass
                self._after_ids.clear()
        except:
            pass
        
        # 确保停止标志被设置
        self.stop_animation = True
        self.is_playing = False
    
    def _animation_loop(self):
        """动画循环 - 改进版，更容易中断"""
        try:
            while not self.stop_animation and self.is_playing and self.is_animated:
                try:
                    # 频繁检查停止标志
                    if self.stop_animation or not self.is_playing or not self.is_animated:
                        break
                    
                    # 显示当前帧
                    if not self.stop_animation:
                        try:
                            self.after_idle(self.display_current_frame)
                        except:
                            break  # GUI更新失败时退出
                    
                    # 改进等待策略：分段睡眠，便于中断
                    if not self.stop_animation and hasattr(self, 'frame_durations') and self.frame_durations:
                        try:
                            duration = self.frame_durations[self.current_frame_index] / self.speed_factor
                            sleep_time = max(duration / 1000.0, 0.01)
                            
                            # 分段睡眠，每10ms检查一次停止标志
                            slept = 0
                            while slept < sleep_time and not self.stop_animation:
                                time.sleep(0.01)  # 10ms
                                slept += 0.01
                                
                        except:
                            # 默认短暂睡眠
                            for _ in range(10):  # 100ms total
                                if self.stop_animation:
                                    break
                                time.sleep(0.01)
                    else:
                        # 默认延迟也分段处理
                        for _ in range(10):  # 100ms total
                            if self.stop_animation:
                                break
                            time.sleep(0.01)
                    
                    # 最终停止检查
                    if self.stop_animation:
                        break
                        
                    # 下一帧
                    if hasattr(self, 'current_frames') and self.current_frames:
                        try:
                            self.current_frame_index = (self.current_frame_index + 1) % len(self.current_frames)
                        except:
                            break  # 帧索引计算失败时退出
                    
                except Exception as e:
                    print(f"动画播放错误: {e}")
                    break
                    
        except Exception as e:
            print(f"动画循环严重错误: {e}")
        finally:
            # 确保动画停止标志被设置
            self.stop_animation = True
        
        # 动画结束，安全更新播放按钮
        try:
            if not self.stop_animation and hasattr(self, 'play_button') and self.play_button.winfo_exists():
                self.after_idle(lambda: self.play_button.configure(text="▶️"))
        except:
            pass  # 按钮更新失败时静默忽略
    

    def on_speed_change(self, value):
        """速度改变回调 - 优化版"""
        self.speed_factor = float(value)
        
        # 格式化显示速度
        if value >= 1.0:
            speed_text = f"{value:.1f}×"
        else:
            speed_text = f"{value:.2f}×"
        
        self.speed_label.configure(text=speed_text)
        
        # 实时提示速度变化效果
        if value > 2.0:
            tooltip = "很快"
        elif value > 1.5:
            tooltip = "较快"
        elif value == 1.0:
            tooltip = "正常"
        elif value > 0.5:
            tooltip = "较慢"
        else:
            tooltip = "很慢"
        
        # 可选：显示速度提示
        print(f"播放速度调整为: {speed_text} ({tooltip})")
    
    def setup_canvas_bindings(self):
        """设置Canvas的事件绑定和滚动配置"""
        # 绑定鼠标滚轮事件
        def on_mousewheel(event):
            if event.state & 0x1:  # Shift键按下，水平滚动
                self.canvas.xview_scroll(int(-1 * (event.delta / 120)), "units")
            else:  # 垂直滚动
                self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        
        # 绑定鼠标滚轮
        self.canvas.bind("<MouseWheel>", on_mousewheel)
        self.canvas.bind("<Button-4>", lambda e: self.canvas.yview_scroll(-1, "units"))  # Linux
        self.canvas.bind("<Button-5>", lambda e: self.canvas.yview_scroll(1, "units"))   # Linux
        self.canvas.bind("<Shift-Button-4>", lambda e: self.canvas.xview_scroll(-1, "units"))  # Linux水平滚动
        self.canvas.bind("<Shift-Button-5>", lambda e: self.canvas.xview_scroll(1, "units"))   # Linux水平滚动
        
        # 绑定Canvas大小变化事件
        def configure_canvas(event):
            self.center_image_in_canvas()
        
        self.canvas.bind("<Configure>", configure_canvas)
        
        # 绑定图片框架大小变化事件
        def configure_frame(event):
            # 更新Canvas滚动区域并居中图片
            self.center_image_in_canvas()
        
        self.image_frame.bind("<Configure>", configure_frame)
        
        # 支持键盘导航
        def on_key_press(event):
            if event.keysym == "Up":
                self.canvas.yview_scroll(-1, "units")
            elif event.keysym == "Down":
                self.canvas.yview_scroll(1, "units")
            elif event.keysym == "Left":
                self.canvas.xview_scroll(-1, "units")
            elif event.keysym == "Right":
                self.canvas.xview_scroll(1, "units")
        
        # 使Canvas可聚焦以接收键盘事件
        self.canvas.focus_set()
        self.canvas.bind("<Key>", on_key_press)
        
        # 点击Canvas时获得焦点
        self.canvas.bind("<Button-1>", lambda e: self.canvas.focus_set())
    
    def update_scroll_region(self):
        """更新滚动区域"""
        self.after_idle(lambda: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
    
    def center_image_in_canvas(self):
        """将图片在Canvas中居中显示"""
        try:
            # 更新滚动区域
            self.canvas.configure(scrollregion=self.canvas.bbox("all"))
            
            # 获取Canvas当前尺寸
            canvas_width = self.canvas.winfo_width()
            canvas_height = self.canvas.winfo_height()
            
            # 确保geometry更新
            self.image_frame.update_idletasks()
            
            # 获取图片框架的实际尺寸
            frame_width = self.image_frame.winfo_reqwidth()
            frame_height = self.image_frame.winfo_reqheight()
            
            # 如果图片框架尺寸为0，使用实际尺寸
            if frame_width <= 1:
                frame_width = self.image_frame.winfo_width()
            if frame_height <= 1:
                frame_height = self.image_frame.winfo_height()
            
            # 计算居中位置
            if frame_width < canvas_width:
                x = (canvas_width - frame_width) // 2
            else:
                x = 0
                
            if frame_height < canvas_height:
                y = (canvas_height - frame_height) // 2
            else:
                y = 0
            
            # 更新Canvas窗口位置
            self.canvas.coords(self.canvas_window, x, y)
            
        except Exception as e:
            # 静默处理异常，避免影响正常显示
            print(f"居中显示异常: {e}")
    
    def center_image_delayed(self):
        """延迟居中图片（用于图片加载后）"""
        self.after(50, self.center_image_in_canvas)  # 50ms延迟确保布局完成
