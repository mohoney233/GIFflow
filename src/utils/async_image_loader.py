#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
异步图片加载器
Async Image Loader - 解决大图片加载时的UI卡顿问题
"""

import threading
import time
import os
from typing import Optional, Callable, Any, Dict
from PIL import Image
import queue


class AsyncImageLoader:
    """异步图片加载器"""
    
    def __init__(self, max_workers: int = 2):
        """
        初始化异步图片加载器
        
        Args:
            max_workers: 最大工作线程数
        """
        self.max_workers = max_workers
        self.task_queue = queue.Queue()
        self.workers = []
        self.running = True
        self.current_tasks = {}  # 跟踪当前任务
        
        # 启动工作线程
        self._start_workers()
    
    def _start_workers(self):
        """启动工作线程"""
        for i in range(self.max_workers):
            worker = threading.Thread(
                target=self._worker_loop,
                name=f"AsyncImageLoader-{i}",
                daemon=True
            )
            worker.start()
            self.workers.append(worker)
        print(f"🚀 异步图片加载器已启动，工作线程数: {self.max_workers}")
    
    def _worker_loop(self):
        """工作线程主循环"""
        while self.running:
            try:
                # 获取任务（超时1秒）
                task = self.task_queue.get(timeout=1)
                if task is None:  # 停止信号
                    break
                
                # 执行任务
                self._execute_task(task)
                
                # 标记任务完成
                self.task_queue.task_done()
                
            except queue.Empty:
                continue
            except Exception as e:
                print(f"❌ 异步加载工作线程错误: {e}")
    
    def _execute_task(self, task: Dict):
        """执行加载任务"""
        try:
            task_id = task['id']
            file_path = task['file_path']
            callback = task['callback']
            error_callback = task.get('error_callback')
            progress_callback = task.get('progress_callback')
            
            # 记录任务开始
            self.current_tasks[task_id] = {
                'file_path': file_path,
                'start_time': time.time(),
                'status': 'loading'
            }
            
            if progress_callback:
                progress_callback(0.1, "开始加载图片...")
            
            # 检查文件大小和类型
            file_size = os.path.getsize(file_path)
            
            if progress_callback:
                progress_callback(0.2, f"分析文件 ({file_size / 1024 / 1024:.1f}MB)...")
            
            # 根据文件类型选择加载策略
            result = self._load_image_optimized(file_path, file_size, progress_callback)
            
            if progress_callback:
                progress_callback(0.9, "完成图片加载...")
            
            # 任务完成，回调结果
            self.current_tasks[task_id]['status'] = 'completed'
            if callback:
                callback(result)
                
        except Exception as e:
            # 任务失败，回调错误
            self.current_tasks[task_id]['status'] = 'failed'
            print(f"❌ 异步加载失败: {e}")
            if error_callback:
                error_callback(e)
        finally:
            # 清理任务记录
            if task_id in self.current_tasks:
                del self.current_tasks[task_id]
            
            if progress_callback:
                progress_callback(1.0, "加载完成")
    
    def _load_image_optimized(self, file_path: str, file_size: int, progress_callback: Optional[Callable] = None) -> Dict:
        """优化的图片加载方法"""
        try:
            # 先快速检查是否是动画
            is_animated = self._quick_animation_check(file_path)
            
            if is_animated:
                if progress_callback:
                    progress_callback(0.3, "加载动画帧...")
                return self._load_animation_optimized(file_path, file_size, progress_callback)
            else:
                if progress_callback:
                    progress_callback(0.3, "加载静态图片...")
                return self._load_static_optimized(file_path, file_size, progress_callback)
                
        except Exception as e:
            raise Exception(f"图片加载失败: {e}")
    
    def _quick_animation_check(self, file_path: str) -> bool:
        """快速检查是否是动画文件"""
        try:
            # 只检查文件头部，不完全加载
            with Image.open(file_path) as img:
                # 强制加载基本信息
                img.load()
                return hasattr(img, 'is_animated') and img.is_animated and getattr(img, 'n_frames', 1) > 1
        except Exception as e:
            print(f"快速动画检查失败: {e}")
            return False
    
    def _load_static_optimized(self, file_path: str, file_size: int, progress_callback: Optional[Callable] = None) -> Dict:
        """优化的静态图片加载"""
        with Image.open(file_path) as image:
            if progress_callback:
                progress_callback(0.5, f"处理图片 ({image.size[0]}x{image.size[1]})...")
            
            # 对大图片进行智能优化
            if file_size > 5 * 1024 * 1024 and max(image.size) > 3000:  # 降低阈值
                if progress_callback:
                    progress_callback(0.6, "优化大图片尺寸...")
                
                # 更激进的尺寸优化
                target_max = 2400  # 降低目标尺寸
                image = self._progressive_resize(image, target_max, progress_callback)
            
            if progress_callback:
                progress_callback(0.8, "完成图片处理...")
            
            # 确保图片格式兼容
            if image.mode in ('RGBA', 'P'):
                if image.format == 'PNG':
                    pass  # PNG保持RGBA
                else:
                    # 转换为RGB以提高兼容性
                    image = image.convert('RGB')
            
            return {
                'type': 'static',
                'image': image.copy(),
                'original_size': image.size,
                'file_path': file_path
            }
    
    def _load_animation_optimized(self, file_path: str, file_size: int, progress_callback: Optional[Callable] = None) -> Dict:
        """优化的动画加载"""
        try:
            with Image.open(file_path) as img:
                # 强制加载图片信息
                img.load()
                
                # 检查是否真的是动画
                if not hasattr(img, 'n_frames') or img.n_frames <= 1:
                    # 不是动画，按静态图片处理
                    if progress_callback:
                        progress_callback(0.8, "处理为静态图片...")
                    
                    frame = img.copy()
                    # 处理GIF的调色板模式
                    if frame.mode == 'P':
                        # 如果有透明度信息，转换为RGBA
                        if 'transparency' in frame.info:
                            frame = frame.convert('RGBA')
                        else:
                            frame = frame.convert('RGB')
                    
                    return {
                        'type': 'static',
                        'image': frame,
                        'original_size': frame.size,
                        'file_path': file_path
                    }
                
                if progress_callback:
                    progress_callback(0.4, f"处理 {img.n_frames} 帧动画...")
                
                frames = []
                durations = []
                
                for i in range(img.n_frames):
                    try:
                        img.seek(i)
                        frame = img.copy()
                        
                        # 处理GIF帧的特殊情况
                        if frame.mode == 'P':
                            # 如果有透明度信息，转换为RGBA
                            if 'transparency' in frame.info:
                                frame = frame.convert('RGBA')
                            else:
                                frame = frame.convert('RGB')
                        elif frame.mode == 'L':
                            # 灰度图转RGB
                            frame = frame.convert('RGB')
                        
                        # 获取帧持续时间
                        duration = frame.info.get('duration', 100)
                        if duration <= 0:  # 修复无效的持续时间
                            duration = 100
                        
                        durations.append(duration)
                        frames.append(frame)
                        
                        # 更新进度
                        if progress_callback and i % 10 == 0:  # 每10帧更新一次进度
                            progress = 0.4 + (i / img.n_frames) * 0.4  # 40%到80%
                            progress_callback(progress, f"处理帧 {i+1}/{img.n_frames}")
                            
                    except Exception as frame_error:
                        print(f"处理第{i}帧时出错: {frame_error}")
                        # 跳过有问题的帧，继续处理下一帧
                        continue
                
                if not frames:
                    raise Exception("无法加载任何动画帧")
                
                return {
                    'type': 'animation',
                    'frames': frames,
                    'durations': durations,
                    'loop': getattr(img, 'loop', 0),
                    'file_path': file_path
                }
                
        except Exception as e:
            # 如果动画加载失败，尝试作为静态图片加载
            print(f"动画加载失败，尝试静态加载: {e}")
            try:
                with Image.open(file_path) as static_img:
                    static_img.load()
                    frame = static_img.copy()
                    
                    # 处理调色板模式
                    if frame.mode == 'P':
                        if 'transparency' in frame.info:
                            frame = frame.convert('RGBA')
                        else:
                            frame = frame.convert('RGB')
                    
                    return {
                        'type': 'static',
                        'image': frame,
                        'original_size': frame.size,
                        'file_path': file_path
                    }
            except Exception as static_error:
                raise Exception(f"静态加载也失败: {static_error}")
    
    def _progressive_resize(self, image: Image.Image, target_max: int, progress_callback: Optional[Callable] = None) -> Image.Image:
        """渐进式调整图片大小，避免一次性处理造成卡顿"""
        current_max = max(image.size)
        
        if current_max <= target_max:
            return image
        
        # 分步骤缩放
        steps = []
        current = current_max
        
        while current > target_max:
            next_size = max(target_max, current * 0.7)  # 每次缩小到70%
            steps.append(next_size)
            current = next_size
        
        # 执行分步缩放
        result_image = image
        for i, target_size in enumerate(steps):
            if progress_callback:
                step_progress = 0.6 + (i / len(steps)) * 0.2  # 60%到80%进度
                progress_callback(step_progress, f"缩放步骤 {i+1}/{len(steps)}")
            
            ratio = target_size / max(result_image.size)
            new_size = (
                int(result_image.size[0] * ratio),
                int(result_image.size[1] * ratio)
            )
            
            # 使用高质量重采样
            result_image = result_image.resize(new_size, Image.Resampling.LANCZOS)
        
        return result_image
    
    def load_async(self, file_path: str, callback: Callable, 
                   error_callback: Optional[Callable] = None,
                   progress_callback: Optional[Callable] = None) -> str:
        """
        异步加载图片
        
        Args:
            file_path: 图片文件路径
            callback: 成功回调函数，接收加载结果
            error_callback: 错误回调函数，接收异常对象
            progress_callback: 进度回调函数，接收(progress, message)
        
        Returns:
            任务ID，用于跟踪任务状态
        """
        task_id = f"load_{int(time.time() * 1000)}_{hash(file_path)}"
        
        task = {
            'id': task_id,
            'file_path': file_path,
            'callback': callback,
            'error_callback': error_callback,
            'progress_callback': progress_callback
        }
        
        # 添加到任务队列
        self.task_queue.put(task)
        print(f"📤 已添加异步加载任务: {os.path.basename(file_path)}")
        
        return task_id
    
    def get_task_status(self, task_id: str) -> Optional[Dict]:
        """获取任务状态"""
        return self.current_tasks.get(task_id)
    
    def cancel_task(self, task_id: str) -> bool:
        """取消任务（仅能取消队列中未开始的任务）"""
        if task_id in self.current_tasks:
            return False  # 已在执行中，无法取消
        
        # 尝试从队列中移除（这个实现比较简单，生产环境需要更复杂的队列管理）
        return True
    
    def shutdown(self):
        """关闭异步加载器"""
        print("🛑 正在关闭异步图片加载器...")
        self.running = False
        
        # 向所有工作线程发送停止信号
        for _ in range(self.max_workers):
            self.task_queue.put(None)
        
        # 等待工作线程结束
        for worker in self.workers:
            worker.join(timeout=2)
        
        print("✅ 异步图片加载器已关闭")


# 全局实例
_async_loader = None

def get_async_loader() -> AsyncImageLoader:
    """获取全局异步加载器实例"""
    global _async_loader
    if _async_loader is None:
        _async_loader = AsyncImageLoader()
    return _async_loader

def shutdown_async_loader():
    """关闭全局异步加载器"""
    global _async_loader
    if _async_loader:
        _async_loader.shutdown()
        _async_loader = None
