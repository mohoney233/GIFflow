#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
主窗口UI模块
Main Window UI Module
"""

import tkinter as tk
import customtkinter as ctk
from PIL import Image, ImageTk
import threading
import os
from tkinter import filedialog, messagebox

from ..core.image_processor import ImageProcessor
from ..core.logger_manager import get_logger, track_operation
from ..utils.thread_monitor import start_thread_monitoring, print_thread_status
from ..utils.progress_dialog import run_with_progress
from ..utils.async_image_loader import get_async_loader
from ..utils.resource_manager import get_app_icon
from .components.image_viewer import ImageViewer
from .components.animated_image_viewer import AnimatedImageViewer
from .components.smart_image_viewer import SmartImageViewer
from .components.tool_panel import ToolPanel
from .components.format_converter import FormatConverter
from .components.image_compressor import ImageCompressor
from .components.about_dialog import AboutDialog
from .dialogs.settings_dialog import SettingsDialog
from .effects import UIEffects, EnhancedButton, EnhancedFrame

class MainWindow(ctk.CTk):
    """主窗口类"""
    
    def __init__(self, config, clipboard_manager):
        """初始化主窗口"""
        super().__init__()
        
        self.config = config
        self.clipboard_manager = clipboard_manager
        self.image_processor = ImageProcessor()
        self.logger = get_logger()
        self.current_image = None
        self.current_animated_frames = None  # 存储动画帧
        self.ui_effects = UIEffects()  # 初始化UI效果管理器
        
        self.logger.debug("主窗口初始化开始")
        self.setup_window()
        self.setup_ui()
        self.setup_events()
        
        # 启动线程监控
        self.setup_thread_monitoring()
        
        # 启动剪切板监控
        # 暂时禁用剪贴板监控，避免意外触发复制事件
        # self.start_clipboard_monitor()
        self.logger.debug("主窗口初始化完成")
    
    def setup_thread_monitoring(self):
        """设置线程监控"""
        print("[STARTUP] 开始线程监控...")
        print_thread_status()  # 打印初始状态
        start_thread_monitoring(interval=3.0)  # 每3秒检查一次
    
    def setup_window(self):
        """设置窗口属性"""
        window_config = self.config.get("window", {})
        
        # 应用主题设置
        theme = self.config.get("ui.theme", "light")
        ctk.set_appearance_mode(theme)
        
        self.title("GIFflow - 动图处理器")
        
        # 设置窗口大小和位置
        width = window_config.get('width', 1000)
        height = window_config.get('height', 700)
        
        # 计算居中位置
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        x = (screen_width - width) // 2
        y = (screen_height - height) // 2
        
        self.geometry(f"{width}x{height}+{x}+{y}")
        self.minsize(window_config.get('min_width', 800), window_config.get('min_height', 600))
        
        if window_config.get('resizable', True):
            self.resizable(True, True)
        
        # 设置窗口图标和其他属性
        try:
            # 设置程序图标 - 使用资源管理器
            icon_path = get_app_icon()
            if icon_path:
                self.iconbitmap(icon_path)
                self.logger.debug(f"已设置应用图标: {icon_path}")
            else:
                self.logger.warning("未找到应用图标文件")
        except Exception as e:
            self.logger.debug(f"设置应用图标失败: {e}")
        
        # 确保窗口可以正常拖拽
        self.update_idletasks()
        
        # 延迟应用视觉特效，确保窗口完全初始化
        self.after(500, self.apply_visual_effects)
    
    def apply_visual_effects(self):
        """应用视觉特效"""
        try:
            # 检查是否启用视觉效果
            visual_effects_enabled = self.config.get("ui.visual_effects", True)
            
            if not visual_effects_enabled:
                self.logger.debug("视觉效果已禁用，跳过特效应用")
                return
            
            # 应用毛玻璃效果
            self.ui_effects.apply_blur_effect(self)
            
            # 应用窗口阴影
            self.ui_effects.add_shadow_effect(self)
            
            # 只为核心按钮添加轻量呼吸效果，减少动画数量
            self.ui_effects.start_breathing_effect(
                self.settings_btn, 
                color_start="#1f538d", 
                color_end="#2b6cb8", 
                duration=4.0  # 延长动画周期，降低CPU占用
            )
            
            # 移除其他呼吸动画以提升性能
            # 注释掉多余的动画效果
            
            self.logger.debug("视觉特效已成功应用")
            
        except Exception as e:
            self.logger.debug(f"视觉特效应用失败: {e}")
    
    def optimize_scroll_performance(self):
        """优化滚动性能"""
        try:
            # 获取内部的canvas并优化设置
            canvas = self.tool_panel_container._parent_canvas
            if canvas:
                # 设置滚动区域
                canvas.configure(scrollregion=canvas.bbox("all"))
                
                # 启用双缓冲以减少残影
                canvas.update_idletasks()
                
                # 滚动计时器
                scroll_timer = None
                
                # 绑定滚动事件以优化性能
                def on_scroll_start(event):
                    """滚动开始时立即暂停视觉效果"""
                    nonlocal scroll_timer
                    
                    # 立即暂停所有视觉效果
                    self.pause_visual_effects()
                    
                    # 取消之前的恢复定时器
                    if scroll_timer:
                        self.after_cancel(scroll_timer)
                    
                    # 设置新的恢复定时器（滚动停止200ms后恢复）
                    scroll_timer = self.after(200, self.resume_visual_effects)
                    
                    # 继续正常的滚动处理
                    return True
                
                # 绑定鼠标滚轮事件
                canvas.bind("<MouseWheel>", on_scroll_start)
                canvas.bind("<Button-4>", on_scroll_start)  # Linux
                canvas.bind("<Button-5>", on_scroll_start)  # Linux
                
                # 绑定滚动条滚动事件
                scrollbar = self.tool_panel_container._scrollbar
                if scrollbar:
                    def on_scrollbar_start(event):
                        self.pause_visual_effects()
                        if scroll_timer:
                            self.after_cancel(scroll_timer)
                        scroll_timer = self.after(200, self.resume_visual_effects)
                    
                    scrollbar.bind("<Button-1>", on_scrollbar_start)
                    scrollbar.bind("<B1-Motion>", on_scrollbar_start)
                
                self.logger.debug("滚动性能优化已应用")
                
        except Exception as e:
            self.logger.debug(f"滚动性能优化失败: {e}")
    
    def apply_advanced_scroll_optimization(self):
        """应用高级滚动优化"""
        try:
            from .components.scroll_optimizer import apply_scroll_optimization
            self.scroll_optimizer = apply_scroll_optimization(self)
            self.logger.info("高级滚动优化已应用")
        except Exception as e:
            self.logger.debug(f"高级滚动优化失败: {e}")
    
    def initialize_thread_management(self):
        """初始化线程管理优化"""
        try:
            from .components.thread_manager import get_thread_manager, optimize_existing_threads
            
            # 分析当前线程使用情况
            thread_types = optimize_existing_threads()
            
            # 初始化线程管理器
            self.thread_manager = get_thread_manager()
            
            self.logger.info(f"线程管理器已初始化 - 优化前线程数: {sum(thread_types.values())}")
            
        except Exception as e:
            self.logger.debug(f"线程管理初始化失败: {e}")
    
    def make_draggable(self, widget):
        """让指定的widget可以用于拖拽窗口 - 性能优化版"""
        def start_drag(event):
            # 简化检查 - 只检查直接目标
            target = event.widget
            
            # 如果点击的是交互元素，不处理拖拽
            if isinstance(target, (ctk.CTkButton, ctk.CTkEntry, ctk.CTkSlider, 
                                 ctk.CTkSwitch, ctk.CTkCheckBox, ctk.CTkRadioButton,
                                 ctk.CTkOptionMenu, ctk.CTkComboBox, ctk.CTkTextbox,
                                 ctk.CTkScrollbar)):
                return "break"
            
            # 记录初始位置
            widget.start_x = event.x_root
            widget.start_y = event.y_root
            widget.window_x = self.winfo_x()
            widget.window_y = self.winfo_y()
            widget.dragging = False
            return "break"
            
        def on_drag(event):
            if not hasattr(widget, 'start_x'):
                return "break"
                
            dx = abs(event.x_root - widget.start_x)
            dy = abs(event.y_root - widget.start_y)
            
            # 开始拖拽时暂停视觉效果
            if dx > 3 or dy > 3:
                if not widget.dragging:
                    widget.dragging = True
                    # 暂停所有动画和特效以提升拖拽性能
                    self.pause_visual_effects()
                    
                # 使用更高效的窗口移动方式
                x = widget.window_x + (event.x_root - widget.start_x)
                y = widget.window_y + (event.y_root - widget.start_y)
                self.geometry(f"+{x}+{y}")
            return "break"
        
        def end_drag(event):
            """结束拖拽并恢复视觉效果"""
            if hasattr(widget, 'dragging') and widget.dragging:
                widget.dragging = False
                # 恢复视觉效果
                self.resume_visual_effects()
                
            # 清理拖拽状态
            for attr in ['start_x', 'start_y', 'window_x', 'window_y']:
                if hasattr(widget, attr):
                    delattr(widget, attr)
            return "break"

        # 绑定事件
        widget.bind("<Button-1>", start_drag, add='+')
        widget.bind("<B1-Motion>", on_drag, add='+')
        widget.bind("<ButtonRelease-1>", end_drag, add='+')
    
    def pause_visual_effects(self):
        """暂停视觉效果以提升拖拽性能"""
        try:
            if hasattr(self, 'ui_effects'):
                # 暂停所有呼吸动画
                self.ui_effects.pause_all_effects()
        except:
            pass
    
    def resume_visual_effects(self):
        """恢复视觉效果"""
        try:
            if hasattr(self, 'ui_effects'):
                # 延迟恢复，确保拖拽完全结束
                self.after(100, self.ui_effects.resume_all_effects)
        except:
            pass
    
    def setup_ui(self):
        """设置用户界面"""
        # 创建主框架
        self.main_frame = ctk.CTkFrame(self)
        self.main_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # 让特定的非交互区域可以拖拽，避免影响按钮
        # self.make_draggable(self.main_frame)  # 暂时注释掉主框架拖拽
        
        # 创建顶部菜单栏
        self.create_menu_bar()
        
        # 创建主要内容区域
        self.content_frame = ctk.CTkFrame(self.main_frame)
        self.content_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        # 让内容区域也可以拖拽（空白区域） - 暂时注释掉避免影响按钮
        # self.make_draggable(self.content_frame)
        
        # 创建左侧工具面板 - 使用ScrollableFrame以防止按钮被遮挡
        self.tool_panel_container = ctk.CTkScrollableFrame(
            self.content_frame,
            width=200,
            label_text="工具面板"
        )
        self.tool_panel_container.pack(side="left", fill="y", padx=(0, 5))
        
        # 优化滚动性能 - 减少滚动时的重绘问题
        self.optimize_scroll_performance()
        
        # 应用高级滚动优化器
        self.apply_advanced_scroll_optimization()
        
        # 初始化线程管理器
        self.initialize_thread_management()
        
        # 创建工具面板
        self.tool_panel = ToolPanel(
            self.tool_panel_container, 
            on_paste_click=self.paste_from_clipboard,
            on_open_click=self.open_file,
            on_save_click=self.save_image,
            on_copy_click=self.copy_to_clipboard
        )
        self.tool_panel.pack(fill="x", padx=5, pady=5)
        
        # 创建右侧主要工作区域，改进样式
        self.work_area = ctk.CTkTabview(
            self.content_frame,
            corner_radius=12,
            border_width=2,
            border_color=("#d0d0d0", "#505050"),
            segmented_button_fg_color=("#f0f0f0", "#2b2b2b"),
            segmented_button_selected_color=("#1f538d", "#2b6cb8"),
            segmented_button_selected_hover_color=("#2b6cb8", "#3d7bc9")
        )
        self.work_area.pack(side="right", fill="both", expand=True, padx=(0, 8))
        
        # 添加选项卡
        self.setup_tabs()
        
        # 创建状态栏
        self.create_status_bar()
    
    def create_menu_bar(self):
        """创建菜单栏"""
        self.menu_frame = ctk.CTkFrame(self.main_frame, height=45)
        self.menu_frame.pack(fill="x", padx=5, pady=(5, 0))
        self.menu_frame.pack_propagate(False)
        
        # 让菜单栏可以用于拖拽窗口
        # 暂时注释掉所有拖拽功能以调试问题
        # self.make_draggable(self.menu_frame)
        
        # 按钮容器，改善对齐 - 先创建右侧按钮
        button_frame = EnhancedFrame(
            self.menu_frame, 
            ui_effects=self.ui_effects,
            fg_color="transparent"
        )
        button_frame.pack(side="right", padx=(10, 20), pady=5)
        
        # 标题标签 - 居中显示，移除图标
        self.title_label = ctk.CTkLabel(
            self.menu_frame, 
            text="GIFflow", 
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=("#2b2b2b", "#ffffff")  # 深色/浅色主题适配
        )
        self.title_label.pack(pady=8, fill="x", expand=True)
        # 重新启用标题标签拖拽，使用改进的安全方法
        self.make_draggable(self.title_label)
        
        # 设置按钮
        self.settings_btn = EnhancedButton(
            button_frame, 
            ui_effects=self.ui_effects,
            text="设置", 
            width=90,
            height=35,
            font=ctk.CTkFont(size=14),
            corner_radius=8,
            command=self.show_settings
        )
        self.settings_btn.pack(side="left", padx=(0, 8))
        
        # 帮助菜单按钮
        self.help_menu_btn = EnhancedButton(
            button_frame, 
            ui_effects=self.ui_effects,
            text="❓  帮助", 
            width=90,
            height=35,
            font=ctk.CTkFont(size=14),
            corner_radius=8,
            command=self.show_about
        )
        self.help_menu_btn.pack(side="left")
    
    def setup_tabs(self):
        """设置选项卡"""
        # 智能图片查看器选项卡 - 支持静态和动画
        self.work_area.add("图片预览")
        self.smart_viewer = SmartImageViewer(self.work_area.tab("图片预览"))
        self.smart_viewer.pack(fill="both", expand=True)
        
        # 格式转换选项卡
        self.work_area.add("格式转换")
        self.format_converter = FormatConverter(
            self.work_area.tab("格式转换"),
            self.image_processor,
            on_convert=self.on_format_convert
        )
        self.format_converter.pack(fill="both", expand=True)
        
        # 图片压缩选项卡
        self.work_area.add("图片压缩")
        self.image_compressor = ImageCompressor(
            self.work_area.tab("图片压缩"),
            self.image_processor,
            on_compress=self.on_image_compress
        )
        self.image_compressor.pack(fill="both", expand=True)
    
    def create_status_bar(self):
        """创建状态栏"""
        self.status_frame = EnhancedFrame(
            self.main_frame, 
            ui_effects=self.ui_effects,
            height=35,
            corner_radius=8,
            border_width=1,
            border_color=("#cccccc", "#404040")
        )
        self.status_frame.pack(fill="x", padx=8, pady=(0, 8))
        self.status_frame.pack_propagate(False)
        
        # 移除状态栏拖拽以提升性能
        
        # 左侧状态容器
        left_status_frame = ctk.CTkFrame(self.status_frame, fg_color="transparent")
        left_status_frame.pack(side="left", fill="x", expand=True, padx=5, pady=5)
        
        self.status_label = ctk.CTkLabel(
            left_status_frame, 
            text="就绪 - 请粘贴或打开图片文件", 
            font=ctk.CTkFont(size=12, weight="normal"),
            anchor="w"
        )
        self.status_label.pack(side="left", padx=(10, 0), pady=0, fill="x", expand=True)
        # 移除状态标签拖拽以提升性能
    
    def setup_events(self):
        """设置事件绑定"""
        # 窗口关闭事件
        self.protocol("WM_DELETE_WINDOW", self.on_closing)
        
        # 键盘快捷键 - 只绑定到主窗口，避免与拖拽事件冲突
        self.bind("<Control-v>", lambda e: self.paste_from_clipboard())
        self.bind("<Control-o>", lambda e: self.open_file())
        self.bind("<Control-s>", lambda e: self.save_image())
        # 实现更安全的Ctrl+C绑定
        self.bind("<Control-c>", self.safe_ctrl_c_handler)
        
        # 初始化复制控制变量
        self._last_real_keypress = 0
        self._dragging = False
        self.bind("<F11>", lambda e: self.toggle_fullscreen())
        self.bind("<Escape>", lambda e: self.exit_fullscreen())
        
        # 确保窗口能够接收焦点以响应键盘事件
        self.focus_set()
        
        # 窗口状态变量
        self.is_fullscreen = False
        self.is_maximized = False
        self.normal_geometry = None
    
    def toggle_fullscreen(self):
        """切换全屏状态"""
        if self.is_fullscreen:
            self.exit_fullscreen()
        else:
            self.enter_fullscreen()
    
    def enter_fullscreen(self):
        """进入全屏"""
        if not self.is_fullscreen:
            self.normal_geometry = self.geometry()
            self.attributes('-fullscreen', True)
            self.is_fullscreen = True
    
    def exit_fullscreen(self):
        """退出全屏"""
        if self.is_fullscreen:
            self.attributes('-fullscreen', False)
            if self.normal_geometry:
                self.geometry(self.normal_geometry)
            self.is_fullscreen = False
    
    def safe_ctrl_c_handler(self, event):
        """简化的Ctrl+C处理器 - 静默执行"""
        try:
            # 基本验证
            if not event or not hasattr(event, 'keycode') or event.keycode != 67:
                return "break"
                
            if not hasattr(event, 'state') or not (event.state & 4):
                return "break"
            
            # 静默执行复制操作
            self.copy_to_clipboard_if_available()
            
        except Exception:
            pass  # 静默处理错误
        
        return "break"
    
    def rebind_ctrl_c(self):
        """重新绑定Ctrl+C事件"""
        try:
            self.bind('<Control-c>', self.safe_ctrl_c_handler)
        except Exception:
            pass
    
    def is_child_widget(self, widget):
        """检查widget是否是主窗口的子组件"""
        try:
            parent = widget
            for _ in range(10):  # 检查最多10级父元素
                parent = parent.master
                if parent == self:
                    return True
                if parent is None:
                    break
            return False
        except:
            return False

    def copy_to_clipboard_if_available(self):
        """只有在有图片时才复制到剪贴板（静默版本）"""
        # 添加防重复调用机制
        if hasattr(self, '_copying_in_progress') and self._copying_in_progress:
            return
            
        if not self.current_image and not (self.current_animated_frames and self.current_animated_frames.get('frames')):
            # 静默返回，不显示警告
            return
        
        # 设置复制状态标志
        self._copying_in_progress = True
        try:
            # 完全静默复制 - 不要任何弹窗
            # 直接调用智能复制逻辑，但是静默版本
            self.silent_copy_to_clipboard()
            
        except Exception as e:
            print(f"复制操作出错: {e}")
        finally:
            # 重置复制状态标志
            self._copying_in_progress = False
    
    def silent_copy_to_clipboard(self):
        """静默复制到剪贴板 - 无弹窗版本"""
        try:
            # 检查是否有动画帧
            if self.current_animated_frames and self.current_animated_frames.get('frames'):
                # 静默复制动画的第一帧作为静态图片
                frames = self.current_animated_frames['frames']
                if frames:
                    self.clipboard_manager.set_image(frames[0])
            
            # 如果有静态图片
            elif self.current_image:
                self.clipboard_manager.set_image(self.current_image)
                    
        except Exception as e:
            pass  # 静默处理异常
    
    def start_clipboard_monitor(self):
        """启动剪切板监控（已禁用）"""
        # 剪切板监控功能已移除
        pass
    
    def paste_from_clipboard(self):
        """从剪切板粘贴图片"""
        try:
            self.logger.info_console("开始从剪贴板粘贴图片")
            
            # 首先尝试获取动画图片
            animated_result = self.clipboard_manager.get_animated_image()
            
            if animated_result:
                import hashlib
                
                # 获得了动画图片
                frames, durations, loop = animated_result
                
                print(f"\n🎬 [主窗口] 加载动画图片:")
                print(f"   - 帧数: {len(frames)}")
                if frames:
                    first_frame_bytes = frames[0].tobytes()
                    first_frame_hash = hashlib.md5(first_frame_bytes).hexdigest()[:8]
                    print(f"   - 第一帧: {frames[0].size}, 模式: {frames[0].mode}, 哈希: {first_frame_hash}")
                
                self.current_animated_frames = {
                    'frames': frames,
                    'durations': durations,
                    'loop': loop
                }
                
                # 使用智能查看器显示动画
                self.smart_viewer.set_frames(frames, durations, loop)
                
                # 切换到图片预览选项卡
                self.work_area.set("图片预览")
                
                self.update_status(f"成功加载动画图片 ({len(frames)} 帧)")
                self.logger.log_operation("从剪贴板粘贴动画", f"{len(frames)}帧", True)
                
                # 使用第一帧作为静态图片供其他组件使用
                first_frame = frames[0]
                self.current_image = first_frame
                
                old_first_bytes = self.current_image.tobytes() if self.current_image else b''
                old_hash = hashlib.md5(old_first_bytes).hexdigest()[:8] if old_first_bytes else 'None'
                new_first_bytes = first_frame.tobytes()
                new_hash = hashlib.md5(new_first_bytes).hexdigest()[:8]
                
                print(f"   - 设置current_image: {old_hash} -> {new_hash}")
                
                # 为其他组件设置图片和动图数据
                print(f"   - 更新工具组件...")
                for component in [self.format_converter, self.image_compressor]:
                    component.set_image(first_frame)
                    # 如果组件支持动图，也传递动图数据
                    if hasattr(component, 'set_animated_frames'):
                        component.set_animated_frames(frames, durations, loop)
                
                print(f"   - 动画图片加载完成\n")
                    
            else:
                # 尝试获取静态图片
                image = self.clipboard_manager.get_image()
                if image:
                    self.current_image = image
                    self.current_animated_frames = None  # 清除动画数据
                    
                    # 使用智能查看器显示静态图片
                    self.smart_viewer.set_image(image)
                    
                    # 切换到图片预览选项卡
                    self.work_area.set("图片预览")
                    
                    # 为其他组件设置图片
                    for component in [self.format_converter, self.image_compressor]:
                        if hasattr(component, 'set_static_image'):
                            component.set_static_image(image)
                        else:
                            component.set_image(image)
                    
                    self.update_status("已从剪切板加载图片")
                    
                    # 记录图片信息
                    image_info = {
                        'size': image.size,
                        'format': getattr(image, 'format', 'Unknown')
                    }
                    self.logger.log_image_operation("从剪贴板粘贴静态图片", image_info, True)
                else:
                    messagebox.showwarning("警告", "剪切板中没有图片")
                    self.logger.warning("剪贴板中没有找到图片")
                    
        except Exception as e:
            self.logger.exception(f"从剪切板粘贴图片失败: {e}")
            messagebox.showerror("错误", f"从剪切板粘贴图片失败:\n{e}")
    
    def open_file(self):
        """打开文件"""
        try:
            file_path = filedialog.askopenfilename(
                title="选择图片文件",
                filetypes=[
                    ("所有图片", "*.png *.jpg *.jpeg *.gif *.bmp *.webp *.tiff"),
                    ("PNG", "*.png"),
                    ("JPEG", "*.jpg *.jpeg"),
                    ("GIF", "*.gif"),
                    ("BMP", "*.bmp"),
                    ("WebP", "*.webp"),
                    ("TIFF", "*.tiff"),
                    ("所有文件", "*.*")
                ]
            )
            
            if file_path:
                self.logger.info_console(f"打开文件: {os.path.basename(file_path)}")
                
                # 检查文件大小，决定使用同步还是异步加载
                file_size = os.path.getsize(file_path)
                if file_size > 2 * 1024 * 1024:  # 2MB以上使用异步加载
                    print(f"[BIGFILE] 检测到大文件 ({file_size / 1024 / 1024:.1f}MB)，使用异步加载")
                    self._load_file_async(file_path, file_size)
                else:
                    self._load_normal_file(file_path)
        
        except Exception as e:
            messagebox.showerror("错误", f"打开文件失败:\n{e}")
    
    def _load_file_async(self, file_path: str, file_size: int):
        """使用异步加载器加载大文件"""
        # 显示加载状态
        self._show_loading_state(f"正在加载 {os.path.basename(file_path)}...")
        
        # 先显示快速预览（如果可能）
        self._try_show_quick_preview(file_path)
        
        # 异步加载回调
        def on_load_success(result):
            """加载成功回调"""
            try:
                self.after_idle(lambda: self._handle_async_load_result(result, file_path))
            except Exception as e:
                print(f"[ERROR] 异步加载回调失败: {e}")
                self.after_idle(lambda: self._hide_loading_state())
        
        def on_load_error(error):
            """加载失败回调"""
            print(f"[ERROR] 异步加载失败: {error}")
            self.after_idle(lambda: self._show_error_state(f"加载失败: {error}"))
        
        def on_progress(progress, message):
            """进度回调"""
            self.after_idle(lambda: self._update_loading_progress(progress, message))
        
        # 启动异步加载
        async_loader = get_async_loader()
        task_id = async_loader.load_async(
            file_path=file_path,
            callback=on_load_success,
            error_callback=on_load_error,
            progress_callback=on_progress
        )
        
        print(f"[ASYNC] 已启动异步加载任务: {task_id}")
    
    def _try_show_quick_preview(self, file_path: str):
        """尝试显示快速预览"""
        try:
            # 快速检查是否是图片文件
            if not file_path.lower().endswith(('.jpg', '.jpeg', '.png', '.webp', '.bmp')):
                return
            
            # 快速加载缩略图
            with Image.open(file_path) as image:
                # 创建小尺寸预览
                image.thumbnail((400, 400), Image.Resampling.NEAREST)  # 使用最快的重采样
                
                # 立即显示预览
                self.smart_viewer.set_image(image.copy())
                self.work_area.set("图片预览")
                
                print(f"[PREVIEW] 显示快速预览: {image.size}")
                
        except Exception as e:
            print(f"快速预览失败: {e}")  # 失败不影响主要加载流程
    
    def _handle_async_load_result(self, result: dict, file_path: str):
        """处理异步加载结果"""
        try:
            self._hide_loading_state()
            
            if result['type'] == 'static':
                # 静态图片
                image = result['image']
                print(f"[SUCCESS] 静态图片加载完成: {image.size}")
                
                # 使用预览缓存管理器
                if hasattr(self, 'preview_cache'):
                    preview_result = self.preview_cache.get_or_create_preview(image)
                    if preview_result and preview_result['preview']:
                        display_image = preview_result['preview']
                        print(f"[CACHE] 使用缓存预览: {preview_result['info']}")
                    else:
                        display_image = image
                        print("[GENERATE] 生成新的预览图片...")
                else:
                    display_image = image
                
                # 设置图片到查看器
                self.smart_viewer.set_image(display_image)
                
                # 启动异步预处理
                if hasattr(self, 'preview_cache'):
                    self.preview_cache.start_async_preprocessing(image)
                
                # 切换到预览标签页
                self.work_area.set("图片预览")
                
            elif result['type'] == 'animation':
                # 动画图片
                frames = result['frames']
                durations = result['durations']
                loop = result['loop']
                
                print(f"[SUCCESS] 加载了{len(frames)}帧动画")
                
                # 设置动画数据到主窗口
                self.current_animated_frames = {
                    'frames': frames,
                    'durations': durations,
                    'loop': loop
                }
                
                # 使用第一帧作为静态图片供其他组件使用
                if frames:
                    first_frame = frames[0]
                    self.current_image = first_frame
                    
                    # 为其他组件设置图片和动图数据
                    for component in [self.format_converter, self.image_compressor]:
                        component.set_image(first_frame)
                        # 如果组件支持动图，也传递动图数据
                        if hasattr(component, 'set_animated_frames'):
                            component.set_animated_frames(frames, durations, loop)
                
                # 显示动画
                self.smart_viewer.set_frames(frames, durations, loop)
                self.work_area.set("图片预览")
                
                # 更新状态
                file_path = result.get('file_path', '动画文件')
                self.update_status(f"已加载动画文件: {os.path.basename(file_path)} ({len(frames)} 帧)")
            
        except Exception as e:
            print(f"[ERROR] 处理异步加载结果失败: {e}")
            self._show_error_state(f"处理加载结果失败: {e}")
    
    def _show_loading_state(self, message: str):
        """显示加载状态"""
        # 可以在这里添加加载指示器
        print(f"⏳ {message}")
        # 如果有状态栏，可以在这里更新状态
    
    def _update_loading_progress(self, progress: float, message: str):
        """更新加载进度"""
        print(f"[PROGRESS] [{progress:.1%}] {message}")
        # 可以在这里更新进度条
    
    def _hide_loading_state(self):
        """隐藏加载状态"""
        print("[SUCCESS] 加载完成")
        # 隐藏加载指示器
    
    def _show_error_state(self, error_message: str):
        """显示错误状态"""
        print(f"[ERROR] {error_message}")
        messagebox.showerror("加载失败", error_message)
        self._hide_loading_state()
    
    def _load_large_file(self, file_path, file_size):
        """加载大文件（带进度显示）"""
        def load_task(progress_callback):
            progress_callback(0.1, f"分析文件...")
            
            # 检查是否是动画文件
            if self.image_processor.is_animated_file(file_path):
                progress_callback(0.2, f"检测到动画文件，开始加载帧...")
                
                # 修改image_processor以支持进度回调
                animation_info = self.image_processor.get_animation_info_from_file(file_path, progress_callback)
                
                if not animation_info or not animation_info.get('is_animated', False):
                    raise ValueError("无法加载动画文件，可能是文件损坏或格式不支持")
                
                frames = animation_info.get('frames', [])
                durations = animation_info.get('durations', [])
                loop = animation_info.get('loop', 0)
                
                if not frames:
                    raise ValueError("动画文件中没有有效帧")
                
                progress_callback(0.95, f"完成{len(frames)}帧动画处理...")
                
                return {
                    'type': 'animation',
                    'frames': frames,
                    'durations': durations,
                    'loop': loop,
                    'file_path': file_path
                }
            else:
                progress_callback(0.3, f"加载静态图片...")
                
                image = Image.open(file_path)
                original_size = image.size
                
                # 大文件优化 - 使用分步缩放
                if file_size > 10 * 1024 * 1024 and max(image.size) > 4000:
                    progress_callback(0.5, f"优化大图片 ({original_size[0]}x{original_size[1]})...")
                    
                    # 使用更高效的分步缩放方法
                    target_max = 4000
                    current_max = max(image.size)
                    
                    # 如果需要大幅缩放，先用快速方法缩小到中等尺寸
                    if current_max > target_max * 2:
                        progress_callback(0.6, f"第一步快速缩放...")
                        intermediate_ratio = (target_max * 1.5) / current_max
                        intermediate_size = (
                            int(image.size[0] * intermediate_ratio), 
                            int(image.size[1] * intermediate_ratio)
                        )
                        image = image.resize(intermediate_size, Image.Resampling.NEAREST)
                    
                    progress_callback(0.8, f"高质量缩放...")
                    # 然后用高质量方法缩放到最终尺寸
                    final_ratio = target_max / max(image.size)
                    final_size = (
                        int(image.size[0] * final_ratio), 
                        int(image.size[1] * final_ratio)
                    )
                    image = image.resize(final_size, Image.Resampling.LANCZOS)
                    
                    print(f"   📏 图片已缩放: {original_size} -> {image.size}")
                
                progress_callback(0.9, f"完成加载...")
                
                return {
                    'type': 'static',
                    'image': image,
                    'file_path': file_path
                }
        
        def on_success(result):
            """加载成功回调"""
            try:
                if result['type'] == 'animation':
                    self._set_animation_result(result)
                else:
                    self._set_static_result(result)
            except Exception as e:
                messagebox.showerror("错误", f"处理加载结果失败:\n{e}")
        
        def on_error(error):
            """加载失败回调"""
            messagebox.showerror("错误", f"加载文件失败:\n{error}")
        
        # 启动带进度的任务
        run_with_progress(
            parent=self,
            task_func=load_task,
            title="加载大文件",
            message=f"正在加载 {os.path.basename(file_path)} ({file_size / 1024 / 1024:.1f}MB)...",
            callback=on_success,
            error_callback=on_error
        )
    
    def _load_normal_file(self, file_path):
        """加载普通文件（无进度显示）"""
        # 首先检查是否是动画文件
        if self.image_processor.is_animated_file(file_path):
            print(f"🎬 [文件处理] 检测到动画文件，开始加载...")
            
            # 加载动画文件
            animation_info = self.image_processor.get_animation_info_from_file(file_path, None)
            
            # 检查是否成功获取动画信息
            if not animation_info or not animation_info.get('is_animated', False):
                print(f"[ERROR] 动画信息获取失败或文件不是有效的动画")
                messagebox.showerror("错误", f"无法加载动画文件:\n{file_path}\n可能是文件损坏或格式不支持")
                return
            
            result = {
                'type': 'animation',
                'frames': animation_info.get('frames', []),
                'durations': animation_info.get('durations', []),
                'loop': animation_info.get('loop', 0),
                'file_path': file_path
            }
            self._set_animation_result(result)
        else:
            print(f"[PROCESSING] 静态图片文件，开始加载...")
            
            try:
                with Image.open(file_path) as image:
                    # 强制加载图片
                    image.load()
                    
                    # 处理特殊格式，特别是GIF
                    if image.mode == 'P':
                        # 调色板模式（通常是GIF）
                        if 'transparency' in image.info:
                            # 有透明度，转为RGBA
                            processed_image = image.convert('RGBA')
                        else:
                            # 无透明度，转为RGB
                            processed_image = image.convert('RGB')
                    elif image.mode in ('LA', 'L'):
                        # 灰度图转RGB
                        if image.mode == 'LA':
                            processed_image = image.convert('RGBA')
                        else:
                            processed_image = image.convert('RGB')
                    else:
                        processed_image = image.copy()
                    
                    result = {
                        'type': 'static',
                        'image': processed_image,
                        'file_path': file_path
                    }
                    self._set_static_result(result)
                    
            except Exception as e:
                print(f"[ERROR] 静态图片加载失败: {e}")
                messagebox.showerror("错误", f"无法加载图片文件:\n{file_path}\n错误详情: {e}")
    
    def _set_animation_result(self, result):
        """设置动画加载结果"""
        frames = result['frames']
        durations = result['durations']
        loop = result['loop']
        file_path = result['file_path']
        
        if not frames:
            messagebox.showerror("错误", "动画文件中没有有效帧")
            return
        
        print(f"[SUCCESS] 加载了{len(frames)}帧动画")
        
        self.current_animated_frames = {
            'frames': frames,
            'durations': durations,
            'loop': loop
        }
        
        # 使用智能查看器显示动画
        self.smart_viewer.set_frames(frames, durations, loop)
        
        # 切换到图片预览选项卡
        self.work_area.set("图片预览")
        
        self.update_status(f"已加载动画文件: {os.path.basename(file_path)} ({len(frames)} 帧)")
        
        # 使用第一帧作为静态图片供其他组件使用
        first_frame = frames[0]
        self.current_image = first_frame
        
        # 为其他组件设置图片和动图数据
        for component in [self.format_converter, self.image_compressor]:
            component.set_image(first_frame)
            # 如果组件支持动图，也传递动图数据
            if hasattr(component, 'set_animated_frames'):
                component.set_animated_frames(frames, durations, loop)
    
    def _set_static_result(self, result):
        """设置静态图片加载结果"""
        image = result['image']
        file_path = result['file_path']
        
        print(f"[SUCCESS] 静态图片加载完成: {image.size}")
        
        self.current_animated_frames = None  # 清除动画数据
        self.current_image = image
        
        # 使用智能查看器显示静态图片
        self.smart_viewer.set_image(image)
        
        # 切换到图片预览选项卡
        self.work_area.set("图片预览")
        
        # 为其他组件设置图片
        for component in [self.format_converter, self.image_compressor]:
            if hasattr(component, 'set_static_image'):
                component.set_static_image(image)
            else:
                component.set_image(image)
        
        self.update_status(f"已加载文件: {os.path.basename(file_path)}")
    
    def save_image(self):
        """保存图片"""
        if not self.current_image and not self.current_animated_frames:
            messagebox.showwarning("警告", "没有图片可保存")
            return
        
        try:
            # 如果有动画帧，提供动画格式选项
            if self.current_animated_frames:
                file_path = filedialog.asksaveasfilename(
                    title="保存动画图片",
                    defaultextension=".gif",
                    filetypes=[
                        ("GIF 动画", "*.gif"),
                        ("WebP 动画", "*.webp"),
                        ("PNG (第一帧)", "*.png"),
                        ("JPEG (第一帧)", "*.jpg")
                    ]
                )
                
                if file_path:
                    file_ext = os.path.splitext(file_path)[1].lower()
                    if file_ext in ['.gif', '.webp']:
                        # 保存动画
                        frames = self.current_animated_frames['frames']
                        durations = self.current_animated_frames['durations']
                        loop = self.current_animated_frames['loop']
                        
                        if self.image_processor.save_animated_image(frames, file_path, durations, loop):
                            self.logger.info_console(f"💾 动画已保存: {os.path.basename(file_path)}")
                            self.update_status(f"已保存动画到: {os.path.basename(file_path)}")
                            messagebox.showinfo("成功", "动画图片保存成功!")
                        else:
                            self.logger.error("保存动画文件失败")
                            messagebox.showerror("错误", "保存动画失败")
                    else:
                        # 保存第一帧
                        if self.image_processor.save_image(self.current_image, file_path):
                            self.logger.info_console(f"💾 图片已保存: {os.path.basename(file_path)}")
                            self.update_status(f"已保存第一帧到: {os.path.basename(file_path)}")
                            messagebox.showinfo("成功", "图片保存成功!")
                        else:
                            self.logger.error("保存图片文件失败")
                            messagebox.showerror("错误", "保存图片失败")
            else:
                # 普通静态图片保存
                file_path = filedialog.asksaveasfilename(
                    title="保存图片",
                    defaultextension=".png",
                    filetypes=[
                        ("PNG", "*.png"),
                        ("JPEG", "*.jpg"),
                        ("GIF", "*.gif"),
                        ("BMP", "*.bmp"),
                        ("WebP", "*.webp"),
                        ("TIFF", "*.tiff")
                    ]
                )
                
                if file_path:
                    if self.image_processor.save_image(self.current_image, file_path):
                        self.logger.info_console(f"💾 图片已保存: {os.path.basename(file_path)}")
                        self.update_status(f"已保存到: {os.path.basename(file_path)}")
                        messagebox.showinfo("成功", "图片保存成功!")
                    else:
                        self.logger.error("保存图片文件失败")
                        messagebox.showerror("错误", "保存图片失败")
        
        except Exception as e:
            self.logger.error(f"保存图片时发生异常: {e}")
            messagebox.showerror("错误", f"保存图片失败:\n{e}")
    
    def copy_to_clipboard(self):
        """复制到剪切板"""
        try:
            # 先检查是否有图片
            if not self.current_image and not (self.current_animated_frames and self.current_animated_frames.get('frames')):
                messagebox.showwarning("警告", "没有图片可复制")
                self.logger.warning("尝试复制图片但当前没有图片")
                return
            
            # 检查是否有动画帧
            if self.current_animated_frames and self.current_animated_frames.get('frames'):
                self.logger.info_console("📋 开始复制动画到剪贴板")
                
                # 创建对话框让用户选择格式
                result = messagebox.askyesnocancel(
                    "复制动画图片", 
                    "检测到动画图片！请选择复制方式：\n" +
                    "✅ 是：复制为GIF动画文件\n" +
                    "🖼️ 否：仅复制静态图片（当前帧）\n" +
                    "❌ 取消：取消复制操作",
                    icon='question'
                )
                
                if result is None:  # 用户点击取消
                    return
                elif result:  # 用户选择GIF动画
                    frames = self.current_animated_frames['frames']
                    durations = self.current_animated_frames.get('durations', [100] * len(frames))
                    success = self.clipboard_manager.set_animated_image(frames, durations, 'GIF')
                    if success:
                        self.update_status(f"动画GIF已复制到剪切板 ({len(frames)} 帧)")
                        messagebox.showinfo("复制成功", f"✅ 动画GIF已复制到剪切板!\n\n📊 帧数: {len(frames)}\n💡 可以粘贴到支持动画的应用中")
                        self.logger.log_operation("复制动画到剪贴板", f"GIF格式，{len(frames)}帧", True)
                    else:
                        messagebox.showerror("复制失败", "❌ 复制动画到剪切板失败\n\n可能是因为动画太大或系统资源不足")
                        self.logger.log_operation("复制动画到剪贴板", "GIF格式失败", False)
                    return
                # 如果用户选择否，继续执行静态图片复制逻辑
            
            # 复制静态图片 - 添加确认对话框
            if not self.current_image:
                return
            
            # 添加确认对话框，避免误操作
            confirm = messagebox.askyesno(
                "确认复制", 
                "📋 确认要复制当前图片到剪贴板吗？\n\n" +
                f"📏 图片尺寸: {self.current_image.size[0]} × {self.current_image.size[1]}\n" +
                f"🎨 颜色模式: {self.current_image.mode}\n\n" +
                "💡 复制后可以粘贴到其他应用程序中",
                icon='question'
            )
            
            if not confirm:
                return
            
            self.logger.info_console("📋 开始复制静态图片到剪贴板")
            if self.clipboard_manager.set_image(self.current_image):
                self.update_status("静态图片已复制到剪切板")
                messagebox.showinfo("复制成功", f"✅ 图片已成功复制到剪切板!\n\n📏 尺寸: {self.current_image.size[0]} × {self.current_image.size[1]}\n💡 现在可以粘贴到其他应用程序中")
                
                # 记录图片信息
                image_info = {
                    'size': self.current_image.size,
                    'format': getattr(self.current_image, 'format', 'Unknown')
                }
                self.logger.log_image_operation("复制静态图片到剪贴板", image_info, True)
            else:
                messagebox.showerror("复制失败", "❌ 复制到剪切板失败\n\n可能是因为图片太大或系统资源不足")
                self.logger.log_operation("复制静态图片到剪贴板", "失败", False)
        
        except Exception as e:
            self.logger.exception(f"复制到剪切板失败: {e}")
            messagebox.showerror("错误", f"复制到剪切板失败:\n{e}")
    
    @track_operation("加载图像", show_progress=True, critical=True)
    def load_image(self, image: Image.Image):
        """加载图片到应用程序"""
        import hashlib
        from ..utils.thread_monitor import print_thread_status
        
        # 计算图片哈希
        image_bytes = image.tobytes()
        image_hash = hashlib.md5(image_bytes).hexdigest()[:8]
        
        print(f"\n[MAIN] 加载静态图片:")
        print(f"   - 尺寸: {image.size}, 模式: {image.mode}")
        print(f"   - 哈希: {image_hash}")
        
        self.current_image = image.copy()
        self.current_animated_frames = None  # 清除动画数据
        print(f"   - 已清除动画数据")
        
        # 更新智能查看器
        self.smart_viewer.set_image(image)
        
        # 更新各个工具面板
        print(f"   - 更新工具面板...")
        for component in [self.format_converter, self.image_compressor]:
            component.set_image(image)
        
        # 切换到图片预览选项卡
        self.work_area.set("图片预览")
        
        # 获取图片信息
        info = self.image_processor.get_image_info(image)
        size_text = f"{info.get('width', 0)}x{info.get('height', 0)}"
        format_text = info.get('format', '未知')
        
        self.update_status(f"图片已加载 - {size_text}, 格式: {format_text}")
        print(f"   - 静态图片加载完成\n")
    
    def on_format_convert(self, converted_result):
        """格式转换完成回调"""
        # 检查转换结果类型
        if isinstance(converted_result, dict) and 'frames' in converted_result:
            # 动图转换结果
            self.current_animated_frames = {
                'frames': converted_result['frames'],
                'durations': converted_result['durations'],
                'loop': converted_result.get('loop', 0)
            }
            self.current_image = converted_result['frames'][0]  # 使用第一帧作为静态预览
            
            # 设置动图帧数据到压缩器
            self.image_compressor.set_animated_frames(
                converted_result['frames'],
                converted_result['durations'],
                converted_result.get('loop', 0)
            )
            
            # 设置动图帧数据到格式转换器（以便后续保存和复制）
            self.format_converter.set_animated_frames(
                converted_result['frames'],
                converted_result['durations'],
                converted_result.get('loop', 0)
            )
            
            # 设置动图预览
            self.smart_viewer.set_frames(
                converted_result['frames'],
                converted_result['durations'],
                converted_result.get('loop', 0)
            )
        else:
            # 静态图片转换结果
            self.current_image = converted_result
            self.current_animated_frames = None  # 转换后清除动画数据
            
            # 清除格式转换器的动画数据
            self.format_converter.current_animated_frames = None
            
            self.smart_viewer.set_image(converted_result)
            
        # 切换到图片预览选项卡
        self.work_area.set("图片预览")
        self.update_status("格式转换完成")
    
    def on_image_compress(self, compressed_image):
        """图片压缩完成回调"""
        self.current_image = compressed_image
        self.current_animated_frames = None  # 压缩后清除动画数据
        self.smart_viewer.set_image(compressed_image)
        # 切换到图片预览选项卡
        self.work_area.set("图片预览")
        self.update_status("图片压缩完成")
    
    def show_about(self):
        """显示关于对话框"""
        AboutDialog(self, self.config.get("author", {}))
    
    def show_settings(self):
        """显示设置对话框"""
        settings_dialog = SettingsDialog(self, self.config)
        settings_dialog.show()
    
    def update_status(self, message: str):
        """更新状态栏"""
        self.status_label.configure(text=message)
    
    def setup_thread_monitoring(self):
        """设置线程监控"""
        import threading
        import time
        
        self.thread_monitor_active = True
        self.max_threads_allowed = 25  # 设置线程数上限
        
        def monitor_threads():
            """监控线程数量"""
            while self.thread_monitor_active:
                try:
                    thread_count = len(threading.enumerate())
                    
                    # 如果线程数过多，记录警告
                    if thread_count > self.max_threads_allowed:
                        self.logger.warning(f"⚠️ 线程数过多: {thread_count}")
                        
                        # 尝试清理
                        import gc
                        gc.collect()
                        
                        # 移除状态栏更新 - 保持原始状态栏文本
                        # if hasattr(self, 'status_label'):
                        #     self.after(0, lambda: self.update_status(f"线程数: {thread_count} (过多)"))
                    else:
                        # 正常状态 - 移除状态栏更新
                        # if hasattr(self, 'status_label'):
                        #     self.after(0, lambda: self.update_status(f"线程数: {thread_count}"))
                        pass
                    
                    time.sleep(2)  # 每2秒检查一次
                    
                except Exception as e:
                    self.logger.error(f"线程监控错误: {e}")
                    break
        
        # 启动监控线程
        monitor_thread = threading.Thread(target=monitor_threads, daemon=True, name="ThreadMonitor")
        monitor_thread.start()
        self.logger.info("线程监控已启动")
    
    def emergency_thread_cleanup(self):
        """紧急线程清理"""
        self.logger.warning("执行紧急线程清理...")
        
        import gc
        import threading
        
        before_count = len(threading.enumerate())
        
        # 强制垃圾回收
        for _ in range(3):
            collected = gc.collect()
            
        after_count = len(threading.enumerate())
        
        self.logger.info(f"线程清理: {before_count} -> {after_count}")
        # self.update_status(f"清理后线程数: {after_count}")  # 移除状态栏更新
        
        return after_count
    
    def on_closing(self):
        """窗口关闭事件处理"""
        try:
            # 停止线程监控
            if hasattr(self, 'thread_monitor_active'):
                self.thread_monitor_active = False
            
            # 关闭异步图片加载器
            try:
                from ..utils.async_image_loader import shutdown_async_loader
                shutdown_async_loader()
                self.logger.info("异步图片加载器已关闭")
            except Exception as e:
                print(f"关闭异步加载器异常: {e}")
            
            # 清理图像查看器
            try:
                if hasattr(self, 'image_viewer') and self.image_viewer:
                    self.image_viewer.clear()
                    self.image_viewer.stop_animation_playback()
            except Exception as e:
                print(f"清理图像查看器异常: {e}")
            
            # 清理线程优化器
            try:
                from .components.thread_usage_optimizer import cleanup_thread_optimizer
                cleanup_thread_optimizer()
                self.logger.info("线程优化器已清理")
            except ImportError:
                pass
            
            # 保存窗口配置
            self.config.set("window.width", self.winfo_width())
            self.config.set("window.height", self.winfo_height())
            
            # 清理临时文件
            temp_dir = self.config.get("paths.temp_directory")
            if temp_dir and os.path.exists(temp_dir):
                import shutil
                try:
                    shutil.rmtree(temp_dir)
                except Exception:
                    pass
            
            self.destroy()
        
        except Exception as e:
            print(f"关闭窗口时出错: {e}")
            self.destroy()
