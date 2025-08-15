#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
图片预览对比组件
Image Preview Comparison Component
"""

import tkinter as tk
import customtkinter as ctk
from PIL import Image, ImageTk
from typing import Optional, Tuple
import threading
import io
import queue
import time


class ImagePreviewComparison(ctk.CTkFrame):
    """图片预览对比组件"""
    
    def __init__(self, parent, title: str = "预览对比", **kwargs):
        """初始化预览对比组件"""
        super().__init__(parent, **kwargs)
        
        self.title = title
        self.original_image = None
        self.preview_image = None
        self.original_size = None
        self.preview_size = None
        
        # 图片对象引用管理（防止垃圾回收）
        self._original_ctk_image = None
        self._preview_ctk_image = None
        self._image_cache = {}  # 额外的图片缓存
        self._update_queue = queue.Queue()  # UI更新队列
        self._is_updating = False  # 更新状态标志
        
        # 动图支持
        self.original_frames = None
        self.preview_frames = None
        self.original_animation_timer = None
        self.preview_animation_timer = None
        self.original_frame_index = 0
        self.preview_frame_index = 0
        
        self.setup_ui()
    
    def _create_safe_ctk_image(self, image: Image.Image, key: str) -> ctk.CTkImage:
        """安全创建CTkImage对象"""
        try:
            # 确保图片对象有效
            if not hasattr(image, 'size') or not image.size:
                raise ValueError("无效的图片对象")
            
            # 创建CTkImage
            ctk_image = ctk.CTkImage(light_image=image, size=image.size)
            
            # 多重引用保护
            self._image_cache[key] = {
                'ctk_image': ctk_image,
                'pil_image': image.copy(),  # 保存PIL图片副本
                'timestamp': time.time()
            }
            
            return ctk_image
            
        except Exception as e:
            print(f"创建CTkImage失败: {e}")
            return None
    
    def _cleanup_old_images(self):
        """清理旧的图片缓存"""
        try:
            current_time = time.time()
            keys_to_remove = []
            
            for key, cache_data in self._image_cache.items():
                # 清理超过30秒的缓存
                if current_time - cache_data.get('timestamp', 0) > 30:
                    keys_to_remove.append(key)
            
            for key in keys_to_remove:
                del self._image_cache[key]
                
        except Exception as e:
            print(f"清理图片缓存失败: {e}")
    
    def setup_ui(self):
        """设置用户界面"""
        # 标题
        title_label = ctk.CTkLabel(
            self,
            text=f"👀 {self.title}",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        title_label.pack(pady=(10, 5))
        
        # 主预览区域
        preview_frame = ctk.CTkFrame(self)
        preview_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        # 左右对比区域
        comparison_frame = ctk.CTkFrame(preview_frame)
        comparison_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        # 原始图片区域
        self.original_frame = ctk.CTkFrame(comparison_frame)
        self.original_frame.pack(side="left", fill="both", expand=True, padx=(0, 2))
        
        self.original_title = ctk.CTkLabel(
            self.original_frame,
            text="📷 原图",
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.original_title.pack(pady=(5, 0))
        
        self.original_label = ctk.CTkLabel(
            self.original_frame,
            text="暂无图片",
            width=200,
            height=180,  # 减少高度给信息标签留空间
            fg_color=("gray90", "gray20")
        )
        self.original_label.pack(pady=5, padx=5, fill="both", expand=True)
        
        self.original_info = ctk.CTkLabel(
            self.original_frame,
            text="📏 -\n📦 -\n📄 -",
            font=ctk.CTkFont(size=10, weight="bold"),  # 稍微减小字体
            text_color=("gray60", "gray40"),
            justify="left",
            height=60  # 明确设置高度
        )
        self.original_info.pack(pady=(0, 5), fill="x")
        
        # 预览图片区域
        self.preview_frame = ctk.CTkFrame(comparison_frame)
        self.preview_frame.pack(side="right", fill="both", expand=True, padx=(2, 0))
        
        self.preview_title = ctk.CTkLabel(
            self.preview_frame,
            text="✨ 预览",
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.preview_title.pack(pady=(5, 0))
        
        self.preview_label = ctk.CTkLabel(
            self.preview_frame,
            text="暂无预览",
            width=200,
            height=180,  # 减少高度给信息标签留空间
            fg_color=("gray90", "gray20")
        )
        self.preview_label.pack(pady=5, padx=5, fill="both", expand=True)
        
        self.preview_info = ctk.CTkLabel(
            self.preview_frame,
            text="📏 -\n📦 -\n📄 -",
            font=ctk.CTkFont(size=10, weight="bold"),  # 稍微减小字体
            text_color=("gray60", "gray40"),
            justify="left",
            height=60  # 明确设置高度
        )
        self.preview_info.pack(pady=(0, 5), fill="x")
        
        # 对比信息
        self.comparison_info = ctk.CTkLabel(
            preview_frame,
            text="",
            font=ctk.CTkFont(size=10, weight="bold"),
            text_color=("blue", "lightblue"),
            justify="left"
        )
        self.comparison_info.pack(pady=5, fill="x")
    
    def set_original_image(self, image: Image.Image):
        """设置原始图片"""
        if image is None:
            return
            
        # 检查是否为有效的PIL Image对象
        if not hasattr(image, 'size') or not hasattr(image, 'mode'):
            print(f"错误：传入的不是有效的PIL Image对象，类型：{type(image)}")
            return
            
        self.original_image = image.copy()
        
        # 更新显示
        threading.Thread(target=self._update_original_display, daemon=True).start()
    
    def set_preview_image(self, image: Image.Image):
        """设置预览图片"""
        if image is None:
            self.preview_image = None
            self._clear_preview()
            return
            
        self.preview_image = image.copy()
        
        # 复制自定义属性到预览图片
        if hasattr(image, '_file_size'):
            self.preview_image._file_size = image._file_size
        if hasattr(image, '_compress_level'):
            self.preview_image._compress_level = image._compress_level
        if hasattr(image, '_quality'):
            self.preview_image._quality = image._quality
        if hasattr(image, 'format'):
            self.preview_image.format = image.format
        
        # 更新显示
        threading.Thread(target=self._update_preview_display, daemon=True).start()
    
    def _get_image_info(self, image: Image.Image, show_detailed: bool = True) -> str:
        """获取图片详细信息"""
        try:
            width, height = image.size
            mode = image.mode
            format_name = getattr(image, 'format', 'PNG')  # 提前定义format_name
            
            # 计算文件大小 - 优先使用预设的大小信息
            if hasattr(image, '_file_size') and image._file_size:
                file_size = image._file_size
            else:
                # 计算文件大小，尽量使用原始格式和参数
                buffer = io.BytesIO()
                
                # 尝试保存时保持原始特性
                try:
                    if format_name:
                        # 对于PNG格式，如果有压缩级别信息，使用它
                        if format_name.upper() == 'PNG' and hasattr(image, '_compress_level'):
                            compress_level = image._compress_level
                            image.save(buffer, format=format_name, optimize=True, compress_level=compress_level)
                        else:
                            image.save(buffer, format=format_name, optimize=True)
                    else:
                        image.save(buffer, format='PNG', optimize=True)
                        format_name = 'PNG'  # 更新format_name
                except Exception as save_error:
                    # 降级处理
                    image.save(buffer, format='PNG')
                    format_name = 'PNG'  # 更新format_name
                    
                file_size = buffer.tell()
            
            # 格式化文件大小
            if file_size > 1024 * 1024:
                size_text = f"{file_size / (1024 * 1024):.1f} MB"
            elif file_size > 1024:
                size_text = f"{file_size / 1024:.1f} KB"
            else:
                size_text = f"{file_size} B"
            
            if show_detailed:
                # 详细信息模式（用于原来的显示）
                # 像素总数
                pixel_count = width * height
                if pixel_count > 1000000:
                    pixel_text = f"{pixel_count / 1000000:.1f}MP"
                else:
                    pixel_text = f"{pixel_count:,}px"
                
                # 颜色模式描述
                mode_desc = {
                    'RGB': 'RGB (24位)',
                    'RGBA': 'RGBA (32位)',
                    'L': '灰度 (8位)',
                    'LA': '灰度+透明 (16位)',
                    'P': '调色板 (8位)',
                    'CMYK': 'CMYK (32位)',
                    '1': '黑白 (1位)'
                }.get(mode, f'{mode}')
                
                # 颜色通道数
                if hasattr(image, 'getbands'):
                    bands = image.getbands()
                    channels = len(bands) if bands else 1
                else:
                    channels = len(mode) if isinstance(mode, str) else 1
                
                format_name = format_name or '未知'
                
                return (f"尺寸: {width}×{height}\n"
                       f"大小: {size_text}\n"
                       f"格式: {format_name}\n"
                       f"位深: {mode_desc}\n"
                       f"像素: {pixel_text}\n"
                       f"通道: {channels}个")
            else:
                # 简化信息模式（突出文件大小）
                format_name = format_name or '未知'
                return (f"📏 {width}×{height}\n"
                       f"📦 {size_text}\n"
                       f"📄 {format_name}")
            
        except Exception as e:
            print(f"获取图片信息失败: {e}")
            if show_detailed:
                return "尺寸: -\n大小: -\n格式: -\n位深: -\n像素: -\n通道: -"
            else:
                return "📏 -\n📦 -\n📄 -"
    
    def set_original_frames(self, frames: list, durations: list = None):
        """设置原始动图帧"""
        if not frames:
            return
        
        # 调整原始动画的帧速率：稍微降低速度便于观察细节
        adjusted_durations = durations or [100] * len(frames)
        if durations:
            # 对原始动画稍微放慢：增加20%的持续时间，最短120ms
            adjusted_durations = [max(int(d * 1.2), 120) for d in durations]
        else:
            # 默认情况下使用稍慢的速度
            adjusted_durations = [120] * len(frames)
            
        self.original_frames = {
            'frames': frames,
            'durations': adjusted_durations
        }
        self.original_frame_index = 0
        self.original_image = frames[0].copy()
        
        # 停止之前的动画
        if self.original_animation_timer:
            self.after_cancel(self.original_animation_timer)
            
        # 开始动画
        self._animate_original()
        
    def set_preview_frames(self, frames: list, durations: list = None):
        """设置预览动图帧"""
        if not frames:
            return
        
        # 预览帧的持续时间已经在image_compressor中经过优化
        # 这里直接使用传入的durations，不再二次调整
        self.preview_frames = {
            'frames': frames,
            'durations': durations or [100] * len(frames)
        }
        self.preview_frame_index = 0
        self.preview_image = frames[0].copy()
        
        # 停止之前的动画
        if self.preview_animation_timer:
            self.after_cancel(self.preview_animation_timer)
            
        # 开始动画
        self._animate_preview()
    
    def _animate_original(self):
        """播放原始动图"""
        if not self.original_frames:
            return
            
        frames = self.original_frames['frames']
        durations = self.original_frames['durations']
        
        if self.original_frame_index >= len(frames):
            self.original_frame_index = 0
            
        # 更新当前帧
        self.original_image = frames[self.original_frame_index]
        threading.Thread(target=self._update_original_display, daemon=True).start()
        
        # 设置下一帧的定时器
        duration = durations[self.original_frame_index] if self.original_frame_index < len(durations) else 100
        self.original_frame_index += 1
        
        self.original_animation_timer = self.after(duration, self._animate_original)
        
    def _animate_preview(self):
        """播放预览动图"""
        if not self.preview_frames:
            return
            
        frames = self.preview_frames['frames']
        durations = self.preview_frames['durations']
        
        if self.preview_frame_index >= len(frames):
            self.preview_frame_index = 0
            
        # 更新当前帧
        self.preview_image = frames[self.preview_frame_index]
        threading.Thread(target=self._update_preview_display, daemon=True).start()
        
        # 设置下一帧的定时器
        duration = durations[self.preview_frame_index] if self.preview_frame_index < len(durations) else 100
        self.preview_frame_index += 1
        
        self.preview_animation_timer = self.after(duration, self._animate_preview)
    
    def _update_original_display(self):
        """更新原始图片显示"""
        if self.original_image is None:
            return
            
        try:
            # 防止并发更新
            if self._is_updating:
                return
                
            # 调整图片大小以适应显示区域
            display_image = self._resize_for_display(self.original_image, (180, 180))
            
            # 在主线程中同步创建和设置图片
            self._safe_update_original_ui(display_image)
            
        except Exception as e:
            print(f"更新原始图片显示失败: {e}")
    
    def _update_preview_display(self):
        """更新预览图片显示"""
        if self.preview_image is None:
            return
            
        try:
            # 防止并发更新
            if self._is_updating:
                return
                
            # 调整图片大小以适应显示区域
            display_image = self._resize_for_display(self.preview_image, (180, 180))
            
            # 在主线程中同步创建和设置图片
            self._safe_update_preview_ui(display_image)
            
        except Exception as e:
            print(f"更新预览图片显示失败: {e}")
    
    def _safe_update_original_ui(self, display_image):
        """安全更新原始图片UI"""
        def update_ui():
            try:
                self._is_updating = True
                self._cleanup_old_images()  # 清理旧缓存
                
                # 创建新的CTkImage使用安全方法
                ctk_image = self._create_safe_ctk_image(display_image, 'original_current')
                if not ctk_image:
                    return
                
                # 设置强引用
                self._original_ctk_image = ctk_image
                
                # 更新UI - 分步进行，减少出错概率
                try:
                    self.original_label.configure(image=ctk_image)
                    self.original_label.configure(text="")
                    self.original_label.image = ctk_image
                except Exception as ui_error:
                    print(f"更新原始图片标签失败: {ui_error}")
                    return
                
                # 更新详细信息 - 使用简化模式突出显示文件大小
                try:
                    if self.original_image:
                        info_text = self._get_image_info(self.original_image, show_detailed=False)
                        # 移除调试输出
                        self.original_info.configure(text=info_text)
                except Exception as info_error:
                    print(f"更新原始图片信息失败: {info_error}")
                
                # 更新对比信息
                try:
                    self._update_comparison_info()
                except Exception as comp_error:
                    print(f"更新对比信息失败: {comp_error}")
                    
            except Exception as e:
                print(f"安全更新原始图片UI失败: {e}")
            finally:
                self._is_updating = False
        
        # 确保在主线程中执行
        if threading.current_thread() == threading.main_thread():
            update_ui()
        else:
            self.after_idle(update_ui)
    
    def _safe_update_preview_ui(self, display_image):
        """安全更新预览图片UI"""
        def update_ui():
            try:
                self._is_updating = True
                self._cleanup_old_images()  # 清理旧缓存
                
                # 创建新的CTkImage使用安全方法
                ctk_image = self._create_safe_ctk_image(display_image, 'preview_current')
                if not ctk_image:
                    return
                
                # 设置强引用
                self._preview_ctk_image = ctk_image
                
                # 更新UI - 分步进行，减少出错概率
                try:
                    self.preview_label.configure(image=ctk_image)
                    self.preview_label.configure(text="")
                    self.preview_label.image = ctk_image
                except Exception as ui_error:
                    print(f"更新预览图片标签失败: {ui_error}")
                    return
                
                # 更新详细信息 - 使用简化模式突出显示文件大小
                try:
                    if self.preview_image:
                        info_text = self._get_image_info(self.preview_image, show_detailed=False)
                        # 移除调试输出
                        self.preview_info.configure(text=info_text)
                except Exception as info_error:
                    print(f"更新预览图片信息失败: {info_error}")
                
                # 更新对比信息
                try:
                    self._update_comparison_info()
                except Exception as comp_error:
                    print(f"更新对比信息失败: {comp_error}")
                    
            except Exception as e:
                print(f"安全更新预览图片UI失败: {e}")
            finally:
                self._is_updating = False
        
        # 确保在主线程中执行
        if threading.current_thread() == threading.main_thread():
            update_ui()
        else:
            self.after_idle(update_ui)
    
    def _update_comparison_info(self):
        """更新对比信息"""
        if self.original_image is None or self.preview_image is None:
            self.comparison_info.configure(text="")
            return
        
        try:
            # 计算原始图片大小 - 优先使用预设信息
            if hasattr(self.original_image, '_file_size') and self.original_image._file_size:
                original_size = self.original_image._file_size
            else:
                buffer = io.BytesIO()
                format_name = getattr(self.original_image, 'format', 'PNG')
                if format_name:
                    self.original_image.save(buffer, format=format_name)
                else:
                    self.original_image.save(buffer, format='PNG')
                original_size = buffer.tell()
            
            # 计算预览图片大小 - 优先使用预设信息
            if hasattr(self.preview_image, '_file_size') and self.preview_image._file_size:
                preview_size = self.preview_image._file_size
            else:
                buffer = io.BytesIO()
                format_name = getattr(self.preview_image, 'format', 'PNG')
                
                # 尝试使用保存的压缩参数
                try:
                    if format_name:
                        if format_name.upper() == 'PNG' and hasattr(self.preview_image, '_compress_level'):
                            compress_level = self.preview_image._compress_level
                            self.preview_image.save(buffer, format=format_name, optimize=True, compress_level=compress_level)
                        elif format_name.upper() in ['JPEG', 'WEBP'] and hasattr(self.preview_image, '_quality'):
                            quality = self.preview_image._quality
                            self.preview_image.save(buffer, format=format_name, quality=quality, optimize=True)
                        else:
                            self.preview_image.save(buffer, format=format_name, optimize=True)
                    else:
                        self.preview_image.save(buffer, format='PNG', optimize=True)
                except Exception as save_error:
                    # 降级处理
                    self.preview_image.save(buffer, format='PNG')
                    
                preview_size = buffer.tell()
            
            # 计算压缩比例
            if original_size > 0:
                ratio = (original_size - preview_size) / original_size * 100
                if ratio > 0:
                    info_text = (f"🗜️ 压缩效果\n"
                               f"原始: {self._format_file_size(original_size)}\n"
                               f"压缩后: {self._format_file_size(preview_size)}\n"
                               f"减少: {ratio:.1f}% ({self._format_file_size(original_size - preview_size)})")
                    color = ("green", "lightgreen")
                elif ratio < 0:
                    info_text = (f"📈 文件增大\n"
                               f"原始: {self._format_file_size(original_size)}\n"
                               f"处理后: {self._format_file_size(preview_size)}\n"
                               f"增加: {abs(ratio):.1f}% ({self._format_file_size(preview_size - original_size)})")
                    color = ("orange", "yellow")
                else:
                    info_text = (f"📊 大小无变化\n"
                               f"文件大小: {self._format_file_size(original_size)}")
                    color = ("gray", "lightgray")
            else:
                info_text = ""
                color = ("gray", "lightgray")
                
            self.comparison_info.configure(text=info_text, text_color=color)
            
        except Exception as e:
            print(f"更新对比信息失败: {e}")
            self.comparison_info.configure(text="")
    
    def _format_file_size(self, size_bytes: int) -> str:
        """格式化文件大小显示"""
        if size_bytes > 1024 * 1024:
            return f"{size_bytes / (1024 * 1024):.1f} MB"
        elif size_bytes > 1024:
            return f"{size_bytes / 1024:.1f} KB"
        else:
            return f"{size_bytes} B"
        
    def _clear_preview(self):
        """清空预览"""
        # 清理图片引用
        self._preview_ctk_image = None
        if 'preview' in self._image_cache:
            del self._image_cache['preview']
        
        self.preview_label.configure(image=None, text="暂无预览")
        self.preview_label.image = None
        self.preview_info.configure(text="📏 -\n📦 -\n📄 -")
        self.preview_size = None
        self._update_comparison_info()
    
    def _resize_for_display(self, image: Image.Image, max_size: Tuple[int, int]) -> Image.Image:
        """调整图片大小以适应显示区域"""
        # 计算缩放比例
        scale_w = max_size[0] / image.size[0]
        scale_h = max_size[1] / image.size[1]
        scale = min(scale_w, scale_h, 1.0)  # 不放大，只缩小
        
        if scale < 1.0:
            new_size = (int(image.size[0] * scale), int(image.size[1] * scale))
            return image.resize(new_size, Image.Resampling.LANCZOS)
        
        return image
    
    def _format_file_size(self, size_bytes: int) -> str:
        """格式化文件大小"""
        if size_bytes < 1024:
            return f"{size_bytes} B"
        elif size_bytes < 1024 * 1024:
            return f"{size_bytes / 1024:.1f} KB"
        elif size_bytes < 1024 * 1024 * 1024:
            return f"{size_bytes / (1024 * 1024):.1f} MB"
        else:
            return f"{size_bytes / (1024 * 1024 * 1024):.1f} GB"
    
    def clear_all(self):
        """清空所有预览"""
        self.original_image = None
        self.preview_image = None
        self.original_size = None
        self.preview_size = None
        
        # 清理所有图片引用
        self._original_ctk_image = None
        self._preview_ctk_image = None
        self._image_cache.clear()
        
        self.original_label.configure(image=None, text="暂无图片")
        self.original_label.image = None
        self.original_info.configure(text="📏 -\n📦 -\n📄 -")
        
        self._clear_preview()
