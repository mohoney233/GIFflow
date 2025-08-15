#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
预览缓存管理器
Preview Cache Manager
"""

import os
import hashlib
import threading
import time
from typing import Dict, Optional, Tuple, Any, List
from PIL import Image
import pickle
from collections import OrderedDict

class PreviewCacheManager:
    """预览缓存管理器"""
    
    def __init__(self, cache_dir: str, max_memory_size: int = 100 * 1024 * 1024,  # 100MB
                 max_disk_size: int = 500 * 1024 * 1024):  # 500MB
        """
        初始化缓存管理器
        
        Args:
            cache_dir: 缓存目录
            max_memory_size: 最大内存缓存大小（字节）
            max_disk_size: 最大磁盘缓存大小（字节）
        """
        self.cache_dir = os.path.join(cache_dir, "preview_cache")
        self.max_memory_size = max_memory_size
        self.max_disk_size = max_disk_size
        
        # 内存缓存 - 使用LRU
        self.memory_cache: OrderedDict = OrderedDict()
        self.memory_cache_size = 0
        
        # 磁盘缓存索引
        self.disk_cache_index = {}
        
        # 线程锁
        self.lock = threading.RLock()
        
        # 初始化缓存目录
        os.makedirs(self.cache_dir, exist_ok=True)
        
        # 加载磁盘缓存索引
        self._load_disk_cache_index()
        
        print(f"🗃️ 预览缓存管理器已初始化:")
        print(f"   📁 缓存目录: {self.cache_dir}")
        print(f"   💾 内存缓存限制: {max_memory_size / (1024*1024):.1f}MB")
        print(f"   💿 磁盘缓存限制: {max_disk_size / (1024*1024):.1f}MB")
        
        # 预处理相关
        self.preprocess_queue = []
        self.preprocess_thread = None
        self.preprocess_running = False
        
        # 常用预览尺寸
        self.common_sizes = [
            (400, 300),    # 小预览
            (800, 600),    # 中预览
            (1200, 900),   # 大预览
        ]
    
    def _generate_cache_key(self, image_hash: str, width: int, height: int, 
                          quality: int = None, format_type: str = None) -> str:
        """生成缓存键"""
        key_parts = [image_hash, str(width), str(height)]
        if quality is not None:
            key_parts.append(f"q{quality}")
        if format_type:
            key_parts.append(format_type.lower())
        return "_".join(key_parts)
    
    def _get_image_hash(self, image: Image.Image) -> str:
        """计算图片哈希值 - 基于图片内容而非对象ID"""
        try:
            # 使用图片内容生成更稳定的哈希
            # 降采样到小尺寸来计算内容哈希
            thumbnail_size = (64, 64)
            thumbnail = image.copy()
            thumbnail.thumbnail(thumbnail_size, Image.Resampling.LANCZOS)
            
            # 转换为RGB确保一致性
            if thumbnail.mode != 'RGB':
                thumbnail = thumbnail.convert('RGB')
            
            # 计算像素数据哈希
            try:
                import numpy as np
                pixel_data = np.array(thumbnail)
                content_hash = hashlib.md5(pixel_data.tobytes()).hexdigest()[:8]
            except ImportError:
                # 没有numpy时的回退方法
                import io
                buffer = io.BytesIO()
                thumbnail.save(buffer, format='PNG')
                content_hash = hashlib.md5(buffer.getvalue()).hexdigest()[:8]
            
            # 结合尺寸和模式信息
            size_mode = f"{image.size[0]}x{image.size[1]}_{image.mode}"
            combined_hash = hashlib.md5(f"{content_hash}_{size_mode}".encode()).hexdigest()[:12]
            
            return combined_hash
            
        except Exception as e:
            # 回退到简单方法
            print(f"⚠️ 内容哈希计算失败，使用简单方法: {e}")
            image_data = f"{image.size}_{image.mode}"
            return hashlib.md5(image_data.encode()).hexdigest()[:12]
    
    def _estimate_image_size(self, image: Image.Image) -> int:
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
    
    def _should_use_memory_cache(self, image: Image.Image) -> bool:
        """判断是否应该使用内存缓存"""
        estimated_size = self._estimate_image_size(image)
        # 小于10MB的图片使用内存缓存
        return estimated_size < 10 * 1024 * 1024
    
    def _cleanup_memory_cache(self, required_size: int):
        """清理内存缓存以腾出空间"""
        while (self.memory_cache_size + required_size > self.max_memory_size 
               and len(self.memory_cache) > 0):
            # 移除最旧的缓存项
            oldest_key = next(iter(self.memory_cache))
            oldest_image = self.memory_cache.pop(oldest_key)
            removed_size = self._estimate_image_size(oldest_image)
            self.memory_cache_size -= removed_size
            print(f"🗑️ 清理内存缓存: {oldest_key} ({removed_size / (1024*1024):.1f}MB)")
    
    def _get_disk_cache_path(self, cache_key: str) -> str:
        """获取磁盘缓存文件路径"""
        return os.path.join(self.cache_dir, f"{cache_key}.pkl")
    
    def _load_disk_cache_index(self):
        """加载磁盘缓存索引"""
        try:
            index_file = os.path.join(self.cache_dir, "cache_index.pkl")
            if os.path.exists(index_file):
                with open(index_file, 'rb') as f:
                    self.disk_cache_index = pickle.load(f)
                print(f"📚 加载磁盘缓存索引: {len(self.disk_cache_index)} 项")
        except Exception as e:
            print(f"⚠️ 加载磁盘缓存索引失败: {e}")
            self.disk_cache_index = {}
    
    def _save_disk_cache_index(self):
        """保存磁盘缓存索引"""
        try:
            index_file = os.path.join(self.cache_dir, "cache_index.pkl")
            with open(index_file, 'wb') as f:
                pickle.dump(self.disk_cache_index, f)
        except Exception as e:
            print(f"⚠️ 保存磁盘缓存索引失败: {e}")
    
    def _save_to_disk_cache(self, cache_key: str, image: Image.Image):
        """保存图片到磁盘缓存"""
        try:
            cache_path = self._get_disk_cache_path(cache_key)
            
            # 保存图片数据
            image_data = {
                'image': image,
                'size': image.size,
                'mode': image.mode,
                'timestamp': time.time()
            }
            
            with open(cache_path, 'wb') as f:
                pickle.dump(image_data, f)
            
            # 更新索引
            file_size = os.path.getsize(cache_path)
            self.disk_cache_index[cache_key] = {
                'path': cache_path,
                'size': file_size,
                'timestamp': time.time()
            }
            
            self._save_disk_cache_index()
            print(f"💿 保存到磁盘缓存: {cache_key} ({file_size / (1024*1024):.1f}MB)")
            
        except Exception as e:
            print(f"❌ 保存磁盘缓存失败: {e}")
    
    def _load_from_disk_cache(self, cache_key: str) -> Optional[Image.Image]:
        """从磁盘缓存加载图片"""
        try:
            if cache_key not in self.disk_cache_index:
                return None
            
            cache_path = self.disk_cache_index[cache_key]['path']
            if not os.path.exists(cache_path):
                # 清理无效索引
                del self.disk_cache_index[cache_key]
                self._save_disk_cache_index()
                return None
            
            with open(cache_path, 'rb') as f:
                image_data = pickle.load(f)
            
            print(f"📀 从磁盘缓存加载: {cache_key}")
            return image_data['image']
            
        except Exception as e:
            print(f"❌ 从磁盘缓存加载失败: {e}")
            return None
    
    def get_cached_preview(self, original_image: Image.Image, width: int, height: int,
                          quality: int = None, format_type: str = None) -> Optional[Image.Image]:
        """获取缓存的预览图片"""
        with self.lock:
            image_hash = self._get_image_hash(original_image)
            cache_key = self._generate_cache_key(image_hash, width, height, quality, format_type)
            
            # 首先检查内存缓存
            if cache_key in self.memory_cache:
                # 移动到最近使用位置
                cached_image = self.memory_cache.pop(cache_key)
                self.memory_cache[cache_key] = cached_image
                print(f"💾 内存缓存命中: {cache_key}")
                return cached_image.copy()  # 返回副本
            
            # 检查磁盘缓存
            cached_image = self._load_from_disk_cache(cache_key)
            if cached_image:
                # 如果图片较小，加载到内存缓存
                if self._should_use_memory_cache(cached_image):
                    self._add_to_memory_cache(cache_key, cached_image)
                return cached_image.copy()
            
            return None
    
    def _add_to_memory_cache(self, cache_key: str, image: Image.Image):
        """添加到内存缓存"""
        if not self._should_use_memory_cache(image):
            return
        
        estimated_size = self._estimate_image_size(image)
        
        # 清理空间
        self._cleanup_memory_cache(estimated_size)
        
        # 添加到缓存
        self.memory_cache[cache_key] = image
        self.memory_cache_size += estimated_size
        
        print(f"💾 添加到内存缓存: {cache_key} ({estimated_size / (1024*1024):.1f}MB)")
    
    def cache_preview(self, original_image: Image.Image, preview_image: Image.Image,
                     width: int, height: int, quality: int = None, format_type: str = None):
        """缓存预览图片"""
        with self.lock:
            image_hash = self._get_image_hash(original_image)
            cache_key = self._generate_cache_key(image_hash, width, height, quality, format_type)
            
            # 根据图片大小选择缓存位置
            if self._should_use_memory_cache(preview_image):
                self._add_to_memory_cache(cache_key, preview_image.copy())
            else:
                # 大图片保存到磁盘
                self._save_to_disk_cache(cache_key, preview_image)
    
    def get_or_create_preview(self, image: Image.Image, max_size: int = 1200, 
                            quality: int = 75, format_type: str = "JPEG") -> dict:
        """获取或创建预览图片"""
        try:
            # 计算合适的预览尺寸
            width, height = image.size
            if max(width, height) > max_size:
                ratio = max_size / max(width, height)
                preview_width = int(width * ratio)
                preview_height = int(height * ratio)
            else:
                preview_width, preview_height = width, height
            
            # 尝试获取缓存的预览
            cached_preview = self.get_cached_preview(
                image, preview_width, preview_height, quality, format_type
            )
            
            if cached_preview:
                return {
                    'preview': cached_preview,
                    'info': f"{format_type.lower()} Q{quality}",
                    'from_cache': True
                }
            
            # 创建新的预览
            print("⚙️ 生成新的预览图片...")
            preview_image = image.copy()
            
            # 调整尺寸
            if (preview_width, preview_height) != (width, height):
                preview_image = preview_image.resize(
                    (preview_width, preview_height), 
                    Image.Resampling.LANCZOS
                )
            
            # 缓存预览
            self.cache_preview(
                image, preview_image, preview_width, preview_height, quality, format_type
            )
            
            print(f"💾 预览已保存到缓存管理器: {format_type.lower()} Q{quality}")
            
            return {
                'preview': preview_image,
                'info': f"{format_type.lower()} Q{quality}",
                'from_cache': False
            }
            
        except Exception as e:
            print(f"❌ 获取或创建预览失败: {e}")
            return None
    
    def clear_cache(self):
        """清理所有缓存"""
        with self.lock:
            # 清理内存缓存
            self.memory_cache.clear()
            self.memory_cache_size = 0
            
            # 清理磁盘缓存
            try:
                import shutil
                if os.path.exists(self.cache_dir):
                    shutil.rmtree(self.cache_dir)
                    os.makedirs(self.cache_dir, exist_ok=True)
                self.disk_cache_index.clear()
                print("🗑️ 已清理所有预览缓存")
            except Exception as e:
                print(f"❌ 清理磁盘缓存失败: {e}")
    
    def get_cache_info(self) -> Dict[str, Any]:
        """获取缓存信息"""
        with self.lock:
            disk_cache_size = sum(item['size'] for item in self.disk_cache_index.values())
            
            return {
                'memory_cache_items': len(self.memory_cache),
                'memory_cache_size': self.memory_cache_size,
                'disk_cache_items': len(self.disk_cache_index),
                'disk_cache_size': disk_cache_size,
                'total_cache_size': self.memory_cache_size + disk_cache_size
            }
    
    def cleanup_old_cache(self, max_age_days: int = 7):
        """清理旧的缓存文件"""
        with self.lock:
            current_time = time.time()
            max_age_seconds = max_age_days * 24 * 60 * 60
            
            # 清理磁盘缓存
            keys_to_remove = []
            for cache_key, cache_info in self.disk_cache_index.items():
                if current_time - cache_info['timestamp'] > max_age_seconds:
                    try:
                        if os.path.exists(cache_info['path']):
                            os.remove(cache_info['path'])
                        keys_to_remove.append(cache_key)
                    except Exception as e:
                        print(f"❌ 删除过期缓存失败: {e}")
            
            for key in keys_to_remove:
                del self.disk_cache_index[key]
            
            if keys_to_remove:
                self._save_disk_cache_index()
                print(f"🗑️ 清理了 {len(keys_to_remove)} 个过期缓存文件")
    
    def start_async_preprocessing(self, image: Image.Image, qualities: List[int] = None, 
                                formats: List[str] = None):
        """开始异步预处理常用尺寸的预览"""
        try:
            if qualities is None:
                qualities = [70, 85, 95]  # 常用质量
            if formats is None:
                formats = ['JPEG', 'PNG', 'WEBP']  # 常用格式
            
            # 检查图片是否足够大，值得预处理
            image_size_mb = self._estimate_image_size(image) / (1024 * 1024)
            if image_size_mb < 5:  # 小于5MB不需要预处理
                return
            
            # 添加到预处理队列
            preprocess_task = {
                'image': image.copy(),
                'qualities': qualities,
                'formats': formats,
                'timestamp': time.time()
            }
            
            with self.lock:
                self.preprocess_queue.append(preprocess_task)
                
                # 启动预处理线程
                if not self.preprocess_running:
                    self.preprocess_running = True
                    self.preprocess_thread = threading.Thread(
                        target=self._preprocess_worker, 
                        daemon=True
                    )
                    self.preprocess_thread.start()
                    print(f"🚀 启动异步预处理线程 - 图片大小: {image_size_mb:.1f}MB")
            
        except Exception as e:
            print(f"❌ 启动异步预处理失败: {e}")
    
    def _preprocess_worker(self):
        """预处理工作线程"""
        try:
            while True:
                with self.lock:
                    if not self.preprocess_queue:
                        self.preprocess_running = False
                        print("⏹️ 预处理队列为空，停止预处理线程")
                        break
                    
                    task = self.preprocess_queue.pop(0)
                
                image = task['image']
                qualities = task['qualities']
                formats = task['formats']
                
                print(f"⚙️ 开始预处理图片 ({image.size})")
                
                # 为每个尺寸、质量、格式组合生成预览
                for width, height in self.common_sizes:
                    for quality in qualities:
                        for format_type in formats:
                            try:
                                # 检查是否已有缓存
                                existing = self.get_cached_preview(
                                    image, width, height, quality, format_type
                                )
                                if existing:
                                    continue  # 已有缓存，跳过
                                
                                # 生成预览
                                preview = self._generate_preview_image(
                                    image, width, height, quality, format_type
                                )
                                
                                if preview:
                                    # 缓存预览
                                    self.cache_preview(
                                        image, preview, width, height, quality, format_type
                                    )
                                    
                                    # 避免过度占用CPU
                                    time.sleep(0.05)
                                
                            except Exception as e:
                                print(f"⚠️ 预处理单项失败: {e}")
                                continue
                
                print(f"✅ 完成预处理图片 ({image.size})")
                
        except Exception as e:
            print(f"❌ 预处理工作线程异常: {e}")
        finally:
            with self.lock:
                self.preprocess_running = False
    
    def _generate_preview_image(self, original: Image.Image, width: int, height: int,
                               quality: int, format_type: str) -> Optional[Image.Image]:
        """生成预览图片"""
        try:
            # 缩放图片
            preview = original.copy()
            
            # 保持宽高比缩放
            original_ratio = original.width / original.height
            target_ratio = width / height
            
            if original_ratio > target_ratio:
                # 原图更宽，以宽度为准
                new_width = width
                new_height = int(width / original_ratio)
            else:
                # 原图更高，以高度为准
                new_height = height
                new_width = int(height * original_ratio)
            
            preview = preview.resize((new_width, new_height), Image.Resampling.LANCZOS)
            
            # 根据格式处理
            if format_type.upper() == 'JPEG':
                if preview.mode in ('RGBA', 'LA', 'P'):
                    # 转换为RGB
                    if preview.mode == 'P':
                        preview = preview.convert('RGB')
                    else:
                        background = Image.new('RGB', preview.size, (255, 255, 255))
                        if preview.mode == 'RGBA':
                            background.paste(preview, mask=preview.split()[-1])
                        else:
                            background.paste(preview)
                        preview = background
            
            return preview
            
        except Exception as e:
            print(f"❌ 生成预览图片失败: {e}")
            return None
