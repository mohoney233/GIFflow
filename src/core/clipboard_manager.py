#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
剪切板管理模块
Clipboard Manager Module
"""

import io
import os
import tempfile
import urllib.request
import urllib.parse
import re
from PIL import Image, ImageGrab
import pyperclip
from typing import Optional, Union, List
from .logger_manager import get_logger, track_operation

class ClipboardManager:
    """剪切板管理器"""
    
    def __init__(self, config=None):
        """初始化剪切板管理器"""
        self.last_clipboard_content = None
        self.temp_files = []  # 临时文件列表，用于清理
        self.logger = get_logger()
        self.config = config  # 保存配置引用
        self.logger.info("剪贴板管理器初始化完成")
    
    def _create_temp_file(self, suffix=''):
        """在配置的缓存目录中创建临时文件"""
        try:
            if self.config:
                cache_dir = self.config.get("paths.cache_directory", os.path.join(os.getcwd(), "temp"))
                os.makedirs(cache_dir, exist_ok=True)
            else:
                cache_dir = os.path.join(os.getcwd(), "temp")
                os.makedirs(cache_dir, exist_ok=True)
            
            # 生成唯一的临时文件名
            from datetime import datetime
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            filename = f"temp_{timestamp}{suffix}"
            return os.path.join(cache_dir, filename)
        except Exception:
            # 如果出错，回退到系统临时目录
            import tempfile
            temp_file = tempfile.NamedTemporaryFile(suffix=suffix, delete=False)
            temp_file.close()
            return temp_file.name
    
    def has_image(self) -> bool:
        """检查剪切板是否包含图片"""
        try:
            # 检查是否有图片
            image = ImageGrab.grabclipboard()
            if image is not None:
                return True
            
            # 检查是否有URL（可能是动图链接）
            text = self.get_text()
            if text and self._is_image_url(text):
                return True
                
            return False
        except Exception:
            return False
    
    def get_image(self) -> Optional[Image.Image]:
        """从剪切板获取图片（支持动画）"""
        try:
            # 首先尝试获取图片对象
            image = ImageGrab.grabclipboard()
            
            if image is None:
                # 如果没有图片，检查是否有URL
                text = self.get_text()
                if text and self._is_image_url(text):
                    return self._download_image_from_url(text)
                return None
            
            # 如果是文件列表，尝试读取第一个图片文件
            if isinstance(image, list):
                for file_path in image:
                    if self._is_image_file(file_path):
                        return self._open_image_with_animation_support(file_path)
                return None
            
            # 如果是PIL图像对象
            if isinstance(image, Image.Image):
                return image
            
            return None
            
        except Exception:
            return None
    
    def get_animated_image(self) -> Optional[tuple]:
        """从剪切板获取动画图片的所有帧
        
        Returns:
            tuple: (frames, durations, loop) 如果找到动画
            None: 如果没有找到动画
        """
        try:
            # 检查剪切板内容
            image = ImageGrab.grabclipboard()
            
            if image is None:
                # 检查是否有URL
                text = self.get_text()
                if text and self._is_image_url(text):
                    return self._download_animated_image_from_url(text)
                return None
            
            # 如果是文件列表
            if isinstance(image, list):
                for file_path in image:
                    if self._is_image_file(file_path):
                        return self._load_animated_frames(file_path)
                return None
            
            # 如果是普通图片，不是动画，返回None
            if isinstance(image, Image.Image):
                return None
            
            return None
            
        except Exception:
            return None
    
    @track_operation("复制图片到剪切板", show_progress=True, critical=True)
    def set_image(self, image: Image.Image):
        """将图片复制到剪切板"""
        self.logger.debug(f"开始设置图片到剪贴板 - 尺寸: {image.size}")
        
        # 保存图片到缓存目录
        self._save_to_cache(image, "static")
        
        # 首先尝试使用win32clipboard
        try:
            import win32clipboard
            # 将图片转换为BMP格式并复制到剪切板
            output = io.BytesIO()
            image.save(output, format='BMP')
            data = output.getvalue()[14:]  # 去除BMP文件头
            output.close()

            win32clipboard.OpenClipboard()
            win32clipboard.EmptyClipboard()
            win32clipboard.SetClipboardData(win32clipboard.CF_DIB, data)
            win32clipboard.CloseClipboard()
            
            self.logger.info(f"图片已成功复制到剪贴板 - 尺寸: {image.size}")
            return True
            
        except ImportError:
            # 如果没有win32clipboard，使用备选方案
            self.logger.warning("win32clipboard不可用，使用备选方案")
            
            # 保存为临时文件，然后通过系统剪贴板设置
            temp_file_path = self._create_temp_file('.png')
            image.save(temp_file_path, 'PNG')
            self.temp_files.append(temp_file_path)
            
            # 使用PowerShell作为备选方案
            import subprocess
            if os.name == 'nt':  # Windows
                try:
                    # 使用PowerShell复制图片文件到剪贴板
                    subprocess.run([
                        'powershell', '-command', 
                        f'Add-Type -AssemblyName System.Windows.Forms; '
                        f'$img = [System.Drawing.Image]::FromFile("{temp_file_path}"); '
                        f'[System.Windows.Forms.Clipboard]::SetImage($img); '
                        f'$img.Dispose()'
                    ], check=True, capture_output=True, text=True, timeout=10)
                    
                    self.logger.info("使用PowerShell备选方案成功复制图片到剪贴板")
                    return True
                    
                except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
                    self.logger.warning(f"PowerShell方案失败: {e}")
                    
                    # 最后的备选方案：保存图片到桌面并提示用户
                    save_path = os.path.join(os.path.expanduser("~"), "Desktop", "clipboard_image.png")
                    image.save(save_path, 'PNG')
                    self.logger.info(f"已将图片保存到桌面: {save_path}")
                    return True
                    
            return False
            
        except Exception as e:
            # 处理其他异常
            self.logger.error(f"设置剪切板图片时发生意外错误: {e}")
            try:
                # 最终备选方案：保存到桌面
                save_path = os.path.join(os.path.expanduser("~"), "Desktop", "clipboard_image_fallback.png")
                image.save(save_path, 'PNG')
                self.logger.info(f"已将图片保存到桌面作为备选: {save_path}")
                return True
            except Exception as save_error:
                self.logger.error(f"保存到桌面也失败: {save_error}")
                return False
    
    def set_animated_image(self, frames: List[Image.Image], durations: List[int] = None, 
                           output_format: str = 'GIF') -> bool:
        """将动画图片保存为GIF并复制到剪切板
        
        Args:
            frames: 动画帧列表
            durations: 每帧持续时间列表（毫秒）
            output_format: 输出格式 ('GIF' 或 'WEBP')
            
        Returns:
            是否成功
        """
        try:
            self.logger.info(f"开始处理动画图片到剪贴板 - 帧数: {len(frames)}, 格式: {output_format}")
            
            if not frames:
                self.logger.warning("动画帧列表为空")
                return False
            
            # 保存动画到缓存目录
            self._save_animated_to_cache(frames, durations, output_format)
            
            # 创建临时文件
            suffix = '.gif' if output_format.upper() == 'GIF' else '.webp'
            temp_file_path = self._create_temp_file(suffix)
            
            self.temp_files.append(temp_file_path)
            
            # 准备持续时间数据
            if durations is None:
                durations = [100] * len(frames)  # 默认每帧100ms
            
            # 使用改进的动画保存方法
            from .image_processor import ImageProcessor
            processor = ImageProcessor()
            
            success = processor.save_animated_image(
                frames, 
                temp_file_path, 
                durations=durations, 
                loop=0
            )
            
            if not success:
                self.logger.error(f"保存动画文件失败: {temp_file_path}")
                return False
            
            self.logger.debug(f"动画已保存为{output_format}: {temp_file_path}")
            
            # 将文件路径复制到剪贴板（某些程序可以直接使用）
            # 同时也尝试将第一帧作为静态图片复制
            success_static = self.set_image(frames[0])
            
            # 将动画文件路径也复制到剪贴板
            try:
                import subprocess
                if os.name == 'nt':  # Windows
                    # 使用PowerShell将文件复制到剪贴板
                    cmd = ['powershell', '-command', 
                           f'Set-Clipboard -Path "{temp_file_path}"']
                    result = subprocess.run(cmd, check=True, capture_output=True, text=True)
                    self.logger.info(f"动画文件路径已复制到剪贴板: {temp_file_path}")
                    return True
            except Exception as e:
                self.logger.warning(f"复制动画文件路径失败: {e}")
            
            # 至少确保静态图片复制成功
            if success_static:
                return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"设置动画图片到剪贴板失败: {e}")
            import traceback
            self.logger.error(traceback.format_exc())
            return False
    
    def get_text(self) -> Optional[str]:
        """从剪切板获取文本"""
        try:
            text = pyperclip.paste()
            if text:
                self.logger.debug(f"从剪贴板获取文本成功 - 长度: {len(text)}")
            return text
        except Exception as e:
            self.logger.error(f"从剪切板获取文本失败: {e}")
            return None
    
    def set_text(self, text: str):
        """将文本复制到剪切板"""
        try:
            pyperclip.copy(text)
            self.logger.debug(f"文本已复制到剪贴板 - 长度: {len(text)}")
            return True
        except Exception as e:
            self.logger.error(f"设置剪切板文本失败: {e}")
            return False
    
    def clear(self):
        """清空剪切板"""
        try:
            pyperclip.copy("")
            self.logger.debug("剪贴板已清空")
            return True
        except Exception as e:
            self.logger.error(f"清空剪切板失败: {e}")
            return False
    
    def _is_image_file(self, file_path: str) -> bool:
        """检查文件是否为图片文件"""
        image_extensions = {'.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp', '.tiff', '.ico'}
        return os.path.splitext(file_path.lower())[1] in image_extensions
    
    def _is_image_url(self, url: str) -> bool:
        """检查URL是否为图片链接"""
        try:
            # 检查URL是否以图片扩展名结尾
            image_extensions = {'.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp', '.tiff'}
            parsed_url = url.lower().split('?')[0]  # 去除查询参数
            for ext in image_extensions:
                if parsed_url.endswith(ext):
                    return True
            
            # 检查是否包含常见的图片网站域名
            image_domains = ['imgur.com', 'giphy.com', 'tenor.com', 'gfycat.com']
            for domain in image_domains:
                if domain in url.lower():
                    return True
            
            return False
        except Exception:
            return False
    
    def _download_image_from_url(self, url: str) -> Optional[Image.Image]:
        """从URL下载图片"""
        try:
            # 创建请求对象
            req = urllib.request.Request(
                url, 
                headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                }
            )
            
            with urllib.request.urlopen(req, timeout=10) as response:
                # 创建临时文件
                temp_file_path = self._create_temp_file('.webp')
                with open(temp_file_path, 'wb') as f:
                    f.write(response.read())
                
                self.temp_files.append(temp_file_path)
                
                # 尝试打开图片
                return self._open_image_with_animation_support(temp_file_path)
            
        except Exception:
            return None
    
    def _download_animated_image_from_url(self, url: str) -> Optional[tuple]:
        """从URL下载动画图片的所有帧
        
        Returns:
            tuple: (frames, durations, loop) 如果成功
            None: 如果失败
        """
        try:
            # 创建请求对象
            req = urllib.request.Request(
                url, 
                headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                }
            )
            
            with urllib.request.urlopen(req, timeout=10) as response:
                # 创建临时文件
                temp_file_path = self._create_temp_file('.webp')
                with open(temp_file_path, 'wb') as f:
                    f.write(response.read())
                
                self.temp_files.append(temp_file_path)
                
                # 加载动画帧
                return self._load_animated_frames(temp_file_path)
            
        except Exception:
            return None
    
    def _open_image_with_animation_support(self, file_path: str) -> Optional[Image.Image]:
        """打开图片文件，支持动画格式"""
        try:
            # 尝试用PIL打开
            image = Image.open(file_path)
            
            # 如果是动画格式，返回第一帧
            if hasattr(image, 'is_animated') and image.is_animated:
                image.seek(0)  # 确保在第一帧
                return image
            
            return image
            
        except Exception:
            return None
    
    def _load_animated_frames(self, file_path: str) -> Optional[tuple]:
        """加载动画图片的所有帧
        
        Returns:
            tuple: (frames, durations, loop) 如果成功
            None: 如果失败或不是动画
        """
        try:
            # 尝试用PIL读取动画
            try:
                with Image.open(file_path) as img:
                    if hasattr(img, 'is_animated') and img.is_animated:
                        frames = []
                        durations = []
                        
                        for frame_num in range(img.n_frames):
                            img.seek(frame_num)
                            frame = img.copy()
                            frames.append(frame)
                            
                            # 获取帧持续时间
                            duration = img.info.get('duration', 100)
                            durations.append(duration)
                        
                        # 获取循环信息
                        loop = img.info.get('loop', 0)
                        
                        if frames:
                            return (frames, durations, loop)
            except Exception:
                pass
            
            return None
            
        except Exception:
            return None
    
    def cleanup_temp_files(self):
        """清理临时文件"""
        for temp_file in self.temp_files:
            try:
                if os.path.exists(temp_file):
                    os.unlink(temp_file)
            except Exception:
                pass
        self.temp_files.clear()
    
    def monitor_clipboard(self, callback):
        """监控剪切板变化（简单实现）"""
        try:
            current_content = self.get_text()
            current_image = self.has_image()
            
            if (current_content != self.last_clipboard_content or current_image):
                callback()
                self.last_clipboard_content = current_content
                
        except Exception:
            pass
    
    def _save_to_cache(self, image: Image.Image, image_type: str):
        """保存图片到缓存目录"""
        try:
            if not self.config:
                return
            
            # 获取缓存目录
            cache_dir = self.config.get("paths.cache_directory", os.path.join(os.path.expanduser("~"), "Pictures", "imgclip_cache"))
            os.makedirs(cache_dir, exist_ok=True)
            
            # 生成文件名
            from datetime import datetime
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # 根据图片模式选择格式
            if image.mode in ('RGBA', 'LA'):
                ext = "png"
                format_name = "PNG"
            else:
                ext = "jpg"
                format_name = "JPEG"
            
            filename = f"clipboard_{image_type}_{timestamp}.{ext}"
            filepath = os.path.join(cache_dir, filename)
            
            # 保存图片
            if format_name == "JPEG" and image.mode in ('RGBA', 'LA', 'P'):
                # 转换透明图片为白底
                background = Image.new('RGB', image.size, (255, 255, 255))
                if image.mode == 'P':
                    image = image.convert('RGBA')
                background.paste(image, mask=image.split()[-1] if image.mode == 'RGBA' else None)
                background.save(filepath, format_name, quality=85, optimize=True)
            else:
                image.save(filepath, format_name, quality=85, optimize=True)
            
            file_size = os.path.getsize(filepath)
            print(f"[SAVE] 图片已保存至缓存: {filename} ({file_size / 1024:.1f}KB)")
            
        except Exception as e:
            print(f"[ERROR] 保存图片失败: {e}")
    
    def _save_animated_to_cache(self, frames: List[Image.Image], durations: List[int], output_format: str):
        """保存动画到缓存目录"""
        try:
            if not self.config or not frames:
                return
            
            # 获取缓存目录
            cache_dir = self.config.get("paths.cache_directory", os.path.join(os.path.expanduser("~"), "Pictures", "imgclip_cache"))
            os.makedirs(cache_dir, exist_ok=True)
            
            # 生成文件名
            from datetime import datetime
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            ext = 'gif' if output_format.upper() == 'GIF' else 'webp'
            filename = f"clipboard_animation_{timestamp}.{ext}"
            filepath = os.path.join(cache_dir, filename)
            
            # 确保持续时间
            if not durations:
                durations = [100] * len(frames)
            
            # 转换帧格式以确保兼容性
            processed_frames = []
            for frame in frames:
                if output_format.upper() == 'GIF' and frame.mode not in ('P', 'L'):
                    # 转换为调色板模式以减小GIF文件大小
                    frame = frame.convert('RGB').convert('P', palette=Image.ADAPTIVE)
                processed_frames.append(frame)
            
            # 保存动画
            processed_frames[0].save(
                filepath,
                save_all=True,
                append_images=processed_frames[1:],
                duration=durations,
                loop=0,
                optimize=True
            )
            
            file_size = os.path.getsize(filepath)
            print(f"🎬 [保存] 动画已保存至缓存: {filename} ({file_size / 1024:.1f}KB, {len(frames)}帧)")
            
        except Exception as e:
            print(f"[ERROR] 保存动画失败: {e}")
