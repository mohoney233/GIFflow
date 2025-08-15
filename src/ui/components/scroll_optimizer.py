#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
滚动性能优化补丁 - 专门解决滚轮残影问题
Scroll Performance Optimization Patch - Fix scroll ghosting issues
"""

import tkinter as tk
import customtkinter as ctk
from typing import Dict, Any, Optional

class ScrollPerformanceOptimizer:
    """滚动性能优化器"""
    
    def __init__(self, main_window):
        self.main_window = main_window
        self.scroll_timers: Dict[str, Any] = {}
        self.scroll_active = False
        self.original_update_methods = {}
        
    def optimize_scrollable_widget(self, scrollable_widget: ctk.CTkScrollableFrame, widget_id: str):
        """优化单个滚动组件的性能"""
        try:
            # 获取内部canvas
            canvas = scrollable_widget._parent_canvas
            if not canvas:
                return
                
            # 滚动优化处理
            def on_scroll_start(event=None):
                """滚动开始 - 暂停更新以提升性能"""
                if not self.scroll_active:
                    self.scroll_active = True
                    self._pause_all_updates()
                
                # 取消之前的恢复计时器
                if widget_id in self.scroll_timers:
                    self.main_window.after_cancel(self.scroll_timers[widget_id])
                
                # 设置新的恢复计时器
                self.scroll_timers[widget_id] = self.main_window.after(150, lambda: self._resume_updates(widget_id))
                
            def on_scroll_end():
                """滚动结束 - 恢复更新"""
                self._resume_updates(widget_id)
            
            # 绑定滚轮事件
            canvas.bind("<MouseWheel>", on_scroll_start, add="+")
            canvas.bind("<Button-4>", on_scroll_start, add="+")  # Linux上滚
            canvas.bind("<Button-5>", on_scroll_start, add="+")  # Linux下滚
            
            # 绑定拖拽滚动条事件
            scrollbar = scrollable_widget._scrollbar
            if scrollbar:
                scrollbar.bind("<Button-1>", lambda e: on_scroll_start(), add="+")
                scrollbar.bind("<B1-Motion>", lambda e: on_scroll_start(), add="+")
                scrollbar.bind("<ButtonRelease-1>", lambda e: self.main_window.after(100, on_scroll_end), add="+")
            
            # 优化canvas设置
            canvas.configure(
                scrollregion=canvas.bbox("all"),
                confine=True,  # 限制滚动范围
                highlightthickness=0,  # 去除高亮边框
            )
            
        except Exception as e:
            print(f"❌ 优化滚动组件失败 {widget_id}: {e}")
    
    def _pause_all_updates(self):
        """暂停所有UI更新"""
        try:
            # 暂停视觉效果
            if hasattr(self.main_window, 'pause_visual_effects'):
                self.main_window.pause_visual_effects()
            
            # 暂停动画
            self._pause_animations()
            
            # 暂停实时预览更新
            self._pause_preview_updates()
            
        except Exception as e:
            print(f"暂停更新失败: {e}")
    
    def _resume_updates(self, widget_id: str):
        """恢复UI更新"""
        try:
            # 清理计时器
            if widget_id in self.scroll_timers:
                del self.scroll_timers[widget_id]
            
            # 检查是否还有活动的滚动
            if not self.scroll_timers:
                self.scroll_active = False
                
                # 恢复视觉效果
                if hasattr(self.main_window, 'resume_visual_effects'):
                    self.main_window.resume_visual_effects()
                
                # 恢复动画
                self._resume_animations()
                
                # 恢复预览更新
                self._resume_preview_updates()
                
        except Exception as e:
            print(f"恢复更新失败: {e}")
    
    def _pause_animations(self):
        """暂停所有动画"""
        # 暂停图片查看器动画
        for attr_name in dir(self.main_window):
            attr = getattr(self.main_window, attr_name)
            if hasattr(attr, 'pause') and hasattr(attr, 'is_playing'):
                if attr.is_playing:
                    attr.pause()
                    self.original_update_methods[attr_name] = True
    
    def _resume_animations(self):
        """恢复动画"""
        for attr_name, was_playing in self.original_update_methods.items():
            if was_playing:
                attr = getattr(self.main_window, attr_name, None)
                if attr and hasattr(attr, 'play'):
                    attr.play()
        self.original_update_methods.clear()
    
    def _pause_preview_updates(self):
        """暂停预览更新"""
        # 查找并暂停压缩预览等实时更新
        for attr_name in dir(self.main_window):
            attr = getattr(self.main_window, attr_name)
            if hasattr(attr, '_preview_timer'):
                if attr._preview_timer:
                    self.main_window.after_cancel(attr._preview_timer)
                    attr._preview_timer = None
    
    def _resume_preview_updates(self):
        """恢复预览更新"""
        # 触发一次延迟更新
        for attr_name in dir(self.main_window):
            attr = getattr(self.main_window, attr_name)
            if hasattr(attr, 'schedule_preview_update'):
                self.main_window.after(200, attr.schedule_preview_update)


def apply_scroll_optimization(main_window):
    """为主窗口应用滚动优化"""
    optimizer = ScrollPerformanceOptimizer(main_window)
    
    # 优化主要的滚动组件
    if hasattr(main_window, 'tool_panel_container'):
        optimizer.optimize_scrollable_widget(
            main_window.tool_panel_container, 
            "tool_panel"
        )
    
    # 优化其他滚动组件
    scroll_widgets = []
    
    def find_scrollable_widgets(widget, path=""):
        """递归查找所有滚动组件"""
        try:
            if isinstance(widget, ctk.CTkScrollableFrame):
                scroll_widgets.append((widget, f"{path}/{widget.__class__.__name__}"))
            
            for child in widget.winfo_children():
                find_scrollable_widgets(child, f"{path}/{widget.__class__.__name__}")
        except:
            pass
    
    # 查找所有滚动组件
    find_scrollable_widgets(main_window)
    
    # 为每个滚动组件应用优化
    for i, (widget, path) in enumerate(scroll_widgets):
        optimizer.optimize_scrollable_widget(widget, f"scroll_{i}")
    
    return optimizer
