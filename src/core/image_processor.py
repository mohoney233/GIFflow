#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
图像处理核心模块
Image Processing Core Module
"""

import os
import io
from PIL import Image, ImageFilter, ImageEnhance, ImageDraw, ImageFont
from typing import Tuple, Optional, List, Union
from .logger_manager import get_logger, track_operation

class ImageProcessor:
    """图像处理器"""
    
    def __init__(self):
        """初始化图像处理器"""
        self.supported_formats = {
            'png': 'PNG',
            'jpg': 'JPEG',
            'jpeg': 'JPEG',
            'gif': 'GIF',
            'webp': 'WEBP',
            'bmp': 'BMP',
            'tiff': 'TIFF'
        }
        
        # 动画支持的格式
        self.animated_formats = {'gif', 'webp'}
    
    def is_animated(self, image: Image.Image) -> bool:
        """检查图片是否为动画"""
        try:
            return hasattr(image, 'is_animated') and image.is_animated and image.n_frames > 1
        except Exception:
            return False
    
    def is_animated_file(self, file_path: str) -> bool:
        """检查文件是否为动画"""
        try:
            # 首先检查文件扩展名
            if not file_path.lower().endswith('.gif'):
                return False
                
            with Image.open(file_path) as img:
                # 强制加载图片基本信息
                img.load()
                
                # 检查是否有动画属性
                if not hasattr(img, 'is_animated'):
                    return False
                    
                # 检查动画状态和帧数
                if not img.is_animated:
                    return False
                    
                # 检查帧数
                n_frames = getattr(img, 'n_frames', 1)
                if n_frames <= 1:
                    return False
                    
                print(f"🎬 检测到动画GIF: {n_frames}帧")
                return True
                
        except Exception as e:
            print(f"动画检测失败: {e}")
            return False
    
    def get_animation_info(self, image: Image.Image) -> dict:
        """获取动画信息"""
        try:
            if not self.is_animated(image):
                return {'is_animated': False, 'frame_count': 1}
            
            info = {
                'is_animated': True,
                'frame_count': image.n_frames,
                'duration': image.info.get('duration', 100),  # 默认100ms每帧
                'loop': image.info.get('loop', 0)  # 循环次数
            }
            
            return info
        except Exception:
            return {'is_animated': False, 'frame_count': 1}
    
    def get_animation_info_from_file(self, file_path: str, progress_callback=None) -> dict:
        """从文件获取动画信息，包含所有帧"""
        import signal
        import time
        
        def timeout_handler(signum, frame):
            raise TimeoutError("动画加载超时")
        
        try:
            # 检查文件是否存在和可读
            if not os.path.exists(file_path):
                print(f"❌ [动画加载] 文件不存在: {file_path}")
                return None
            
            file_size = os.path.getsize(file_path)
            print(f"📁 [动画加载] 文件大小: {file_size / 1024 / 1024:.1f}MB")
            
            # 对大文件设置更长的超时
            timeout_seconds = 30 if file_size > 5 * 1024 * 1024 else 15
            
            # 设置超时信号（仅在支持的系统上）
            old_handler = None
            try:
                old_handler = signal.signal(signal.SIGALRM, timeout_handler)
                signal.alarm(timeout_seconds)
            except (AttributeError, OSError):
                # Windows或不支持信号的系统
                pass
            
            start_time = time.time()
            
            with Image.open(file_path) as img:
                # 基本检查
                if not hasattr(img, 'is_animated'):
                    print(f"⚠️ [动画加载] 图片不支持动画属性")
                    return {'is_animated': False, 'frames': [], 'durations': [], 'loop': 0}
                
                if not img.is_animated or img.n_frames <= 1:
                    print(f"ℹ️ [动画加载] 不是动画文件，帧数: {getattr(img, 'n_frames', 1)}")
                    return {'is_animated': False, 'frames': [], 'durations': [], 'loop': 0}
                
                print(f"🎬 [动画加载] 检测到{img.n_frames}帧动画")
                
                if progress_callback:
                    progress_callback(0.3, f"开始处理{img.n_frames}帧动画...")
                
                frames = []
                durations = []
                
                # 分批处理帧，避免内存过载
                batch_size = 20  # 减少批次大小以提供更频繁的进度更新
                total_frames = img.n_frames
                
                for frame_num in range(total_frames):
                    try:
                        # 检查是否超时
                        elapsed = time.time() - start_time
                        if elapsed > timeout_seconds:
                            print(f"⚠️ [动画加载] 加载超时({elapsed:.1f}s)，已处理{len(frames)}帧")
                            break
                        
                        # 更新进度
                        if progress_callback:
                            progress = 0.3 + (frame_num / total_frames) * 0.6  # 30%-90%
                            progress_callback(progress, f"处理第{frame_num + 1}/{total_frames}帧...")
                        
                        img.seek(frame_num)
                        frame = img.copy()
                        
                        # 处理帧的特殊格式问题
                        if frame.mode == 'P':
                            # 调色板模式（GIF常见问题）
                            if 'transparency' in frame.info:
                                frame = frame.convert('RGBA')
                            else:
                                frame = frame.convert('RGB')
                        elif frame.mode in ('LA', 'L'):
                            # 灰度图转RGB
                            if frame.mode == 'LA':
                                frame = frame.convert('RGBA')
                            else:
                                frame = frame.convert('RGB')
                        
                        # 对过大的帧进行压缩 - 使用优化的缩放方法
                        if max(frame.size) > 2000:
                            # 渐进式缩放以提高性能
                            target_max = 2000
                            current_max = max(frame.size)
                            
                            # 如果缩放比例很大，先快速缩放
                            if current_max > target_max * 2:
                                quick_ratio = (target_max * 1.2) / current_max
                                quick_size = (
                                    int(frame.size[0] * quick_ratio), 
                                    int(frame.size[1] * quick_ratio)
                                )
                                frame = frame.resize(quick_size, Image.Resampling.NEAREST)
                            
                            # 最终高质量缩放
                            final_ratio = target_max / max(frame.size)
                            final_size = (
                                int(frame.size[0] * final_ratio), 
                                int(frame.size[1] * final_ratio)
                            )
                            frame = frame.resize(final_size, Image.Resampling.LANCZOS)
                        
                        frames.append(frame)
                        
                        # 获取帧持续时间
                        duration = img.info.get('duration', 100)
                        if duration <= 0:  # 修复无效持续时间
                            duration = 100
                        durations.append(max(duration, 50))  # 最小50ms
                        
                        # 每处理一批输出进度
                        if (frame_num + 1) % batch_size == 0:
                            print(f"   处理进度: {frame_num + 1}/{total_frames} 帧")
                        
                    except Exception as e:
                        print(f"⚠️ [动画加载] 第{frame_num}帧加载失败: {e}")
                        # 对于严重错误，尝试跳过几帧
                        if "cannot read" in str(e).lower() or "truncated" in str(e).lower():
                            print(f"   检测到严重帧错误，跳过接下来的几帧...")
                            continue
                        else:
                            continue
                
                # 取消超时
                try:
                    signal.alarm(0)
                    if old_handler:
                        signal.signal(signal.SIGALRM, old_handler)
                except (AttributeError, OSError):
                    pass
                
                if not frames:
                    print(f"❌ [动画加载] 未能提取到有效帧")
                    return {'is_animated': False, 'frames': [], 'durations': [], 'loop': 0}
                
                # 获取循环信息
                loop = img.info.get('loop', 0)
                
                load_time = time.time() - start_time
                print(f"✅ [动画加载] 成功加载{len(frames)}帧，耗时{load_time:.1f}s")
                
                return {
                    'is_animated': True,
                    'frames': frames,
                    'durations': durations,
                    'loop': loop,
                    'frame_count': len(frames)
                }
                
        except TimeoutError as e:
            print(f"❌ [动画加载] {e}")
            return None
        except Exception as e:
            print(f"❌ [动画加载] 加载失败: {e}")
            import traceback
            traceback.print_exc()
            return None
        finally:
            # 确保清理超时设置
            try:
                signal.alarm(0)
            except (AttributeError, OSError):
                pass
    
    def convert_format(self, image: Image.Image, target_format: str, quality: int = 85) -> Image.Image:
        """转换图片格式"""
        try:
            target_format = target_format.lower()
            
            if target_format not in self.supported_formats:
                raise ValueError(f"不支持的格式: {target_format}")
            
            # 处理透明度
            if target_format in ['jpg', 'jpeg'] and image.mode in ('RGBA', 'LA'):
                # JPEG不支持透明度，创建白色背景
                background = Image.new('RGB', image.size, (255, 255, 255))
                if image.mode == 'RGBA':
                    background.paste(image, mask=image.split()[-1])
                else:
                    background.paste(image)
                image = background
            
            # 转换为目标格式
            output_buffer = io.BytesIO()
            save_kwargs = {}
            
            if target_format in ['jpg', 'jpeg']:
                save_kwargs['quality'] = quality
                save_kwargs['optimize'] = True
            elif target_format == 'png':
                save_kwargs['optimize'] = True
            elif target_format == 'webp':
                save_kwargs['quality'] = quality
                save_kwargs['method'] = 6
            
            image.save(output_buffer, format=self.supported_formats[target_format], **save_kwargs)
            output_buffer.seek(0)
            
            return Image.open(output_buffer)
            
        except Exception:
            raise
    
    def resize_image(self, image: Image.Image, size: Tuple[int, int], maintain_aspect: bool = True) -> Image.Image:
        """调整图片大小"""
        try:
            if maintain_aspect:
                image.thumbnail(size, Image.Resampling.LANCZOS)
                return image
            else:
                return image.resize(size, Image.Resampling.LANCZOS)
        except Exception:
            raise
    
    def crop_image(self, image: Image.Image, box: Tuple[int, int, int, int]) -> Image.Image:
        """裁剪图片"""
        try:
            return image.crop(box)
        except Exception:
            raise
    
    def rotate_image(self, image: Image.Image, angle: float, expand: bool = True) -> Image.Image:
        """旋转图片"""
        try:
            return image.rotate(angle, expand=expand, fillcolor='white')
        except Exception:
            raise
    
    @track_operation("图片压缩", show_progress=False, critical=True)
    def compress_image(self, image: Image.Image, quality: int = 85, format: str = None) -> Image.Image:
        """压缩图片"""
        if format is None:
            format = image.format or 'PNG'
        
        output_buffer = io.BytesIO()
        
        # 根据格式设置压缩参数
        if format.upper() in ['JPEG', 'JPG']:
            if image.mode in ('RGBA', 'LA', 'P'):
                if image.mode == 'P':
                    # 调色板模式直接转换为RGB
                    image = image.convert('RGB')
                else:
                    # 转换为RGB，处理透明度
                    background = Image.new('RGB', image.size, (255, 255, 255))
                    if image.mode == 'RGBA':
                        background.paste(image, mask=image.split()[-1])
                    else:
                        background.paste(image)
                    image = background
                
                image.save(output_buffer, format='JPEG', quality=quality, optimize=True)
            
            elif format.upper() == 'PNG':
                # PNG智能压缩策略 - 预测试压缩效果
                original_buffer = io.BytesIO()
                image.save(original_buffer, format='PNG', optimize=True, compress_level=6)
                original_size = original_buffer.tell()
                
                if quality <= 30:
                    # 低质量：激进优化，但先测试效果
                    # 计算颜色数量基于质量
                    max_colors = max(16, int(256 * (quality / 30)))
                    
                    # 创建量化版本进行测试
                    test_image = image.copy()
                    
                    if test_image.mode == 'RGBA':
                        # 处理RGBA图片
                        alpha = test_image.split()[-1]
                        alpha_values = set(list(alpha.getdata())[:1000])  # 采样检查
                        
                        if len(alpha_values) == 1 and list(alpha_values)[0] == 255:
                            # 移除无用透明通道
                            test_image = test_image.convert('RGB')
                        elif len(alpha_values) <= 2:
                            # 保持简单透明度
                            test_image = test_image.quantize(colors=max_colors, method=Image.Quantize.FASTOCTREE)
                        else:
                            # 测试透明度处理
                            rgb_image = Image.new('RGB', test_image.size, (255, 255, 255))
                            rgb_image.paste(test_image, mask=alpha)
                            test_image = rgb_image.quantize(colors=max_colors, method=Image.Quantize.MEDIANCUT)
                    else:
                        # RGB图片颜色量化
                        test_image = test_image.quantize(colors=max_colors, method=Image.Quantize.MEDIANCUT)
                    
                    # 测试压缩后大小
                    test_buffer = io.BytesIO()
                    test_image.save(test_buffer, format='PNG', optimize=True, compress_level=9)
                    test_size = test_buffer.tell()
                    
                    # 只有在确实减小文件大小时才使用量化
                    if test_size < original_size * 0.85:  # 至少减少15%
                        image = test_image
                        compress_level = 9
                    else:
                        compress_level = 9
                    
                elif quality <= 60:
                    # 中等质量：平衡优化
                    # 如果图片颜色非常多，进行适度减少
                    if image.mode in ('RGBA', 'RGB'):
                        # 使用采样方式计算颜色数量，避免内存问题
                        sample_data = list(image.getdata())
                        if len(sample_data) > 10000:
                            # 对大图进行采样
                            step = len(sample_data) // 10000
                            sample_data = sample_data[::step]
                        
                        unique_colors = len(set(sample_data))
                        
                        if unique_colors > 1000:  # 超过1000种颜色时进行优化
                            # 中等质量时保留更多颜色，但不超过256（PIL限制）
                            max_colors = min(256, max(64, int(256 * (quality / 60))))
                            
                            try:
                                if image.mode == 'RGBA':
                                    # 检查透明度复杂性
                                    if self._has_simple_alpha(image):
                                        image = image.quantize(colors=max_colors)
                                    else:
                                        alpha = image.split()[-1]
                                        rgb_image = Image.new('RGB', image.size, (255, 255, 255))
                                        rgb_image.paste(image, mask=alpha)
                                        image = rgb_image.quantize(colors=max_colors)
                                else:
                                    image = image.quantize(colors=max_colors)
                            except Exception as e:
                                # 量化失败时保持原图
                                pass
                    
                    compress_level = int(9 - (quality - 30) * 4 / 30)  # 9-5
                    
                else:
                    # 高质量：标准优化
                    compress_level = int(9 - (quality - 60) * 5 / 40)  # 5-0
                
                compress_level = max(0, min(9, compress_level))
                
                image.save(output_buffer, format='PNG', optimize=True, compress_level=compress_level)
            
            elif format.upper() == 'WEBP':
                image.save(output_buffer, format='WEBP', quality=quality, method=6, lossless=False)
            
            else:
                image.save(output_buffer, format=format, quality=quality)
            
            output_buffer.seek(0)
            return Image.open(output_buffer)
    
    def _compress_image_internal(self, image: Image.Image, quality: int = 85, format: str = None) -> Image.Image:
        """内部压缩方法，不输出日志，用于动画帧压缩"""
        if format is None:
            format = image.format or 'PNG'
        
        output_buffer = io.BytesIO()
        
        # 根据格式设置压缩参数
        if format.upper() in ['JPEG', 'JPG']:
            if image.mode in ('RGBA', 'LA', 'P'):
                if image.mode == 'P':
                    # 调色板模式直接转换为RGB
                    image = image.convert('RGB')
                else:
                    # 转换为RGB，处理透明度
                    background = Image.new('RGB', image.size, (255, 255, 255))
                    if image.mode == 'RGBA':
                        background.paste(image, mask=image.split()[-1])
                    else:
                        background.paste(image)
                    image = background
                
            image.save(output_buffer, format='JPEG', quality=quality, optimize=True)
            
        elif format.upper() == 'PNG':
            # PNG智能压缩策略
            if quality <= 30:
                # 低质量：使用调色板模式
                if image.mode != 'P' and self._can_use_palette(image):
                    image = image.convert('P', palette=Image.ADAPTIVE)
            
            # PNG压缩级别映射
            compress_level = max(1, min(9, int((100 - quality) / 10)))
            image.save(output_buffer, format='PNG', optimize=True, compress_level=compress_level)
            
        elif format.upper() == 'WEBP':
            # WebP支持有损和无损压缩
            if quality >= 90:
                image.save(output_buffer, format='WEBP', quality=quality, lossless=True)
            else:
                image.save(output_buffer, format='WEBP', quality=quality, optimize=True)
        
        else:
            image.save(output_buffer, format=format, quality=quality)
        
        output_buffer.seek(0)
        return Image.open(output_buffer)
    
    @track_operation("添加文字水印", show_progress=False, critical=False)
    def add_text(self, image: Image.Image, text: str, position: Tuple[int, int], 
                 font_size: int = 20, color: str = 'black', font_path: str = None) -> Image.Image:
        """在图片上添加文字"""
        draw = ImageDraw.Draw(image)
            
        # 尝试加载字体
        try:
            if font_path and os.path.exists(font_path):
                font = ImageFont.truetype(font_path, font_size)
            else:
                # 使用系统默认字体
                if os.name == 'nt':  # Windows
                    font_path = "C:/Windows/Fonts/msyh.ttc"  # 微软雅黑
                    if os.path.exists(font_path):
                        font = ImageFont.truetype(font_path, font_size)
                    else:
                        font = ImageFont.load_default()
                else:
                    font = ImageFont.load_default()
        except Exception:
            font = ImageFont.load_default()
        
        draw.text(position, text, fill=color, font=font)
        return image
    
    @track_operation("应用图像滤镜", show_progress=False, critical=False)
    def apply_filter(self, image: Image.Image, filter_type: str) -> Image.Image:
        """应用滤镜效果"""
        if filter_type == 'blur':
            return image.filter(ImageFilter.BLUR)
        elif filter_type == 'sharpen':
            return image.filter(ImageFilter.SHARPEN)
        elif filter_type == 'smooth':
            return image.filter(ImageFilter.SMOOTH)
        elif filter_type == 'edge_enhance':
            return image.filter(ImageFilter.EDGE_ENHANCE)
        elif filter_type == 'emboss':
            return image.filter(ImageFilter.EMBOSS)
        elif filter_type == 'grayscale':
            return image.convert('L').convert('RGB')
        else:
            return image
    
    @track_operation("调整图像亮度", show_progress=False, critical=False)
    def adjust_brightness(self, image: Image.Image, factor: float) -> Image.Image:
        """调整亮度"""
        enhancer = ImageEnhance.Brightness(image)
        return enhancer.enhance(factor)
    
    @track_operation("调整图像对比度", show_progress=False, critical=False)  
    def adjust_contrast(self, image: Image.Image, factor: float) -> Image.Image:
        """调整对比度"""
        enhancer = ImageEnhance.Contrast(image)
        return enhancer.enhance(factor)
    
    @track_operation("调整图像饱和度", show_progress=False, critical=False)
    def adjust_saturation(self, image: Image.Image, factor: float) -> Image.Image:
        """调整饱和度"""
        enhancer = ImageEnhance.Color(image)
        return enhancer.enhance(factor)
    
    @track_operation("创建图像缩略图", show_progress=False, critical=False) 
    def create_thumbnail(self, image: Image.Image, size: Tuple[int, int] = (200, 200)) -> Image.Image:
        """创建缩略图"""
        thumbnail = image.copy()
        thumbnail.thumbnail(size, Image.Resampling.LANCZOS)
        return thumbnail
    
    @track_operation("获取图像信息", show_progress=False, critical=False)
    def get_image_info(self, image: Image.Image) -> dict:
        """获取图片信息"""
        return {
            'format': image.format,
            'mode': image.mode,
            'size': image.size,
            'width': image.width,
            'height': image.height,
            'has_transparency': image.mode in ('RGBA', 'LA') or 'transparency' in image.info
        }
    
    @track_operation("保存图像文件", show_progress=True, critical=True)
    def save_image(self, image: Image.Image, file_path: str, quality: int = 85) -> bool:
        """保存图片到文件"""
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        
        # 根据文件扩展名确定格式
        _, ext = os.path.splitext(file_path)
        format_name = ext[1:].lower()
        
        if format_name not in self.supported_formats:
            raise ValueError(f"不支持的文件格式: {format_name}")
        
        save_kwargs = {}
        pil_format = self.supported_formats[format_name]
        
        # 处理特殊格式
        if format_name in ['jpg', 'jpeg']:
            if image.mode in ('RGBA', 'LA'):
                background = Image.new('RGB', image.size, (255, 255, 255))
                if image.mode == 'RGBA':
                    background.paste(image, mask=image.split()[-1])
                else:
                    background.paste(image)
                image = background
            save_kwargs['quality'] = quality
            save_kwargs['optimize'] = True
        
        elif format_name == 'png':
            save_kwargs['optimize'] = True
        
        elif format_name == 'webp':
            save_kwargs['quality'] = quality
            save_kwargs['method'] = 6
        
        image.save(file_path, format=pil_format, **save_kwargs)
        return True
    
    @track_operation("转换动画格式", show_progress=True, critical=False)
    def convert_animated_format(self, image_frames: List[Image.Image], target_format: str, 
                               quality: int = 85, duration: int = 100) -> List[Image.Image]:
        """转换动画图片格式"""
        target_format = target_format.lower()
        
        if target_format not in self.supported_formats:
            raise ValueError(f"不支持的格式: {target_format}")
        
        converted_frames = []
        
        for frame in image_frames:
            # 处理透明度
            if target_format in ['jpg', 'jpeg'] and frame.mode in ('RGBA', 'LA'):
                background = Image.new('RGB', frame.size, (255, 255, 255))
                if frame.mode == 'RGBA':
                    background.paste(frame, mask=frame.split()[-1])
                else:
                    background.paste(frame)
                frame = background
            
            converted_frames.append(frame)
        
        return converted_frames
    
    @track_operation("保存动画图像", show_progress=True, critical=True)
    def save_animated_image(self, image_frames: List[Image.Image], file_path: str, 
                           durations: List[int] = None, loop: int = 0, quality: int = 85) -> bool:
        """保存动画图片，支持GIF和WebP格式，自动处理颜色模式"""
        try:
            if not image_frames:
                print("错误：动画帧列表为空")
                return False
                if frame is None:
                    print(f"[ERROR] save_animated_image: 第{i}帧为None!")
                    return False
            
            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            
            # 根据文件扩展名确定格式
            _, ext = os.path.splitext(file_path)
            format_name = ext[1:].lower()
            
            # 如果没有提供持续时间，使用默认值
            if durations is None:
                durations = [100] * len(image_frames)
            elif len(durations) != len(image_frames):
                # 调整持续时间列表长度
                if len(durations) < len(image_frames):
                    durations.extend([durations[-1]] * (len(image_frames) - len(durations)))
                else:
                    durations = durations[:len(image_frames)]
            
            print(f"保存动画：{len(image_frames)}帧，格式：{format_name.upper()}")
            
            if format_name == 'gif':
                # 保存为GIF动画 - 需要特殊处理颜色模式
                processed_frames = []
                
                for i, frame in enumerate(image_frames):
                    try:
                        if frame is None:
                            print(f"[ERROR] save_animated_image: 第{i}帧为None，跳过")
                            continue
                        
                        # 转换颜色模式以支持GIF
                        if frame.mode == 'RGBA':
                            # RGBA转RGB，白色背景
                            background = Image.new('RGB', frame.size, (255, 255, 255))
                            background.paste(frame, mask=frame.split()[-1])  # 使用alpha通道作为mask
                            frame = background
                        elif frame.mode not in ['RGB', 'P']:
                            frame = frame.convert('RGB')
                        
                        # 为了更好的GIF质量，可以进行颜色量化
                        if frame.mode == 'RGB':
                            # 转换为P模式（调色板模式）以获得更好的GIF兼容性
                            try:
                                quantized_frame = frame.quantize(colors=256, method=Image.Quantize.MEDIANCUT)
                                if quantized_frame is not None:
                                    frame = quantized_frame
                                else:
                                    print(f"[ERROR] save_animated_image: 第{i}帧量化返回None")
                            except Exception as quant_e:
                                print(f"[ERROR] save_animated_image: 第{i}帧量化失败: {quant_e}")
                        
                        processed_frames.append(frame)
                        
                    except Exception as e:
                        print(f"处理第{i}帧时出错: {e}")
                        # 如果处理失败，尝试基本转换
                        if frame is not None and frame.mode != 'RGB':
                            frame = frame.convert('RGB')
                        if frame is not None:
                            processed_frames.append(frame)
                
                if not processed_frames:
                    print("错误：没有成功处理的帧")
                    return False
                
                # 保存GIF
                first_frame = processed_frames[0]
                
                if first_frame is None:
                    print("[ERROR] save_animated_image: 第一帧为None!")
                    return False
                
                try:
                    first_frame.save(
                        file_path,
                        format='GIF',
                        save_all=True,
                        append_images=processed_frames[1:] if len(processed_frames) > 1 else [],
                        duration=durations,
                        loop=loop,
                        optimize=False,  # 关闭优化以避免潜在的兼容性问题
                        disposal=2  # 清除到背景色
                    )
                    print(f"GIF保存成功: {file_path}")
                except Exception as save_e:
                    print(f"[ERROR] save_animated_image: GIF保存失败: {save_e}")
                    import traceback
                    traceback.print_exc()
                    return False
            
            elif format_name == 'webp':
                # 保存为WebP动画
                processed_frames = []
                
                for frame in image_frames:
                    # WebP支持RGBA，但确保模式正确
                    if frame.mode not in ['RGB', 'RGBA']:
                        if frame.mode == 'P' and 'transparency' in frame.info:
                            frame = frame.convert('RGBA')
                        else:
                            frame = frame.convert('RGB')
                    processed_frames.append(frame)
                
                first_frame = processed_frames[0]
                first_frame.save(
                    file_path,
                    format='WEBP',
                    save_all=True,
                    append_images=processed_frames[1:] if len(processed_frames) > 1 else [],
                    duration=durations,
                    loop=loop,
                    quality=quality,
                    method=6,
                    lossless=False
                )
                print(f"WebP保存成功: {file_path}")
            
            else:
                # 其他格式只保存第一帧
                print(f"不支持的动画格式 {format_name}，只保存第一帧")
                self.save_image(image_frames[0], file_path, quality)
            
            return True
            
        except Exception as e:
            print(f"保存动画图片失败: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def resize_animated_frames(self, image_frames: List[Image.Image], size: Tuple[int, int], 
                              maintain_aspect: bool = True) -> List[Image.Image]:
        """调整动画图片所有帧的大小"""
        try:
            resized_frames = []
            for frame in image_frames:
                if maintain_aspect:
                    frame_copy = frame.copy()
                    frame_copy.thumbnail(size, Image.Resampling.LANCZOS)
                    resized_frames.append(frame_copy)
                else:
                    resized_frames.append(frame.resize(size, Image.Resampling.LANCZOS))
            
            return resized_frames
            
        except Exception as e:
            print(f"调整动画帧大小失败: {e}")
            raise
    
    @track_operation("动画压缩", show_progress=False, critical=True)
    def compress_animated_image(self, image_frames: List[Image.Image], quality: int = 85) -> List[Image.Image]:
        """压缩动画图片所有帧"""
        try:
            compressed_frames = []
            
            for frame in image_frames:
                # 使用内部压缩方法，避免每帧都输出日志
                compressed_frame = self._compress_image_internal(frame, quality, 'webp')
                compressed_frames.append(compressed_frame)
            
            return compressed_frames
            
        except Exception as e:
            print(f"压缩动画帧失败: {e}")
            raise
    
    def _can_use_palette(self, image: Image.Image) -> bool:
        """判断图片是否适合使用调色板模式"""
        try:
            # 转换为RGB进行颜色分析
            if image.mode == 'RGBA':
                # 检查透明像素
                alpha = image.split()[-1]
                transparent_pixels = sum(1 for pixel in alpha.getdata() if pixel < 255)
                if transparent_pixels > image.size[0] * image.size[1] * 0.1:  # 超过10%透明
                    return False
                rgb_image = Image.new('RGB', image.size, (255, 255, 255))
                rgb_image.paste(image, mask=alpha)
            else:
                rgb_image = image.convert('RGB')
            
            # 统计颜色数量（采样方式，避免处理过大图片）
            sample_size = min(50000, image.size[0] * image.size[1])
            if sample_size < image.size[0] * image.size[1]:
                # 缩小图片进行采样
                sample_ratio = (sample_size / (image.size[0] * image.size[1])) ** 0.5
                sample_size = (int(image.size[0] * sample_ratio), int(image.size[1] * sample_ratio))
                rgb_image = rgb_image.resize(sample_size, Image.Resampling.LANCZOS)
            
            # 计算唯一颜色数
            colors = set(rgb_image.getdata())
            unique_colors = len(colors)
            
            # 如果颜色数少于256，适合调色板
            return unique_colors <= 256
            
        except Exception as e:
            print(f"颜色分析失败: {e}")
            return False
    
    def _has_simple_alpha(self, image: Image.Image) -> bool:
        """判断图片是否有简单的透明度"""
        try:
            if image.mode != 'RGBA':
                return False
                
            alpha = image.split()[-1]
            alpha_values = set(alpha.getdata())
            
            # 如果只有完全透明和完全不透明，认为是简单透明度
            simple_alpha = alpha_values.issubset({0, 255})
            
            return simple_alpha
            
        except Exception as e:
            print(f"透明度分析失败: {e}")
            return False
    
    def extract_frame(self, image: Image.Image, frame_number: int = 0) -> Image.Image:
        """从动画中提取指定帧"""
        try:
            if not self.is_animated(image):
                return image
            
            if frame_number >= image.n_frames:
                frame_number = 0
            
            image.seek(frame_number)
            return image.copy()
            
        except Exception as e:
            print(f"提取动画帧失败: {e}")
            return image
    
    def get_all_frames(self, image: Image.Image) -> List[Image.Image]:
        """获取动画的所有帧"""
        try:
            if not self.is_animated(image):
                return [image]
            
            frames = []
            for frame_num in range(image.n_frames):
                image.seek(frame_num)
                frames.append(image.copy())
            
            return frames
            
        except Exception as e:
            print(f"获取动画帧失败: {e}")
            return [image]
