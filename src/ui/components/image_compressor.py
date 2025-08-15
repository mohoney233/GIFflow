#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
图片压缩器组件
Image Compressor Component
"""

import tkinter as tk
import customtkinter as ctk
from PIL import Image
from tkinter import messagebox, filedialog
from typing import Callable, Optional, Tuple
import threading
import os
import io
from .image_preview_comparison import ImagePreviewComparison

# 导入修复器
try:
    import sys
    sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))))
    from image_processing_fixer import (
        fix_jpeg_conversion_error, 
        safe_resize_with_timeout, 
        safe_compress_with_timeout,
        ImageProcessingFixer
    )
    FIXER_AVAILABLE = True
except ImportError as e:
    print(f"图片修复器导入失败: {e}")
    FIXER_AVAILABLE = False

class ImageCompressor(ctk.CTkFrame):
    """图片压缩器组件"""
    
    def __init__(self, parent, image_processor, on_compress: Optional[Callable] = None, **kwargs):
        """初始化图片压缩器"""
        super().__init__(parent, **kwargs)
        
        self.image_processor = image_processor
        self.on_compress = on_compress
        self.current_image = None
        self.compressed_image = None
        self.current_animated_frames = None  # 动图帧数据
        self.original_size = 0
        self.compressed_size = 0
        
        # 防抖相关变量
        self._preview_timer = None
        self._preview_cache = {}  # 预览缓存
        
        # 初始化预览缓存管理器
        self.preview_cache_manager = None
        self._init_preview_cache()
        
        self.setup_ui()
    
    def _init_preview_cache(self):
        """初始化预览缓存管理器"""
        try:
            from ...utils.preview_cache_manager import PreviewCacheManager
            
            # 获取缓存目录
            cache_dir = os.path.join(os.getcwd(), "temp")
            self.preview_cache_manager = PreviewCacheManager(cache_dir)
            print("[SUCCESS] 预览缓存管理器已初始化")
        except Exception as e:
            print(f"[WARNING] 预览缓存管理器初始化失败: {e}")
            self.preview_cache_manager = None
    
    def setup_ui(self):
        """设置用户界面"""
        # 标题
        title_label = ctk.CTkLabel(
            self,
            text="图片压缩",
            font=ctk.CTkFont(size=18, weight="bold")
        )
        title_label.pack(pady=10)
        
        # 使用滚动框架作为主要内容容器
        scroll_frame = ctk.CTkScrollableFrame(self)
        scroll_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # 主要内容区域（放在滚动框架内）
        content_frame = ctk.CTkFrame(scroll_frame)
        content_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # 图片预览对比区域 - 增加高度确保信息显示完整
        preview_frame = ctk.CTkFrame(content_frame, height=380)
        preview_frame.pack(fill="x", padx=10, pady=10)
        preview_frame.pack_propagate(False)  # 防止子组件改变容器高度
        
        self.preview_comparison = ImagePreviewComparison(preview_frame, "压缩预览")
        self.preview_comparison.pack(fill="both", expand=True, padx=10, pady=10)
        
        # 文件大小提示区域
        self.size_info_frame = ctk.CTkFrame(content_frame)
        # 初始隐藏，只在选择GIF格式时显示
        
        self.size_info_label = ctk.CTkLabel(
            self.size_info_frame,
            text="💡 微信限制：GIF文件需小于1MB，建议尺寸不超过400×400px",
            font=ctk.CTkFont(size=11),
            text_color=("orange", "yellow")
        )
        self.size_info_label.pack(pady=8)
        
        # 压缩设置区域
        self.create_settings_section(content_frame)
        
        # 操作按钮区域
        self.create_action_buttons(content_frame)
        
        # 进度指示器
        self.progress = ctk.CTkProgressBar(content_frame)
        self.progress.pack(fill="x", padx=20, pady=10)
        self.progress.set(0)
    
    def create_settings_section(self, parent):
        """创建压缩设置区域"""
        settings_frame = ctk.CTkFrame(parent)
        settings_frame.pack(fill="x", padx=10, pady=5)
        
        title = ctk.CTkLabel(
            settings_frame,
            text="压缩设置",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        title.pack(pady=(10, 5))
        
        # 压缩质量设置
        quality_frame = ctk.CTkFrame(settings_frame)
        quality_frame.pack(fill="x", padx=20, pady=5)
        
        quality_label = ctk.CTkLabel(
            quality_frame,
            text="压缩质量:",
            font=ctk.CTkFont(size=12, weight="bold")
        )
        quality_label.pack(side="left", padx=(10, 5), pady=10)
        
        self.quality_var = ctk.IntVar(value=75)
        self.quality_slider = ctk.CTkSlider(
            quality_frame,
            from_=10,
            to=100,
            variable=self.quality_var,
            command=self.on_quality_change
        )
        self.quality_slider.pack(side="left", fill="x", expand=True, padx=5, pady=10)
        
        # 质量数值显示和输入
        quality_controls = ctk.CTkFrame(quality_frame)
        quality_controls.pack(side="right", padx=(5, 10), pady=10)
        
        self.quality_value_label = ctk.CTkLabel(
            quality_controls,
            text="75%",
            font=ctk.CTkFont(size=12)
        )
        self.quality_value_label.pack(side="left", padx=(0, 5))
        
        self.quality_entry = ctk.CTkEntry(
            quality_controls,
            width=50,
            font=ctk.CTkFont(size=11)
        )
        self.quality_entry.pack(side="left")
        self.quality_entry.insert(0, "75")  # 设置初始值
        self.quality_entry.bind("<Return>", self.on_quality_entry)
        self.quality_entry.bind("<FocusOut>", self.on_quality_entry)
        
        # 预设选项
        preset_frame = ctk.CTkFrame(settings_frame)
        preset_frame.pack(fill="x", padx=20, pady=5)
        
        preset_label = ctk.CTkLabel(
            preset_frame,
            text="压缩预设:",
            font=ctk.CTkFont(size=12, weight="bold")
        )
        preset_label.pack(pady=5)
        
        presets_buttons = ctk.CTkFrame(preset_frame)
        presets_buttons.pack(pady=5)
        
        presets = [
            ("📱 网页优化", 60),
            ("平衡", 75),
            ("📸 高质量", 90),
            ("🎨 最高质量", 95)
        ]
        
        for text, quality in presets:
            btn = ctk.CTkButton(
                presets_buttons,
                text=text,
                width=100,
                command=lambda q=quality: self.set_quality_preset(q)
            )
            btn.pack(side="left", padx=2)
        
        # 格式选择
        format_frame = ctk.CTkFrame(settings_frame)
        format_frame.pack(fill="x", padx=20, pady=(5, 10))
        
        format_label = ctk.CTkLabel(
            format_frame,
            text="压缩格式:",
            font=ctk.CTkFont(size=12, weight="bold")
        )
        format_label.pack(side="left", padx=(10, 5), pady=10)
        
        self.format_var = ctk.StringVar(value="jpeg")
        self.format_menu = ctk.CTkOptionMenu(
            format_frame,
            values=["jpeg", "webp", "png", "gif"],
            variable=self.format_var,
            command=self.on_format_change
        )
        self.format_menu.pack(side="left", padx=5, pady=10)
        
        # 高级选项
        advanced_frame = ctk.CTkFrame(settings_frame)
        advanced_frame.pack(fill="x", padx=20, pady=(0, 15))
        
        self.optimize_var = ctk.BooleanVar(value=True)
        optimize_cb = ctk.CTkCheckBox(
            advanced_frame,
            text="优化文件结构",
            variable=self.optimize_var
        )
        optimize_cb.pack(side="left", padx=10, pady=10)
        
        self.progressive_var = ctk.BooleanVar(value=False)
        progressive_cb = ctk.CTkCheckBox(
            advanced_frame,
            text="渐进式编码",
            variable=self.progressive_var
        )
        progressive_cb.pack(side="left", padx=20, pady=10)
        
        # 批量压缩选项
        batch_frame = ctk.CTkFrame(advanced_frame)
        batch_frame.pack(side="right", padx=10)
        
        self.resize_before_compress_var = ctk.BooleanVar(value=False)
        resize_cb = ctk.CTkCheckBox(
            batch_frame,
            text="压缩前缩小",
            variable=self.resize_before_compress_var,
            command=self.on_resize_option_change
        )
        resize_cb.pack(pady=2)
        
        self.max_dimension_var = ctk.IntVar(value=1920)
        self.max_dimension_entry = ctk.CTkEntry(
            batch_frame,
            width=80,
            textvariable=self.max_dimension_var,
            state="disabled"
        )
        self.max_dimension_entry.pack(pady=2)
        
        # GIF压缩专用选项（初始隐藏）
        self.create_gif_compression_options(settings_frame)
    
    def create_gif_compression_options(self, parent):
        """创建GIF压缩专用选项"""
        self.gif_compression_frame = ctk.CTkFrame(parent)
        # 初始隐藏，当选择GIF格式时显示
        
        gif_title = ctk.CTkLabel(
            self.gif_compression_frame,
            text="🎬 GIF动图压缩设置",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        gif_title.pack(pady=(10, 5))
        
        # 颜色数量控制（GIF调色板）
        colors_frame = ctk.CTkFrame(self.gif_compression_frame)
        colors_frame.pack(fill="x", padx=20, pady=5)
        
        colors_label = ctk.CTkLabel(
            colors_frame,
            text="颜色数量:",
            font=ctk.CTkFont(size=12, weight="bold")
        )
        colors_label.pack(side="left", padx=(10, 5), pady=10)
        
        self.gif_colors_var = ctk.StringVar(value="256")
        self.gif_colors_menu = ctk.CTkOptionMenu(
            colors_frame,
            values=["16", "32", "64", "128", "256"],
            variable=self.gif_colors_var,
            command=self._update_preview_delayed
        )
        self.gif_colors_menu.pack(side="left", padx=5, pady=10)
        
        colors_info = ctk.CTkLabel(
            colors_frame,
            text="(颜色越少，文件越小)",
            font=ctk.CTkFont(size=10),
            text_color=("gray60", "gray40")
        )
        colors_info.pack(side="left", padx=10, pady=10)
        
        # 抖动设置
        dither_frame = ctk.CTkFrame(self.gif_compression_frame)
        dither_frame.pack(fill="x", padx=20, pady=5)
        
        self.gif_dither_var = ctk.BooleanVar(value=True)
        dither_cb = ctk.CTkCheckBox(
            dither_frame,
            text="使用抖动算法 (提高图像质量但增大文件)",
            variable=self.gif_dither_var,
            command=self._update_preview_delayed
        )
        dither_cb.pack(side="left", padx=10, pady=10)
        
        # 帧降采样
        frame_skip_frame = ctk.CTkFrame(self.gif_compression_frame)
        frame_skip_frame.pack(fill="x", padx=20, pady=5)
        
        frame_skip_label = ctk.CTkLabel(
            frame_skip_frame,
            text="帧跳跃:",
            font=ctk.CTkFont(size=12, weight="bold")
        )
        frame_skip_label.pack(side="left", padx=(10, 5), pady=10)
        
        self.frame_skip_var = ctk.IntVar(value=1)
        self.frame_skip_slider = ctk.CTkSlider(
            frame_skip_frame,
            from_=1,
            to=5,
            number_of_steps=4,
            variable=self.frame_skip_var,
            command=self.on_frame_skip_change
        )
        self.frame_skip_slider.pack(side="left", fill="x", expand=True, padx=5, pady=10)
        
        self.frame_skip_label = ctk.CTkLabel(
            frame_skip_frame,
            text="每1帧",
            font=ctk.CTkFont(size=12)
        )
        self.frame_skip_label.pack(side="right", padx=(5, 10), pady=10)
        
        # 尺寸压缩
        gif_resize_frame = ctk.CTkFrame(self.gif_compression_frame)
        gif_resize_frame.pack(fill="x", padx=20, pady=(5, 15))
        
        self.gif_resize_var = ctk.BooleanVar(value=False)
        gif_resize_cb = ctk.CTkCheckBox(
            gif_resize_frame,
            text="压缩尺寸",
            variable=self.gif_resize_var,
            command=self.on_gif_resize_change
        )
        gif_resize_cb.pack(side="left", padx=10, pady=10)
        
        self.gif_max_size_var = ctk.IntVar(value=500)
        self.gif_size_entry = ctk.CTkEntry(
            gif_resize_frame,
            width=80,
            textvariable=self.gif_max_size_var,
            state="disabled"
        )
        self.gif_size_entry.pack(side="left", padx=5, pady=10)
        
        size_label = ctk.CTkLabel(
            gif_resize_frame,
            text="px (最大边长)",
            font=ctk.CTkFont(size=10)
        )
        size_label.pack(side="left", padx=5, pady=10)
        
        # 微信优化预设
        wechat_preset_frame = ctk.CTkFrame(self.gif_compression_frame)
        wechat_preset_frame.pack(fill="x", padx=20, pady=(10, 15))
        
        wechat_preset_btn = ctk.CTkButton(
            wechat_preset_frame,
            text="📱 微信优化预设",
            command=self.apply_wechat_preset,
            height=32,
            width=120,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=("#1f538d", "#14375e")
        )
        wechat_preset_btn.pack(side="left", padx=10, pady=5)
        
        # 极限压缩预设
        extreme_preset_btn = ctk.CTkButton(
            wechat_preset_frame,
            text="极限压缩",
            command=self.apply_extreme_preset,
            height=32,
            width=120,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=("#8b0000", "#5d0000")
        )
        extreme_preset_btn.pack(side="left", padx=5, pady=5)
        
        # 预设说明
        preset_info = ctk.CTkLabel(
            wechat_preset_frame,
            text="一键优化参数以符合不同平台发送要求",
            font=ctk.CTkFont(size=10),
            text_color=("gray70", "gray30")
        )
        preset_info.pack(side="right", padx=10, pady=5)
    
    def create_action_buttons(self, parent):
        """创建操作按钮区域"""
        button_frame = ctk.CTkFrame(parent)
        button_frame.pack(fill="x", padx=10, pady=5)
        
        # 压缩按钮
        compress_btn = ctk.CTkButton(
            button_frame,
            text="开始压缩",
            command=self.compress_image,
            height=40,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=("green", "dark green")
        )
        compress_btn.pack(side="left", padx=20, pady=15)
        
        # 预览压缩效果按钮
        preview_btn = ctk.CTkButton(
            button_frame,
            text="预览效果",
            command=self.preview_compression,
            height=40
        )
        preview_btn.pack(side="left", padx=10, pady=15)
        
        # 保存按钮
        save_btn = ctk.CTkButton(
            button_frame,
            text="保存压缩文件",
            command=self.save_compressed,
            height=40,
            font=ctk.CTkFont(size=14)
        )
        save_btn.pack(side="left", padx=10, pady=15)
        
        # 复制到剪切板按钮
        copy_btn = ctk.CTkButton(
            button_frame,
            text="复制到剪切板",
            command=self.copy_to_clipboard,
            height=40,
            font=ctk.CTkFont(size=14),
            fg_color=("blue", "dark blue")
        )
        copy_btn.pack(side="right", padx=20, pady=15)
    
    def set_image(self, image: Image.Image):
        """设置要压缩的图片"""
        import threading
        import hashlib
        
        # 计算图片哈希用于调试
        image_bytes = image.tobytes()
        image_hash = hashlib.md5(image_bytes).hexdigest()[:8]
        
        # 计算图片大小
        estimated_size = self._estimate_image_memory_size(image)
        size_mb = estimated_size / (1024 * 1024)
        
        print(f"[DEBUG] 设置新图片:")
        print(f"   - 图片尺寸: {image.size}")
        print(f"   - 图片模式: {image.mode}")
        print(f"   - 图片哈希: {image_hash}")
        print(f"   - 图片大小: {size_mb:.1f}MB")
        print(f"   - 当前线程数: {threading.active_count()}")
        print(f"   - 主线程: {threading.current_thread().name}")
        
        self.current_image = image.copy()
        self.compressed_image = None
        
        # 清除动图数据，确保不会显示之前的GIF
        if hasattr(self, 'current_animated_frames') and self.current_animated_frames:
            frames_count = len(self.current_animated_frames.get('frames', []))
            print(f"   - 清除动图数据: {frames_count}帧")
            self.current_animated_frames = None
        else:
            print(f"   - 无动图数据需要清除")
        
        print(f"   - 图片设置完成")
        
        # 对大图片启动异步预处理
        if self.preview_cache_manager and size_mb > 5:
            print(f"[BIGFILE] 启动异步预处理 ({size_mb:.1f}MB)")
            self.preview_cache_manager.start_async_preprocessing(
                self.current_image,
                qualities=[70, 85, 95],
                formats=['JPEG', 'PNG', 'WEBP']
            )
        
        print()
        
        # 根据目标格式更新原图预览（这样用户能看到转换后的效果）
        self._update_original_preview_for_format()
        self.preview_comparison.set_preview_image(None)  # 清空预览
        
        # 触发首次预览
        self._update_preview()
    
    def _estimate_image_memory_size(self, image: Image.Image) -> int:
        """估算图片在内存中的大小"""
        width, height = image.size
        if image.mode == 'RGB':
            return width * height * 3
        elif image.mode == 'RGBA':
            return width * height * 4
        elif image.mode == 'L':
            return width * height
        elif image.mode == 'P':
            return width * height
        else:
            return width * height * 3  # 默认估算
    
    def _update_original_preview_for_format(self):
        """根据目标格式更新原图预览"""
        if not self.current_image:
            return
            
        format_name = self.format_var.get().upper()
        display_image = self.current_image.copy()
        
        # 如果目标格式是JPEG，预览时显示转换后的效果
        if format_name == 'JPEG' and display_image.mode in ('RGBA', 'LA', 'P'):
            if FIXER_AVAILABLE:
                display_image = fix_jpeg_conversion_error(display_image)
            else:
                # 手动转换逻辑
                if display_image.mode == 'P':
                    if 'transparency' in display_image.info:
                        display_image = display_image.convert('RGBA')
                    else:
                        display_image = display_image.convert('RGB')
                
                if display_image.mode in ('RGBA', 'LA'):
                    background = Image.new('RGB', display_image.size, (255, 255, 255))
                    if display_image.mode == 'RGBA':
                        background.paste(display_image, mask=display_image.split()[-1])
                    else:
                        background.paste(display_image)
                    display_image = background
        
        # 设置处理后的原图预览
        self.preview_comparison.set_original_image(display_image)

    def set_static_image(self, image: Image.Image):
        """设置静态图片（清除动画数据）"""
        import traceback
        
        print(f"[DEBUG] set_static_image 被调用，将清除动画数据")
        print(f"   - 新图片: 尺寸={image.size}, 模式={image.mode}")
        
        # 检查是否有动画数据会被清除
        if hasattr(self, 'current_animated_frames') and self.current_animated_frames:
            frames = self.current_animated_frames.get('frames', [])
            print(f"   - [WARNING] 将清除现有动画数据: {len(frames)}帧")
            # 打印调用栈以找出谁调用了这个方法
            print("   - 调用栈:")
            for line in traceback.format_stack()[-5:-1]:  # 显示最后4层调用
                print(f"     {line.strip()}")
        else:
            print(f"   - 无现有动画数据")
        
        self.current_image = image.copy()
        self.compressed_image = None
        self.current_animated_frames = None  # 清除动图数据
        
        # 更新预览组件
        self.preview_comparison.set_original_image(self.current_image)
        self.preview_comparison.set_preview_image(None)  # 清空预览
        
        # 触发首次预览
        self._update_preview()
        
        print(f"   - set_static_image 完成\n")
    
    def set_animated_frames(self, frames: list, durations: list = None, loop: int = 0):
        """设置动图帧数据"""
        try:
            import threading
            import hashlib
            
            print(f"🎬 [动图调试] 设置动图帧:")
            print(f"   - 帧数量: {len(frames) if frames else 0}")
            print(f"   - 当前线程数: {threading.active_count()}")
            print(f"   - 主线程: {threading.current_thread().name}")
            
            # 检查输入数据的有效性
            if not frames:
                print("错误：动图帧数据为空")
                return
                
            # 验证每一帧都是PIL Image对象
            valid_frames = []
            for i, frame in enumerate(frames):
                if hasattr(frame, 'size') and hasattr(frame, 'mode'):
                    # 是有效的PIL Image对象
                    valid_frames.append(frame)
                    if i == 0:  # 只打印第一帧的信息
                        frame_bytes = frame.tobytes()
                        frame_hash = hashlib.md5(frame_bytes).hexdigest()[:8]
                        print(f"   - 第一帧尺寸: {frame.size}, 模式: {frame.mode}, 哈希: {frame_hash}")
                else:
                    print(f"警告：第{i}帧不是有效的PIL Image对象，类型：{type(frame)}")
                    
            if not valid_frames:
                print("错误：没有有效的动图帧")
                return
                
            self.current_animated_frames = {
                'frames': valid_frames,
                'durations': durations or [100] * len(valid_frames),
                'loop': loop
            }
            
            # 使用第一帧作为静态预览
            old_image_hash = None
            if hasattr(self, 'current_image') and self.current_image:
                old_bytes = self.current_image.tobytes()
                old_image_hash = hashlib.md5(old_bytes).hexdigest()[:8]
            
            self.current_image = valid_frames[0].copy()
            
            new_bytes = self.current_image.tobytes()
            new_image_hash = hashlib.md5(new_bytes).hexdigest()[:8]
            
            print(f"   - 替换current_image: {old_image_hash} -> {new_image_hash}")
            
            # 设置动图预览
            self.preview_comparison.set_original_frames(valid_frames, durations)
            
            # 触发预览更新
            self._update_preview()
            print(f"   - 动图设置完成\n")
            
        except Exception as e:
            print(f"设置动图帧数据失败: {e}")
            import traceback
            traceback.print_exc()
            # 只有在异常时才清空动图数据
            self.current_animated_frames = None
        
        # 清空预览缓存（成功和失败都需要）
        self._preview_cache.clear()
    
    def _update_preview(self):
        """更新压缩预览 - 带防抖机制"""
        if not self.current_image:
            return
        
        # 取消之前的定时器
        if self._preview_timer:
            self.after_cancel(self._preview_timer)
        
        # 对于动画，使用更长的延迟来避免频繁更新
        delay = 800 if self.current_animated_frames else 300
        
        # 设置新的定时器
        self._preview_timer = self.after(delay, self._delayed_update_preview)
    
    def _delayed_update_preview(self):
        """延迟执行预览更新"""
        # 生成缓存键
        cache_key = self._get_preview_cache_key()
        
        # 首先检查新的缓存管理器
        if self.preview_cache_manager and self.current_image:
            cached_preview = self._get_cached_preview_with_manager(cache_key)
            if cached_preview:
                print("[CACHE] 预览缓存命中")
                if isinstance(cached_preview, tuple):
                    # 动画缓存
                    frames, durations = cached_preview
                    self.preview_comparison.set_preview_frames(frames, durations)
                else:
                    # 静态图片缓存
                    self.preview_comparison.set_preview_image(cached_preview)
                return
        
        # 检查旧的内存缓存
        if cache_key in self._preview_cache:
            cached_result = self._preview_cache[cache_key]
            if cached_result['type'] == 'image':
                cached_image = cached_result['data']
                self.preview_comparison.set_preview_image(cached_image)
            else:
                self.preview_comparison.set_preview_frames(
                    cached_result['frames'], 
                    cached_result['durations']
                )
            print("[CACHE] 使用内存缓存预览")
            return
        
        # 在后台线程中进行压缩预览
        print("[GENERATE] 生成新的预览图片...")
        threading.Thread(target=self._generate_preview, daemon=True).start()
        
        # 定期清理缓存
        self._cleanup_preview_cache()
    
    def _get_cached_preview_with_manager(self, cache_key: str):
        """使用缓存管理器获取缓存的预览"""
        if not self.preview_cache_manager or not self.current_image:
            return None
        
        try:
            # 获取当前设置
            quality = int(self.quality_var.get())
            format_name = self.format_var.get()
            
            # 计算预览尺寸
            preview_width, preview_height = self._calculate_preview_size()
            
            # 尝试获取缓存
            cached_preview = self.preview_cache_manager.get_cached_preview(
                self.current_image,
                preview_width,
                preview_height,
                quality,
                format_name
            )
            
            return cached_preview
        except Exception as e:
            print(f"❌ 获取缓存预览失败: {e}")
            return None
    
    def _calculate_preview_size(self) -> Tuple[int, int]:
        """计算预览图片的尺寸"""
        if not self.current_image:
            return 400, 300  # 默认尺寸
        
        # 根据当前的压缩设置计算预览尺寸
        original_width, original_height = self.current_image.size
        
        # 如果启用了压缩前调整尺寸
        if self.resize_before_compress_var.get():
            max_dimension = self.max_dimension_var.get()
            current_max = max(original_width, original_height)
            
            if current_max > max_dimension:
                scale = max_dimension / current_max
                return (int(original_width * scale), int(original_height * scale))
        
        # 否则返回原始尺寸
        return original_width, original_height
    
    def _get_preview_cache_key(self):
        """生成预览缓存键"""
        quality = int(self.quality_var.get())
        format_name = self.format_var.get()
        optimize = self.optimize_var.get()
        progressive = self.progressive_var.get()
        resize_before = self.resize_before_compress_var.get()
        max_dimension = self.max_dimension_var.get()
        
        # 对于GIF添加特殊参数
        gif_params = ""
        if format_name.lower() == 'gif':
            colors = getattr(self, 'gif_colors_var', None)
            dither = getattr(self, 'gif_dither_var', None)
            frame_skip = getattr(self, 'frame_skip_var', None)
            
            colors_val = colors.get() if colors else "256"
            dither_val = dither.get() if dither else True
            frame_skip_val = frame_skip.get() if frame_skip else 1
            
            gif_params = f"_c{colors_val}_d{dither_val}_f{frame_skip_val}"
        
        return f"q{quality}_f{format_name}_o{optimize}_p{progressive}_r{resize_before}_m{max_dimension}{gif_params}"
    
    def _update_preview_delayed(self, value=None):
        """延迟更新预览 - 用于GIF相关控件"""
        self._update_preview()
    
    def _cleanup_preview_cache(self):
        """清理预览缓存，防止内存泄漏"""
        if len(self._preview_cache) > 10:  # 保留最近10个缓存
            # 清空缓存（简单策略，也可以实现LRU）
            self._preview_cache.clear()
    
    def _fallback_compress(self, preview_image, format_name, quality, optimize, progressive):
        """回退压缩方法（原始实现）"""
        try:
            buffer = io.BytesIO()
            
            # 根据格式设置保存参数
            save_kwargs = {'format': format_name}
            
            if format_name.upper() in ['JPEG', 'WEBP']:
                save_kwargs['quality'] = quality
                save_kwargs['optimize'] = optimize
                if format_name.upper() == 'JPEG' and progressive:
                    save_kwargs['progressive'] = True
            elif format_name.upper() == 'GIF':
                # GIF格式的预览处理
                if preview_image.mode not in ['P', 'RGB']:
                    preview_image = preview_image.convert('RGB')
                # 为GIF优化颜色，使用质量参数
                if preview_image.mode == 'RGB':
                    base_colors = int(self.gif_colors_var.get()) if hasattr(self, 'gif_colors_var') else 256
                    quality_factor = quality / 100.0
                    
                    # 质量影响颜色数量
                    min_colors = 8
                    max_colors = base_colors
                    adjusted_colors = int(min_colors + (max_colors - min_colors) * quality_factor)
                    adjusted_colors = max(min_colors, min(adjusted_colors, max_colors))
                    
                    dither = Image.Dither.FLOYDSTEINBERG if hasattr(self, 'gif_dither_var') and self.gif_dither_var.get() else Image.Dither.NONE
                    try:
                        quantized_image = preview_image.quantize(colors=adjusted_colors, dither=dither)
                        if quantized_image is not None:
                            preview_image = quantized_image
                    except Exception as e:
                        print(f"GIF量化失败: {e}")
                        # 保持原始图片
                save_kwargs['optimize'] = True
            
            # 保存到缓冲区
            preview_image.save(buffer, **save_kwargs)
            actual_file_size = buffer.tell()
            
            # 从缓冲区重新加载图片
            buffer.seek(0)
            compressed_preview = Image.open(buffer)
            compressed_preview.format = format_name  # 确保格式信息正确
            
            return compressed_preview, actual_file_size
            
        except Exception as e:
            print(f"回退压缩失败: {e}")
            return None, 0

    def _generate_preview(self):
        """生成压缩预览"""
        try:
            # 获取当前设置
            quality = int(self.quality_var.get())
            format_name = self.format_var.get()
            
            # 检查是否为动图且格式支持动画
            if self.current_animated_frames and format_name.lower() in ['gif', 'webp']:
                # 生成优化的动画预览
                self._generate_optimized_animated_preview()
                return
            
            optimize = self.optimize_var.get()
            progressive = self.progressive_var.get()
            resize_before = self.resize_before_compress_var.get()
            max_dimension = self.max_dimension_var.get()
            
            # 复制图片进行处理
            preview_image = self.current_image.copy()
            
            # 如果需要，先缩放
            if resize_before:
                current_max = max(preview_image.size)
                if current_max > max_dimension:
                    scale = max_dimension / current_max
                    new_size = (int(preview_image.width * scale), int(preview_image.height * scale))
                    
                    # 使用修复器安全缩放
                    if FIXER_AVAILABLE:
                        scaled_image = safe_resize_with_timeout(preview_image, new_size, timeout=5.0)
                        if scaled_image:
                            preview_image = scaled_image
                        else:
                            print("缩放超时，跳过缩放步骤")
                    else:
                        # 回退到原始方法
                        preview_image = preview_image.resize(new_size, Image.Resampling.LANCZOS)
            
            # 处理颜色模式转换（使用修复器）
            if format_name.upper() == 'JPEG':
                if FIXER_AVAILABLE:
                    preview_image = fix_jpeg_conversion_error(preview_image)
                else:
                    # 原始的转换逻辑作为回退
                    if preview_image.mode in ('RGBA', 'LA', 'P'):
                        if preview_image.mode == 'P':
                            preview_image = preview_image.convert('RGB')
                        else:
                            background = Image.new('RGB', preview_image.size, (255, 255, 255))
                            if preview_image.mode == 'RGBA':
                                background.paste(preview_image, mask=preview_image.split()[-1])
                            else:
                                background.paste(preview_image)
                            preview_image = background
            elif format_name.upper() in ['PNG', 'WEBP'] and preview_image.mode == 'P':
                # PNG和WebP可以处理调色板模式，但为了更好的预览效果转为RGB
                preview_image = preview_image.convert('RGB')
            
            # 模拟压缩（使用ImageProcessor的智能压缩）
            if format_name.upper() == 'PNG':
                # 使用新的PNG智能压缩策略
                compressed_preview = self.image_processor.compress_image(preview_image, quality, 'PNG')
                
                # 计算实际文件大小
                buffer = io.BytesIO()
                compressed_preview.save(buffer, format='PNG')
                actual_file_size = buffer.tell()
                
            else:
                # 使用修复器进行安全压缩
                if FIXER_AVAILABLE:
                    compressed_preview, actual_file_size = safe_compress_with_timeout(
                        preview_image, format_name, quality, timeout=10.0
                    )
                    
                    if compressed_preview is None:
                        print("⚠️ 压缩超时或失败，使用原始方法")
                        # 回退到原始方法
                        compressed_preview, actual_file_size = self._fallback_compress(
                            preview_image, format_name, quality, optimize, progressive
                        )
                else:
                    # 使用原始压缩方法
                    compressed_preview, actual_file_size = self._fallback_compress(
                        preview_image, format_name, quality, optimize, progressive
                    )
                    # GIF格式的预览处理
                    if preview_image.mode not in ['P', 'RGB']:
                        preview_image = preview_image.convert('RGB')
                    # 为GIF优化颜色，使用质量参数
                    if preview_image.mode == 'RGB':
                        base_colors = int(self.gif_colors_var.get()) if hasattr(self, 'gif_colors_var') else 256
                        quality_factor = quality / 100.0
                        
                        # 质量影响颜色数量
                        min_colors = 8
                        max_colors = base_colors
                        adjusted_colors = int(min_colors + (max_colors - min_colors) * quality_factor)
                        adjusted_colors = max(min_colors, min(adjusted_colors, max_colors))
                        
                        dither = Image.Dither.FLOYDSTEINBERG if hasattr(self, 'gif_dither_var') and self.gif_dither_var.get() else Image.Dither.NONE
            
            # 保存实际的文件大小信息到图片对象中
            if compressed_preview:
                compressed_preview._file_size = actual_file_size
                
                # 保存压缩参数信息（用于准确的文件大小计算）
                if format_name.upper() == 'PNG':
                    # PNG智能压缩的参数在ImageProcessor中处理
                    pass
                elif format_name.upper() in ['JPEG', 'WEBP']:
                    compressed_preview._quality = quality
                    
                # 缓存结果到新的缓存管理器
                cache_key = self._get_preview_cache_key()
                
                # 保存到新的缓存管理器
                if self.preview_cache_manager and self.current_image:
                    try:
                        preview_width, preview_height = self._calculate_preview_size()
                        self.preview_cache_manager.cache_preview(
                            self.current_image,
                            compressed_preview,
                            preview_width,
                            preview_height,
                            quality,
                            format_name
                        )
                        print(f"💾 预览已保存到缓存管理器: {format_name} Q{quality}")
                    except Exception as e:
                        print(f"⚠️ 保存预览缓存失败: {e}")
                
                # 保留旧的内存缓存作为后备
                cached_image = compressed_preview.copy()
                cached_image.format = compressed_preview.format
                if hasattr(compressed_preview, '_file_size'):
                    cached_image._file_size = compressed_preview._file_size
                if hasattr(compressed_preview, '_compress_level'):
                    cached_image._compress_level = compressed_preview._compress_level
                if hasattr(compressed_preview, '_quality'):
                    cached_image._quality = compressed_preview._quality
                
                self._preview_cache[cache_key] = {
                    'type': 'image',
                    'data': cached_image
                }
                
                # 在主线程中更新UI
                self.after(0, lambda: self.preview_comparison.set_preview_image(compressed_preview))
            else:
                print("⚠️ 压缩失败，无法生成预览")
                self.after(0, lambda: self.preview_comparison.set_preview_image(None))
            
        except Exception as e:
            print(f"预览生成失败: {e}")
            # 显示错误信息
            self.after(0, lambda: self.preview_comparison.set_preview_image(None))
            import traceback
            traceback.print_exc()
            # 移除调试输出
            self.after(0, lambda: self.preview_comparison.set_preview_image(None))

    def _generate_optimized_animated_preview(self):
        """生成优化的动图预览 - 平衡性能和效果"""
        try:
            frames = self.current_animated_frames['frames']
            durations = self.current_animated_frames['durations']
            quality = int(self.quality_var.get())
            
            total_frames = len(frames)
            
            # 更激进的性能优化：根据总帧数决定预览策略
            if total_frames <= 15:
                # 少帧动画：使用所有帧
                preview_indices = list(range(total_frames))
                max_preview_frames = total_frames
            elif total_frames <= 50:
                # 中等帧数：间隔采样，保持流畅性
                step = max(2, total_frames // 8)  # 最多8帧
                preview_indices = list(range(0, total_frames, step))
                max_preview_frames = len(preview_indices)
            else:
                # 大量帧数：关键帧采样
                # 选择开头、中间、结尾的关键帧
                key_positions = [0, total_frames//4, total_frames//2, total_frames*3//4, total_frames-1]
                preview_indices = list(set(key_positions))  # 去重
                preview_indices.sort()
                max_preview_frames = len(preview_indices)
            
            # 处理选定的帧
            preview_frames = []
            preview_durations = []
            
            for idx in preview_indices:
                if idx >= len(frames):
                    continue
                    
                frame = frames[idx].copy()
                
                # 应用GIF压缩处理
                compressed_frame = self._compress_gif_image(frame, quality)
                if compressed_frame is not None:
                    preview_frames.append(compressed_frame)
                    # 压缩后的帧速率调整：加快预览速度
                    base_duration = durations[idx] if idx < len(durations) else 100
                    
                    # 根据总帧数和是否为压缩帧调整速度
                    if total_frames <= 15:
                        # 少帧动画：压缩后稍快
                        adjusted_duration = max(int(base_duration * 0.8), 80)  # 加快20%，最快80ms
                    else:
                        # 多帧动画：压缩后明显加快，适合预览
                        adjusted_duration = max(int(base_duration * 0.6), 100)  # 加快40%，最快100ms
                    
                    preview_durations.append(adjusted_duration)
                else:
                    # 如果压缩失败，使用原始帧
                    preview_frames.append(frame)
                    base_duration = durations[idx] if idx < len(durations) else 100
                    # 原始帧保持稍慢的速度便于观察
                    adjusted_duration = max(int(base_duration * 1.1), 120)  # 稍慢10%，最快120ms
                    preview_durations.append(adjusted_duration)
            
            if not preview_frames:
                print("[ERROR] _generate_optimized_animated_preview: 没有有效的预览帧")
                self.after(0, lambda: self.preview_comparison.set_preview_image(None))
                return
            
            # 缓存动图结果
            cache_key = self._get_preview_cache_key()
            cached_frames = []
            
            for frame in preview_frames:
                cached_frame = frame.copy()
                cached_frame.format = getattr(frame, 'format', 'GIF')
                if hasattr(frame, '_file_size'):
                    cached_frame._file_size = frame._file_size
                if hasattr(frame, '_compress_level'):
                    cached_frame._compress_level = frame._compress_level
                if hasattr(frame, '_quality'):
                    cached_frame._quality = frame._quality
                cached_frames.append(cached_frame)
            
            self._preview_cache[cache_key] = {
                'type': 'animated',
                'frames': cached_frames,
                'durations': preview_durations.copy()
            }
            
            # 在主线程中更新动图预览
            self.after(0, lambda: self.preview_comparison.set_preview_frames(preview_frames, preview_durations))
            
        except Exception as e:
            print(f"[ERROR] _generate_optimized_animated_preview: 动图预览异常: {e}")
            import traceback
            traceback.print_exc()
            # 移除调试输出
            self.after(0, lambda: self.preview_comparison.set_preview_image(None))
    
    def _generate_animated_preview(self):
        """生成动图预览"""
        try:
            frames = self.current_animated_frames['frames']
            durations = self.current_animated_frames['durations']
            quality = int(self.quality_var.get())
            
            # 处理前几帧作为预览（避免处理时间过长）
            preview_frames = []
            total_frames = len(frames)
            
            # 根据总帧数智能选择预览帧数和间隔
            if total_frames <= 10:
                max_preview_frames = total_frames
                frame_step = 1
            elif total_frames <= 30:
                max_preview_frames = 6
                frame_step = total_frames // 6
            else:
                max_preview_frames = 4  # 对于长动画，只预览4帧
                frame_step = total_frames // 4
            
            for i in range(0, min(total_frames, max_preview_frames * frame_step), frame_step):
                frame = frames[i].copy()
                
                # 应用GIF压缩处理
                compressed_frame = self._compress_gif_image(frame, quality)
                if compressed_frame is not None:
                    preview_frames.append(compressed_frame)
                else:
                    # 如果压缩失败，使用原始帧
                    preview_frames.append(frame)
            
            # 调整持续时间列表
            preview_durations = durations[:max_preview_frames]
            
            # 缓存动图结果 - 保持自定义属性
            cache_key = self._get_preview_cache_key()
            cached_frames = []
            
            for frame in preview_frames:
                cached_frame = frame.copy()
                cached_frame.format = frame.format
                if hasattr(frame, '_file_size'):
                    cached_frame._file_size = frame._file_size
                if hasattr(frame, '_compress_level'):
                    cached_frame._compress_level = frame._compress_level
                if hasattr(frame, '_quality'):
                    cached_frame._quality = frame._quality
                cached_frames.append(cached_frame)
            
            self._preview_cache[cache_key] = {
                'type': 'animated',
                'frames': cached_frames,
                'durations': preview_durations.copy()
            }
            
            # 在主线程中更新动图预览
            self.after(0, lambda: self.preview_comparison.set_preview_frames(preview_frames, preview_durations))
            
        except Exception as e:
            print(f"[ERROR] _generate_animated_preview: 动图预览异常: {e}")
            import traceback
            traceback.print_exc()
            # 移除调试输出
            self.after(0, lambda: self.preview_comparison.set_preview_image(None))

    def on_quality_change(self, value):
        """质量改变事件"""
        quality = int(value)
        self.quality_value_label.configure(text=f"{quality}%")
        self.quality_entry.delete(0, 'end')
        self.quality_entry.insert(0, str(quality))
        # 触发实时预览（带防抖）
        self._update_preview()
    
    def on_quality_entry(self, event=None):
        """质量输入框事件"""
        try:
            value = self.quality_entry.get().strip()
            if value.endswith('%'):
                value = value[:-1]
            
            quality = int(value)
            quality = max(10, min(100, quality))  # 限制范围
            
            self.quality_var.set(quality)
            self.quality_value_label.configure(text=f"{quality}%")
            self.quality_entry.delete(0, 'end')
            self.quality_entry.insert(0, str(quality))
            
            # 触发预览更新
            self._update_preview()
            
        except ValueError:
            # 输入无效，恢复为当前滑块值
            current_value = int(self.quality_var.get())
            self.quality_entry.delete(0, 'end')
            self.quality_entry.insert(0, str(current_value))
    
    def on_format_change(self, format_name):
        """格式改变事件"""
        # 清除预览缓存（格式改变时）
        self._preview_cache.clear()
        
        # 根据格式调整质量滑块的可用性
        # JPEG、WebP、GIF支持质量控制，PNG支持压缩级别控制
        if format_name.lower() in ['jpeg', 'webp', 'gif', 'png']:
            self.quality_slider.configure(state="normal")
            self.quality_entry.configure(state="normal")
        else:
            self.quality_slider.configure(state="disabled")
            self.quality_entry.configure(state="disabled")
        
        # 显示或隐藏GIF压缩选项
        self.update_gif_options_visibility()
        
        # 🔧 新增：根据新格式更新原图预览
        self._update_original_preview_for_format()
        
        # 触发预览更新
        self._update_preview()
    
    def on_frame_skip_change(self, value):
        """帧跳跃改变事件"""
        skip_value = int(value)
        self.frame_skip_label.configure(text=f"每{skip_value}帧")
        self._update_preview()
    
    def on_gif_resize_change(self):
        """GIF尺寸压缩选项改变"""
        if self.gif_resize_var.get():
            self.gif_size_entry.configure(state="normal")
        else:
            self.gif_size_entry.configure(state="disabled")
        self._update_preview()
    
    def update_gif_options_visibility(self):
        """根据选择的格式显示或隐藏GIF选项"""
        format_name = self.format_var.get().lower()
        
        if format_name == 'gif':
            self.gif_compression_frame.pack(fill="x", padx=20, pady=(5, 15))
            # 显示微信表情包提示
            self.size_info_frame.pack(fill="x", padx=10, pady=(0, 10))
        else:
            self.gif_compression_frame.pack_forget()
            # 隐藏微信表情包提示
            self.size_info_frame.pack_forget()
    
    def on_resize_option_change(self):
        """缩放选项改变事件"""
        if self.resize_before_compress_var.get():
            self.max_dimension_entry.configure(state="normal")
        else:
            self.max_dimension_entry.configure(state="disabled")
    
    def set_quality_preset(self, quality):
        """设置质量预设"""
        self.quality_var.set(quality)
        self.quality_value_label.configure(text=f"{quality}%")
        # 触发预览更新
        self._update_preview()
    
    def apply_wechat_preset(self):
        """应用微信优化预设"""
        try:
            # 设置微信优化参数
            self.quality_var.set(25)  # 低质量以减小文件大小
            self.gif_colors_var.set("64")  # 减少颜色数量（注意：这是字符串类型）
            self.gif_dither_var.set(False)  # 关闭抖动以减小文件
            self.frame_skip_var.set(2)  # 跳帧以减少文件大小
            self.gif_resize_var.set(True)  # 启用尺寸压缩
            self.gif_max_size_var.set(400)  # 限制最大尺寸为400px
            
            # 更新UI显示
            self.quality_value_label.configure(text=f"{int(self.quality_var.get())}%")
            self.frame_skip_label.configure(text=f"每{int(self.frame_skip_var.get())}帧")
            self.gif_size_entry.configure(state="normal")
            
            # 触发预览更新
            self._update_preview()
            
            messagebox.showinfo(
                "微信优化预设", 
                "已应用微信优化设置：\n"
                "• 质量: 25% (低质量，小文件)\n"
                "• 颜色: 64色 (减少文件大小)\n"
                "• 抖动: 关闭 (减少文件大小)\n"
                "• 帧跳跃: 每2帧 (减少动画帧数)\n"
                "• 尺寸限制: 400px (符合微信要求)\n\n"
                "这些设置通常能将GIF压缩至1MB以下"
            )
            
        except Exception as e:
            messagebox.showerror("错误", f"应用微信预设失败: {e}")
    
    def apply_extreme_preset(self):
        """应用极限压缩预设"""
        try:
            # 设置极限压缩参数
            self.quality_var.set(10)  # 极低质量
            self.gif_colors_var.set("32")  # 极少颜色数量（注意：这是字符串类型）
            self.gif_dither_var.set(False)  # 关闭抖动
            self.frame_skip_var.set(3)  # 更大跳帧
            self.gif_resize_var.set(True)  # 启用尺寸压缩
            self.gif_max_size_var.set(300)  # 更小尺寸限制
            
            # 更新UI显示
            self.quality_value_label.configure(text=f"{int(self.quality_var.get())}%")
            self.frame_skip_label.configure(text=f"每{int(self.frame_skip_var.get())}帧")
            self.gif_size_entry.configure(state="normal")
            
            # 触发预览更新
            self._update_preview()
            
            messagebox.showinfo(
                "极限压缩预设", 
                "已应用极限压缩设置：\n"
                "• 质量: 10% (极低质量)\n"
                "• 颜色: 32色 (极少颜色)\n"
                "• 抖动: 关闭\n"
                "• 帧跳跃: 每3帧 (大幅减少帧数)\n"
                "• 尺寸限制: 300px\n\n"
                "⚠️ 这将显著降低图像质量，但能最大程度压缩文件"
            )
            
        except Exception as e:
            messagebox.showerror("错误", f"应用极限压缩预设失败: {e}")
    
    def preview_compression(self):
        """预览压缩效果"""
        import threading
        import hashlib
        
        print(f"🔍 [压缩预览调试] preview_compression 被调用:")
        print(f"   - current_image: {type(self.current_image) if self.current_image else None}")
        print(f"   - current_animated_frames: {bool(self.current_animated_frames)}")
        print(f"   - 当前线程数: {threading.active_count()}")
        print(f"   - 主线程: {threading.current_thread().name}")
        
        if hasattr(self, 'current_animated_frames') and self.current_animated_frames:
            frames = self.current_animated_frames.get('frames', [])
            print(f"   - 检测到动画数据: {len(frames)}帧")
        
        if not self.current_image:
            print("   - 错误：没有current_image")
            messagebox.showwarning("警告", "请先加载图片")
            return
        
        # 打印当前图片信息
        current_bytes = self.current_image.tobytes()
        current_hash = hashlib.md5(current_bytes).hexdigest()[:8]
        print(f"   - current_image: 尺寸={self.current_image.size}, 模式={self.current_image.mode}, 哈希={current_hash}")
        
        # 检查是否有动图数据
        if hasattr(self, 'current_animated_frames') and self.current_animated_frames:
            frames = self.current_animated_frames.get('frames', [])
            if frames:
                first_frame_bytes = frames[0].tobytes()
                first_frame_hash = hashlib.md5(first_frame_bytes).hexdigest()[:8]
                print(f"   - 检测到动图数据: {len(frames)}帧, 第一帧哈希={first_frame_hash}")
                
                # 比较current_image和第一帧是否一致
                if current_hash == first_frame_hash:
                    print("   - ✅ current_image与动图第一帧一致")
                else:
                    print("   - ⚠️ current_image与动图第一帧不一致!")
        else:
            print("   - 当前无动图数据")
        
        try:
            # 执行压缩预览（不保存结果）
            temp_image = self.current_image.copy()
            
            # 如果需要，先缩放图片
            if self.resize_before_compress_var.get():
                max_dim = self.max_dimension_var.get()
                if max(temp_image.width, temp_image.height) > max_dim:
                    if temp_image.width > temp_image.height:
                        new_size = (max_dim, int(temp_image.height * max_dim / temp_image.width))
                    else:
                        new_size = (int(temp_image.width * max_dim / temp_image.height), max_dim)
                    
                    # 使用安全缩放
                    if FIXER_AVAILABLE:
                        scaled_image = safe_resize_with_timeout(temp_image, new_size, timeout=5.0)
                        if scaled_image:
                            temp_image = scaled_image
                    else:
                        temp_image = temp_image.resize(new_size, Image.Resampling.LANCZOS)
            
            # 获取压缩参数
            format_name = self.format_var.get().upper()
            quality = self.quality_var.get()
            
            # 使用修复器进行安全压缩
            if FIXER_AVAILABLE:
                compressed_result, preview_size = safe_compress_with_timeout(
                    temp_image, format_name, quality, timeout=10.0
                )
                
                if compressed_result is None:
                    # 修复器失败，使用回退方法
                    print("⚠️ 修复器压缩失败，使用回退方法")
                    compressed_result, preview_size = self._fallback_compress(
                        temp_image, format_name, quality, 
                        self.optimize_var.get(), self.progressive_var.get()
                    )
                    
                    if compressed_result is None:
                        raise ValueError("压缩失败")
            else:
                # 没有修复器，使用原始方法但先转换格式
                if format_name == 'JPEG' and temp_image.mode in ('RGBA', 'LA', 'P'):
                    # 手动转换为JPEG兼容格式
                    if temp_image.mode == 'P':
                        if 'transparency' in temp_image.info:
                            # 有透明度，转RGBA再处理
                            temp_image = temp_image.convert('RGBA')
                        else:
                            # 无透明度，直接转RGB
                            temp_image = temp_image.convert('RGB')
                    
                    if temp_image.mode in ('RGBA', 'LA'):
                        # 合成到白色背景
                        background = Image.new('RGB', temp_image.size, (255, 255, 255))
                        if temp_image.mode == 'RGBA':
                            background.paste(temp_image, mask=temp_image.split()[-1])
                        else:
                            background.paste(temp_image)
                        temp_image = background
                
                # 计算压缩后大小
                buffer = io.BytesIO()
                save_kwargs = {}
                if format_name in ['JPEG', 'WEBP']:
                    save_kwargs['quality'] = quality
                    save_kwargs['optimize'] = self.optimize_var.get()
                    
                    if format_name == 'JPEG' and self.progressive_var.get():
                        save_kwargs['progressive'] = True
                
                temp_image.save(buffer, format=format_name, **save_kwargs)
                preview_size = buffer.tell()
            
            # 计算预览压缩率
            compression_ratio = (1 - preview_size / self.original_size) * 100 if self.original_size > 0 else 0
            
            if preview_size > 1024 * 1024:
                size_text = f"{preview_size / (1024 * 1024):.1f} MB"
            elif preview_size > 1024:
                size_text = f"{preview_size / 1024:.1f} KB"
            else:
                size_text = f"{preview_size} B"
            
            message = (
                f"压缩预览结果:\n"
                f"原始大小: {self.original_size / 1024:.1f} KB\n"
                f"压缩后大小: {size_text}\n"
                f"压缩率: {compression_ratio:.1f}%\n"
                f"是否继续压缩？"
            )
            
            result = messagebox.askyesno("压缩预览", message)
            if result:
                self.compress_image()
                
        except Exception as e:
            messagebox.showerror("错误", f"预览压缩失败:{e}")
    
    def compress_image(self):
        """执行图片压缩"""
        print(f"🗜️ [压缩调试] compress_image 被调用")
        print(f"   - current_image: {type(self.current_image) if self.current_image else None}")
        print(f"   - current_animated_frames: {bool(self.current_animated_frames)}")
        
        if hasattr(self, 'current_animated_frames') and self.current_animated_frames:
            frames = self.current_animated_frames.get('frames', [])
            print(f"   - 检测到动画数据: {len(frames)}帧")
        
        if not self.current_image:
            print("[ERROR] compress_image: 没有当前图片")
            messagebox.showwarning("警告", "请先加载图片")
            return
        
        def compress_thread():
            try:
                self.progress.set(0.1)
                self.update_idletasks()
                
                # 如果有动图数据，处理动图压缩
                if self.current_animated_frames:
                    self._compress_animated_frames()
                else:
                    # 处理单张图片压缩
                    self._compress_single_image()
                
                self.progress.set(1.0)
                self.update_idletasks()
                
                # 调用回调函数
                if self.on_compress:
                    # 优先使用用户预览中看到的图像，而不是动画的第一帧
                    if self.current_animated_frames:
                        # 对于动画图像，检查current_image是否与动画第一帧一致
                        first_frame = self.current_animated_frames['frames'][0] if self.current_animated_frames['frames'] else None
                        
                        if (self.current_image and first_frame and 
                            self._images_are_different(self.current_image, first_frame)):
                            # 如果不一致，使用用户实际看到的预览图像
                            result = self.current_image
                            print(f"🔄 [修复] 使用预览图像而非动画第一帧")
                        else:
                            # 如果一致或没有预览图像，使用压缩后的第一帧
                            result = self.compressed_image
                    else:
                        # 单张图片，直接使用压缩结果
                        result = self.compressed_image
                    
                    self.after(0, lambda: self.on_compress(result))
                
                frame_info = f" (处理了 {len(self.current_animated_frames['frames'])} 帧)" if self.current_animated_frames else ""
                self.after(0, lambda: messagebox.showinfo("成功", f"图片压缩完成!{frame_info}"))
                
            except Exception as e:
                print(f"[ERROR] compress_image: 压缩异常: {e}")
                import traceback
                traceback.print_exc()
                error_msg = f"压缩失败:\n{e}"
                self.after(0, lambda msg=error_msg: messagebox.showerror("错误", msg))
            finally:
                self.after(0, lambda: self.progress.set(0))
        
        # 在后台线程中执行压缩
        threading.Thread(target=compress_thread, daemon=True).start()
    
    def _images_are_different(self, img1: Image.Image, img2: Image.Image, threshold: float = 0.95) -> bool:
        """检查两个图像是否明显不同
        
        Args:
            img1: 第一个图像
            img2: 第二个图像  
            threshold: 相似度阈值，低于此值认为图像不同
            
        Returns:
            bool: True表示图像明显不同，False表示图像相似
        """
        try:
            if not img1 or not img2:
                return True
            
            # 如果尺寸不同，直接认为不同
            if img1.size != img2.size:
                return True
            
            # 简单的哈希比较
            import hashlib
            
            # 转换为相同格式进行比较
            if img1.mode != img2.mode:
                if img1.mode == 'RGBA':
                    img1 = img1.convert('RGB')
                if img2.mode == 'RGBA':
                    img2 = img2.convert('RGB')
            
            # 计算图像哈希
            buf1 = io.BytesIO()
            buf2 = io.BytesIO()
            
            img1.save(buf1, format='PNG')
            img2.save(buf2, format='PNG')
            
            hash1 = hashlib.md5(buf1.getvalue()).hexdigest()
            hash2 = hashlib.md5(buf2.getvalue()).hexdigest()
            
            # 如果哈希完全相同，认为是同一图像
            if hash1 == hash2:
                return False
            
            # 进一步的像素级比较（简化版）
            # 缩小到小尺寸进行快速比较
            thumb1 = img1.resize((32, 32), Image.Resampling.LANCZOS)
            thumb2 = img2.resize((32, 32), Image.Resampling.LANCZOS)
            
            # 计算缩略图哈希
            buf1.seek(0)
            buf1.truncate(0)
            buf2.seek(0) 
            buf2.truncate(0)
            
            thumb1.save(buf1, format='PNG')
            thumb2.save(buf2, format='PNG')
            
            thumb_hash1 = hashlib.md5(buf1.getvalue()).hexdigest()
            thumb_hash2 = hashlib.md5(buf2.getvalue()).hexdigest()
            
            return thumb_hash1 != thumb_hash2
            
        except Exception as e:
            print(f"[WARNING] _images_are_different 比较失败: {e}")
            # 发生错误时，保守地认为图像不同
            return True
    
    def _compress_single_image(self):
        """压缩单张图片"""
        compressed_image = self.current_image.copy()
        format_name = self.format_var.get().lower()
        
        # 如果是GIF格式，使用专门的GIF压缩
        if format_name == 'gif':
            quality = int(self.quality_var.get())  # 获取质量参数
            compressed_image = self._compress_gif_image(compressed_image, quality)
            # 将压缩结果赋值给self.compressed_image
            self.compressed_image = compressed_image
        else:
            # 常规图片压缩
            # 如果需要，先缩放图片
            if self.resize_before_compress_var.get():
                max_dim = self.max_dimension_var.get()
                if max(compressed_image.width, compressed_image.height) > max_dim:
                    self.progress.set(0.3)
                    self.update_idletasks()
                    
                    if compressed_image.width > compressed_image.height:
                        new_size = (max_dim, int(compressed_image.height * max_dim / compressed_image.width))
                    else:
                        new_size = (int(compressed_image.width * max_dim / compressed_image.height), max_dim)
                    
                    compressed_image = compressed_image.resize(new_size, Image.Resampling.LANCZOS)
            
            self.progress.set(0.5)
            self.update_idletasks()
            
            # 执行压缩
            quality = self.quality_var.get()
            
            self.progress.set(0.7)
            self.update_idletasks()
            
            self.compressed_image = self.image_processor.compress_image(
                compressed_image,
                quality,
                format_name
            )
        
        # 计算压缩后大小
        buffer = io.BytesIO()
        
        # 处理不同图片模式的兼容性问题
        save_image = self.compressed_image
        
        print(f"[DEBUG] _compress_single_image: save_image type={type(save_image)}, self.compressed_image type={type(self.compressed_image)}")
        
        if save_image is None:
            print("[ERROR] _compress_single_image: save_image为None!")
            raise ValueError("压缩后的图像为None")
        
        if format_name.upper() == 'JPEG' and save_image.mode in ('RGBA', 'LA', 'P'):
            # JPEG不支持透明度和调色板模式，需要转换为RGB
            if save_image.mode == 'P':
                # 调色板模式转换为RGB
                save_image = save_image.convert('RGB')
            else:
                # RGBA/LA模式转换为RGB，用白色背景
                bg = Image.new('RGB', save_image.size, (255, 255, 255))
                if save_image.mode == 'RGBA':
                    bg.paste(save_image, mask=save_image.split()[-1])
                else:
                    bg.paste(save_image, mask=save_image.split()[-1])
                save_image = bg
        
        print(f"[DEBUG] _compress_single_image: 即将保存, save_image type={type(save_image)}, mode={getattr(save_image, 'mode', 'None')}")
        
        # 根据格式设置保存参数
        if format_name.upper() == 'PNG':
            # PNG压缩级别：质量越低，压缩级别越高（文件越小）
            compress_level = int(9 - (quality - 10) * 9 / 90)
            compress_level = max(0, min(9, compress_level))
            save_image.save(buffer, format=format_name.upper(), optimize=True, compress_level=compress_level)
        else:
            save_image.save(buffer, format=format_name.upper(), quality=quality)
            
        self.compressed_size = buffer.tell()
        
        self.progress.set(0.9)
        self.update_idletasks()
        
        # 更新显示信息
        self.after(0, self.update_compressed_info)
    
    def update_compressed_info(self):
        """更新压缩信息显示"""
        try:
            # 更新预览对比组件
            if self.compressed_image:
                self.preview_comparison.set_preview_image(self.compressed_image)
            
            if self.compressed_size > 0:
                # 格式化文件大小
                if self.compressed_size > 1024 * 1024:
                    size_text = f"{self.compressed_size / (1024 * 1024):.2f} MB"
                elif self.compressed_size > 1024:
                    size_text = f"{self.compressed_size / 1024:.1f} KB"
                else:
                    size_text = f"{self.compressed_size} B"
                
                # 检查微信兼容性
                wechat_compatible = self.compressed_size <= 1024 * 1024  # 1MB限制
                compatibility_text = "✅ 符合微信发送要求" if wechat_compatible else "❌ 超过微信1MB限制"
                compatibility_color = ("green", "#90EE90") if wechat_compatible else ("#FF4444", "#FF6666")
                
                # 更新显示
                info_text = f"压缩后大小: {size_text} | {compatibility_text}"
                self.size_info_label.configure(text=info_text, text_color=compatibility_color)
                
            else:
                self.size_info_label.configure(
                    text="💡 微信限制：GIF文件需小于1MB，建议尺寸不超过400×400px",
                    text_color=("orange", "yellow")
                )
        except Exception as e:
            print(f"更新压缩信息显示失败: {e}")
    
    def _compress_animated_frames(self):
        """压缩动图的所有帧"""
        if not self.current_animated_frames:
            print("[ERROR] _compress_animated_frames: 没有动图数据")
            return
        
        format_name = self.format_var.get().lower()
        
        # 如果是GIF格式，使用专门的GIF动图压缩
        if format_name == 'gif':
            self._compress_animated_gif()
            return
        
        # 其他格式的动图压缩
        frames = self.current_animated_frames['frames']
        durations = self.current_animated_frames['durations']
        loop = self.current_animated_frames['loop']
        
        # 处理每一帧
        compressed_frames = []
        total_size = 0
        
        for i, frame in enumerate(frames):
            progress = 0.3 + (0.6 * i / len(frames))
            self.progress.set(progress)
            self.update_idletasks()
            
            # 如果需要，先缩放图片
            compressed_frame = frame.copy()
            if self.resize_before_compress_var.get():
                max_dim = self.max_dimension_var.get()
                if max(compressed_frame.width, compressed_frame.height) > max_dim:
                    if compressed_frame.width > compressed_frame.height:
                        new_size = (max_dim, int(compressed_frame.height * max_dim / compressed_frame.width))
                    else:
                        new_size = (int(compressed_frame.width * max_dim / compressed_frame.height), max_dim)
                    
                    compressed_frame = compressed_frame.resize(new_size, Image.Resampling.LANCZOS)
            
            # 执行压缩
            quality = self.quality_var.get()
            
            final_frame = self.image_processor._compress_image_internal(
                compressed_frame,
                quality,
                format_name
            )
            
            if final_frame is None:
                # 如果压缩失败，使用原始压缩帧
                final_frame = compressed_frame
            
            compressed_frames.append(final_frame)
            
            # 估算压缩后大小
            buffer = io.BytesIO()
            if final_frame is not None:
                final_frame.save(buffer, format=format_name.upper(), quality=quality)
                total_size += buffer.tell()
            else:
                # 使用备用估算
                total_size += 10000  # 估算值
        
        # 更新动图数据
        self.current_animated_frames = {
            'frames': compressed_frames,
            'durations': durations,
            'loop': loop
        }
        
        # 设置压缩信息
        self.compressed_image = compressed_frames[0]
        self.compressed_size = total_size
    
    def _compress_gif_image(self, image, quality=85):
        """压缩单张图片为GIF格式"""
        if image is None:
            print("[ERROR] _compress_gif_image: 输入图像为None!")
            return None
        
        try:
            # GIF尺寸压缩 - 添加安全检查
            if hasattr(self, 'gif_resize_var') and self.gif_resize_var.get():
                max_size = getattr(self, 'gif_max_size_var', ctk.IntVar(value=500)).get()
                if max(image.width, image.height) > max_size:
                    if image.width > image.height:
                        new_size = (max_size, int(image.height * max_size / image.width))
                    else:
                        new_size = (int(image.width * max_size / image.height), max_size)
                    image = image.resize(new_size, Image.Resampling.LANCZOS)
            
            # 根据质量参数动态调整颜色数量
            # 质量越高，颜色数量越多；质量越低，颜色数量越少
            base_colors = 256
            if hasattr(self, 'gif_colors_var'):
                try:
                    base_colors = int(self.gif_colors_var.get())
                except (ValueError, AttributeError):
                    base_colors = 256
            
            quality_factor = quality / 100.0
            
            # 质量影响颜色数量：质量100%使用全部颜色，质量0%使用最少颜色
            min_colors = 8  # 最少8色
            max_colors = base_colors
            adjusted_colors = int(min_colors + (max_colors - min_colors) * quality_factor)
            adjusted_colors = max(min_colors, min(adjusted_colors, max_colors))
            
            # 转换为P模式（调色板模式）以支持GIF
            if image.mode != 'P':
                # 获取抖动设置
                use_dither = True
                if hasattr(self, 'gif_dither_var'):
                    try:
                        use_dither = self.gif_dither_var.get()
                    except AttributeError:
                        use_dither = True
                
                dither = Image.Dither.FLOYDSTEINBERG if use_dither else Image.Dither.NONE
                
                # 如果是RGBA图像，需要先处理透明度
                if image.mode == 'RGBA':
                    # 创建白色背景
                    background = Image.new('RGB', image.size, (255, 255, 255))
                    background.paste(image, mask=image.split()[-1])
                    image = background
                elif image.mode == 'LA':
                    # 灰度+透明度转为灰度
                    image = image.convert('L')
                
                # 转换为调色板模式，使用调整后的颜色数量
                try:
                    quantized_image = image.quantize(colors=adjusted_colors, dither=dither)
                    if quantized_image is not None:
                        image = quantized_image
                    else:
                        print("[ERROR] _compress_gif_image: quantize返回None!")
                        # 如果量化失败，保持RGB模式
                        if image.mode != 'RGB':
                            image = image.convert('RGB')
                except Exception as e:
                    print(f"[ERROR] _compress_gif_image: quantize失败: {e}")
                    # 如果量化失败，保持RGB模式
                    if image.mode != 'RGB':
                        image = image.convert('RGB')
            
            return image
            
        except Exception as e:
            print(f"[ERROR] _compress_gif_image: 异常捕获: {e}")
            # 如果压缩失败，返回RGB版本的图片
            if image.mode in ('RGBA', 'LA', 'P'):
                if image.mode == 'RGBA':
                    # 创建白色背景
                    background = Image.new('RGB', image.size, (255, 255, 255))
                    background.paste(image, mask=image.split()[-1])
                    return background
                else:
                    return image.convert('RGB')
            return image
    
    def _compress_animated_gif(self):
        """压缩GIF动图"""
        if not self.current_animated_frames:
            return
        
        frames = self.current_animated_frames['frames']
        durations = self.current_animated_frames['durations']
        loop = self.current_animated_frames['loop']
        
        # 帧跳跃设置
        frame_skip = self.frame_skip_var.get()
        quality = int(self.quality_var.get())  # 获取质量参数
        
        # 处理每一帧
        compressed_frames = []
        compressed_durations = []
        total_size = 0
        
        for i in range(0, len(frames), frame_skip):
            frame = frames[i]
            progress = 0.3 + (0.6 * i / len(frames))
            self.progress.set(progress)
            self.update_idletasks()
            
            # 压缩单帧，传入质量参数
            compressed_frame = self._compress_gif_image(frame.copy(), quality)
            
            if compressed_frame is None:
                print(f"[ERROR] _compress_animated_gif: 第{i}帧压缩结果为None!")
                # 如果压缩失败，使用原始帧
                compressed_frame = frame.copy()
                if compressed_frame.mode not in ['RGB', 'P']:
                    compressed_frame = compressed_frame.convert('RGB')
            
            compressed_frames.append(compressed_frame)
            
            # 调整持续时间（因为跳帧了）
            if i < len(durations):
                duration = durations[i] * frame_skip  # 补偿跳帧造成的时间损失
                compressed_durations.append(duration)
            else:
                compressed_durations.append(100 * frame_skip)
            
            # 估算压缩后大小
            buffer = io.BytesIO()
            
            if compressed_frame is not None:
                try:
                    compressed_frame.save(buffer, format='GIF', optimize=True)
                    total_size += buffer.tell()
                except Exception as save_error:
                    print(f"[ERROR] _compress_animated_gif: 第{i}帧保存失败: {save_error}")
                    print(f"[DEBUG] compressed_frame info: mode={getattr(compressed_frame, 'mode', 'None')}, size={getattr(compressed_frame, 'size', 'None')}")
                    raise
            else:
                # 如果压缩帧为None，使用原始帧估算大小
                print(f"[ERROR] _compress_animated_gif: 第{i}帧compressed_frame为None, 使用原始帧估算")
                temp_frame = frame.copy()
                if temp_frame.mode not in ['RGB', 'P']:
                    temp_frame = temp_frame.convert('RGB')
                temp_frame.save(buffer, format='GIF', optimize=True)
                total_size += buffer.tell()
        
        # 更新动图数据
        self.current_animated_frames = {
            'frames': compressed_frames,
            'durations': compressed_durations,
            'loop': loop
        }
        
        # 设置压缩信息
        self.compressed_image = compressed_frames[0]
        self.compressed_size = total_size
        
        # 更新压缩信息显示
        self.after(0, self.update_compressed_info)
    
    def save_compressed(self):
        """保存压缩后的图片"""
        print(f"[DEBUG] save_compressed: 开始保存, compressed_image type={type(self.compressed_image)}")
        
        if not self.compressed_image:
            print("[ERROR] save_compressed: 没有压缩图片")
            messagebox.showwarning("警告", "没有压缩图片可保存")
            return

        try:
            format_name = self.format_var.get()
            print(f"[DEBUG] save_compressed: 格式={format_name}")
            
            file_path = filedialog.asksaveasfilename(
                title="保存压缩后的图片",
                defaultextension=f".{format_name}",
                filetypes=[
                    (f"{format_name.upper()}", f"*.{format_name}"),
                    ("所有文件", "*.*")
                ]
            )
            
            if file_path:
                quality = self.quality_var.get()
                print(f"[DEBUG] save_compressed: 文件路径={file_path}, 质量={quality}")
                
                # 检查是否为动图且需要保存动图
                if self.current_animated_frames and format_name.lower() in ['gif', 'webp']:
                    # 保存动图
                    frames = self.current_animated_frames['frames']
                    durations = self.current_animated_frames['durations']
                    loop = self.current_animated_frames['loop']
                    
                    print(f"[DEBUG] save_compressed: 保存动图, 帧数={len(frames)}")
                    for i, frame in enumerate(frames[:3]):  # 只检查前3帧
                        print(f"[DEBUG] save_compressed: 第{i}帧 type={type(frame)}, mode={getattr(frame, 'mode', 'None')}")
                    
                    if self.image_processor.save_animated_image(frames, file_path, durations, loop, quality):
                        messagebox.showinfo("成功", f"压缩动图已保存到:{file_path}")
                    else:
                        messagebox.showerror("错误", "保存压缩动图失败")
                else:
                    # 保存静态图片
                    print(f"[DEBUG] save_compressed: 保存静态图片, compressed_image mode={getattr(self.compressed_image, 'mode', 'None')}")
                    if self.image_processor.save_image(self.compressed_image, file_path, quality):
                        messagebox.showinfo("成功", f"压缩图片已保存到:{file_path}")
                    else:
                        messagebox.showerror("错误", "保存压缩图片失败")
        
        except Exception as e:
            print(f"[ERROR] save_compressed: 异常: {e}")
            import traceback
            traceback.print_exc()
            messagebox.showerror("错误", f"保存压缩图片失败:{e}")
    
    def copy_to_clipboard(self):
        """复制压缩后的图片到剪切板"""
        if not self.compressed_image:
            messagebox.showwarning("警告", "没有压缩图片可复制")
            return

        try:
            # 通过父窗口链获取剪切板管理器
            main_window = self.winfo_toplevel()
            if hasattr(main_window, 'clipboard_manager'):
                # 检查是否为动图且格式支持动画
                format_name = self.format_var.get().lower()
                if self.current_animated_frames and format_name in ['gif', 'webp']:
                    # 复制动图
                    frames = self.current_animated_frames['frames']
                    durations = self.current_animated_frames['durations']
                    output_format = 'GIF' if format_name == 'gif' else 'WEBP'
                    
                    if main_window.clipboard_manager.set_animated_image(frames, durations, output_format):
                        messagebox.showinfo("成功", "压缩动图已复制到剪切板!")
                    else:
                        messagebox.showerror("错误", "复制动图到剪切板失败")
                else:
                    # 复制静态图片
                    if main_window.clipboard_manager.set_image(self.compressed_image):
                        messagebox.showinfo("成功", "压缩图片已复制到剪切板!")
                    else:
                        messagebox.showerror("错误", "复制到剪切板失败")
            else:
                messagebox.showerror("错误", "无法访问剪切板管理器")
        
        except Exception as e:
            messagebox.showerror("错误", f"复制到剪切板失败:{e}")
    
    def clear_preview_cache(self):
        """清理所有预览缓存"""
        try:
            # 清理新的缓存管理器
            if self.preview_cache_manager:
                self.preview_cache_manager.clear_cache()
                print("🗑️ 已清理预览缓存管理器")
            
            # 清理旧的内存缓存
            self._preview_cache.clear()
            print("🗑️ 已清理内存预览缓存")
            
        except Exception as e:
            print(f"⚠️ 清理预览缓存失败: {e}")
    
    def get_cache_info(self):
        """获取缓存信息"""
        if self.preview_cache_manager:
            return self.preview_cache_manager.get_cache_info()
        else:
            return {
                'memory_cache_items': len(self._preview_cache),
                'memory_cache_size': 0,
                'disk_cache_items': 0,
                'disk_cache_size': 0,
                'total_cache_size': 0
            }
    
    def cleanup_old_cache(self):
        """清理旧的缓存文件"""
        if self.preview_cache_manager:
            self.preview_cache_manager.cleanup_old_cache()
    
    def destroy(self):
        """组件销毁时的清理工作"""
        try:
            # 取消待执行的预览更新
            if self._preview_timer:
                self.after_cancel(self._preview_timer)
            
            # 清理缓存（可选，根据需要）
            # self.clear_preview_cache()
            
            print("🧹 图片压缩器组件已清理")
            
        except Exception as e:
            print(f"⚠️ 组件清理失败: {e}")
        
        super().destroy()