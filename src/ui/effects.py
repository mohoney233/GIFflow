#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
界面效果增强模块
UI Effects Enhancement Module
"""

import tkinter as tk
import customtkinter as ctk
import threading
import time
import math
import ctypes
from ctypes import wintypes


class UIEffects:
    """界面效果管理器"""
    
    def __init__(self):
        self.breathing_animations = {}  # 存储呼吸动画状态
        self.animation_running = False
        self.effects_paused = False  # 添加暂停状态标志
        self.paused_animations = {}  # 存储暂停前的动画状态
    
    @staticmethod
    def apply_blur_effect(window):
        """为窗口添加毛玻璃效果（Windows 10/11）"""
        try:
            import ctypes
            from ctypes import wintypes
            
            # 获取窗口句柄
            hwnd = ctypes.windll.user32.GetParent(window.winfo_id())
            if not hwnd:
                hwnd = window.winfo_id()
            
            # Windows 11 毛玻璃效果
            try:
                # 尝试使用 Windows 11 的 Mica 效果
                DWM_SYSTEMBACKDROP_TYPE = {
                    'DWMSBT_AUTO': 0,
                    'DWMSBT_NONE': 1,
                    'DWMSBT_MAINWINDOW': 2,  # Mica
                    'DWMSBT_TRANSIENTWINDOW': 3,  # Acrylic
                    'DWMSBT_TABBED': 4   # Tabbed
                }
                
                # 设置毛玻璃背景
                DwmSetWindowAttribute = ctypes.windll.dwmapi.DwmSetWindowAttribute
                backdrop_type = ctypes.c_int(DWM_SYSTEMBACKDROP_TYPE['DWMSBT_TRANSIENTWINDOW'])  # Acrylic
                DwmSetWindowAttribute(
                    ctypes.c_void_p(hwnd),
                    ctypes.c_int(38),  # DWMWA_SYSTEMBACKDROP_TYPE
                    ctypes.byref(backdrop_type),
                    ctypes.sizeof(backdrop_type)
                )
                # 毛玻璃效果已应用
                return True
                
            except:
                # 回退到 Windows 10 的模糊效果
                try:
                    accent_policy = ctypes.Structure._fields_ = [
                        ('AccentState', ctypes.c_uint),
                        ('AccentFlags', ctypes.c_uint),
                        ('GradientColor', ctypes.c_uint),
                        ('AnimationId', ctypes.c_uint)
                    ]
                    
                    class ACCENT_POLICY(ctypes.Structure):
                        _fields_ = accent_policy
                    
                    class WINDOWCOMPOSITIONATTRIBDATA(ctypes.Structure):
                        _fields_ = [
                            ('Attribute', ctypes.c_int),
                            ('Data', ctypes.POINTER(ACCENT_POLICY)),
                            ('SizeOfData', ctypes.c_size_t)
                        ]
                    
                    # 创建模糊效果策略
                    accent = ACCENT_POLICY()
                    accent.AccentState = 3  # ACCENT_ENABLE_BLURBEHIND
                    accent.AccentFlags = 2  # 启用边框
                    accent.GradientColor = 0x01FFFFFF  # 半透明白色
                    accent.AnimationId = 0
                    
                    data = WINDOWCOMPOSITIONATTRIBDATA()
                    data.Attribute = 19  # WCA_ACCENT_POLICY
                    data.Data = ctypes.pointer(accent)
                    data.SizeOfData = ctypes.sizeof(accent)
                    
                    # 应用效果
                    SetWindowCompositionAttribute = ctypes.windll.user32.SetWindowCompositionAttribute
                    SetWindowCompositionAttribute(hwnd, ctypes.byref(data))
                    # Windows 10 毛玻璃效果已应用
                    return True
                    
                except Exception as e:
                    # 毛玻璃效果应用失败，静默处理
                    return False
                    
        except Exception as e:
            # 毛玻璃效果不可用，静默处理
            return False
    
    def start_breathing_effect(self, widget, color_start="#2b2b2b", color_end="#404040", duration=2.0):
        """为控件添加呼吸效果"""
        widget_id = id(widget)
        
        if widget_id in self.breathing_animations:
            return  # 已经有动画在运行
        
        self.breathing_animations[widget_id] = {
            'widget': widget,
            'color_start': color_start,
            'color_end': color_end,
            'duration': duration,
            'running': True
        }
        
        def animate():
            start_time = time.time()
            while self.breathing_animations.get(widget_id, {}).get('running', False):
                try:
                    elapsed = time.time() - start_time
                    # 使用正弦波创建呼吸效果
                    progress = (math.sin(elapsed * math.pi / duration) + 1) / 2
                    
                    # 计算当前颜色
                    current_color = self.interpolate_color(color_start, color_end, progress)
                    
                    # 更新控件颜色
                    if hasattr(widget, 'configure'):
                        widget.configure(fg_color=current_color)
                    
                    time.sleep(0.05)  # 20 FPS
                    
                except Exception:
                    break
            
            # 清理动画状态
            if widget_id in self.breathing_animations:
                del self.breathing_animations[widget_id]
        
        # 在后台线程运行动画
        threading.Thread(target=animate, daemon=True).start()
    
    def stop_breathing_effect(self, widget):
        """停止控件的呼吸效果"""
        widget_id = id(widget)
        if widget_id in self.breathing_animations:
            self.breathing_animations[widget_id]['running'] = False
    
    def pause_all_effects(self):
        """暂停所有视觉效果"""
        if self.effects_paused:
            return
            
        self.effects_paused = True
        
        # 暂停所有呼吸动画
        for widget_id, animation_data in self.breathing_animations.items():
            if animation_data.get('running', False):
                self.paused_animations[widget_id] = animation_data.copy()
                animation_data['running'] = False
    
    def resume_all_effects(self):
        """恢复所有视觉效果"""
        if not self.effects_paused:
            return
            
        self.effects_paused = False
        
        # 恢复暂停的呼吸动画
        for widget_id, animation_data in self.paused_animations.items():
            if widget_id in self.breathing_animations:
                self.breathing_animations[widget_id]['running'] = True
                
                # 重启动画线程
                def restart_animation():
                    widget_ref = None
                    # 通过ID查找widget（这里需要优化）
                    for w_id, w_data in self.breathing_animations.items():
                        if w_id == widget_id:
                            # 重新启动动画
                            self._restart_breathing_animation(widget_id, w_data)
                            break
                
                threading.Thread(target=restart_animation, daemon=True).start()
        
        self.paused_animations.clear()
    
    def _restart_breathing_animation(self, widget_id, animation_data):
        """重启呼吸动画"""
        import time
        import math
        
        def animate():
            start_time = time.time()
            while self.breathing_animations.get(widget_id, {}).get('running', False):
                try:
                    if self.effects_paused:
                        break
                        
                    elapsed = time.time() - start_time
                    duration = animation_data.get('duration', 2.0)
                    color_start = animation_data.get('color_start', '#1f1f1f')
                    color_end = animation_data.get('color_end', '#3d3d3d')
                    
                    # 使用正弦波创建呼吸效果
                    progress = (math.sin(elapsed * math.pi / duration) + 1) / 2
                    
                    # 计算当前颜色
                    current_color = self.interpolate_color(color_start, color_end, progress)
                    
                    # 这里需要widget引用，但当前设计中缺少
                    # 实际应用中需要改进设计以保持widget引用
                    
                    time.sleep(0.05)  # 20 FPS
                    
                except Exception:
                    break
            
            # 清理动画状态
            if widget_id in self.breathing_animations:
                del self.breathing_animations[widget_id]
        
        # 在后台线程运行动画
        threading.Thread(target=animate, daemon=True).start()
    
    def add_hover_effect(self, widget, hover_color="#3d3d3d", normal_color=None):
        """为控件添加悬停效果"""
        if normal_color is None:
            normal_color = widget.cget("fg_color")
        
        def on_enter(event):
            widget.configure(fg_color=hover_color)
        
        def on_leave(event):
            widget.configure(fg_color=normal_color)
        
        widget.bind("<Enter>", on_enter)
        widget.bind("<Leave>", on_leave)
    
    @staticmethod
    def interpolate_color(color1, color2, t):
        """在两个颜色之间插值"""
        def hex_to_rgb(hex_color):
            hex_color = hex_color.lstrip('#')
            return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        
        def rgb_to_hex(rgb):
            return "#{:02x}{:02x}{:02x}".format(int(rgb[0]), int(rgb[1]), int(rgb[2]))
        
        rgb1 = hex_to_rgb(color1)
        rgb2 = hex_to_rgb(color2)
        
        # 线性插值
        rgb = tuple(rgb1[i] + t * (rgb2[i] - rgb1[i]) for i in range(3))
        return rgb_to_hex(rgb)
    
    @staticmethod
    def add_shadow_effect(window):
        """为窗口添加阴影效果"""
        try:
            import ctypes
            
            hwnd = ctypes.windll.user32.GetParent(window.winfo_id())
            if not hwnd:
                hwnd = window.winfo_id()
            
            # 启用窗口阴影
            DwmSetWindowAttribute = ctypes.windll.dwmapi.DwmSetWindowAttribute
            shadow = ctypes.c_int(2)  # DWMNCRP_ENABLED
            DwmSetWindowAttribute(
                ctypes.c_void_p(hwnd),
                ctypes.c_int(2),  # DWMWA_NCRENDERING_POLICY
                ctypes.byref(shadow),
                ctypes.sizeof(shadow)
            )
            
            # 窗口阴影效果已应用
            return True
            
        except Exception as e:
            # 阴影效果应用失败，静默处理
            return False


class EnhancedButton(ctk.CTkButton):
    """增强的按钮控件，支持特效"""
    
    def __init__(self, master, ui_effects=None, **kwargs):
        super().__init__(master, **kwargs)
        self.ui_effects = ui_effects or UIEffects()
        
        # 添加悬停效果
        self.ui_effects.add_hover_effect(self)
        
        # 绑定点击动画
        self.bind("<Button-1>", self.on_click_start)
        self.bind("<ButtonRelease-1>", self.on_click_end)
    
    def on_click_start(self, event):
        """点击开始动画"""
        self.configure(fg_color="#1f1f1f")  # 更深的颜色
    
    def on_click_end(self, event):
        """点击结束动画"""
        self.after(100, lambda: self.configure(fg_color=self._fg_color))  # 恢复原色


class EnhancedFrame(ctk.CTkFrame):
    """增强的框架控件，支持特效"""
    
    def __init__(self, master, ui_effects=None, **kwargs):
        super().__init__(master, **kwargs)
        self.ui_effects = ui_effects or UIEffects()


# 全局UI效果实例
ui_effects = UIEffects()
