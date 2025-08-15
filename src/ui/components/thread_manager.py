#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
线程池管理器 - 优化线程使用，减少线程数量
Thread Pool Manager - Optimize thread usage and reduce thread count
"""

import threading
import queue
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Callable, Any, Optional, Dict
import weakref

class OptimizedThreadManager:
    """优化的线程管理器"""
    
    def __init__(self, max_workers: int = 8):
        # 使用线程池替代频繁创建线程
        self.executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="GIFflow")
        
        # UI更新队列（主线程处理）
        self.ui_queue = queue.Queue(maxsize=50)
        
        # 图像处理队列
        self.image_queue = queue.Queue(maxsize=20)
        
        # 动画任务队列
        self.animation_queue = queue.Queue(maxsize=30)
        
        # 任务计数器
        self.active_tasks = 0
        self.completed_tasks = 0
        
        # 启动队列处理器
        self._start_queue_processors()
        
        # print(f"🧵 线程池管理器启动 - 最大线程数: {max_workers}")  # 移除输出
    
    def _start_queue_processors(self):
        """启动队列处理器"""
        # UI更新处理器（单线程）
        def ui_processor():
            while True:
                try:
                    task, args, kwargs = self.ui_queue.get(timeout=1.0)
                    if task is None:  # 停止信号
                        break
                    task(*args, **kwargs)
                    self.ui_queue.task_done()
                except queue.Empty:
                    continue
                except Exception as e:
                    print(f"UI任务执行失败: {e}")
        
        # 启动UI处理线程
        ui_thread = threading.Thread(target=ui_processor, daemon=True, name="UI-Processor")
        ui_thread.start()
    
    def submit_ui_task(self, task: Callable, *args, **kwargs):
        """提交UI更新任务"""
        try:
            self.ui_queue.put((task, args, kwargs), block=False)
        except queue.Full:
            # UI队列满时，跳过非关键更新
            pass
    
    def submit_background_task(self, task: Callable, *args, **kwargs):
        """提交后台任务到线程池"""
        future = self.executor.submit(task, *args, **kwargs)
        self.active_tasks += 1
        
        def task_done(fut):
            self.active_tasks -= 1
            self.completed_tasks += 1
            if fut.exception():
                print(f"后台任务失败: {fut.exception()}")
        
        future.add_done_callback(task_done)
        return future
    
    def submit_image_task(self, task: Callable, *args, **kwargs):
        """提交图像处理任务"""
        return self.submit_background_task(task, *args, **kwargs)
    
    def batch_submit(self, tasks: list, max_concurrent: int = 4):
        """批量提交任务，限制并发数"""
        futures = []
        semaphore = threading.Semaphore(max_concurrent)
        
        def wrapped_task(original_task, *args, **kwargs):
            try:
                semaphore.acquire()
                return original_task(*args, **kwargs)
            finally:
                semaphore.release()
        
        for task, args, kwargs in tasks:
            future = self.executor.submit(wrapped_task, task, *args, **kwargs)
            futures.append(future)
        
        return futures
    
    def get_stats(self):
        """获取线程池统计信息"""
        return {
            'max_workers': self.executor._max_workers,
            'active_tasks': self.active_tasks,
            'completed_tasks': self.completed_tasks,
            'ui_queue_size': self.ui_queue.qsize(),
            'thread_count': threading.active_count()
        }
    
    def shutdown(self, wait: bool = True):
        """关闭线程池"""
        # 停止UI处理器
        self.ui_queue.put((None, (), {}))
        
        # 关闭线程池
        self.executor.shutdown(wait=wait)
        
        # print("🛑 线程池管理器已关闭")  # 移除输出


class AnimationOptimizer:
    """动画优化器 - 减少动画相关的线程"""
    
    def __init__(self, thread_manager: OptimizedThreadManager):
        self.thread_manager = thread_manager
        self.active_animations: Dict[str, Any] = {}
        self.animation_lock = threading.Lock()
    
    def create_optimized_animation(self, 
                                  animation_id: str,
                                  update_callback: Callable,
                                  interval: float = 0.05,
                                  max_duration: Optional[float] = None):
        """创建优化的动画"""
        
        with self.animation_lock:
            # 停止现有同名动画
            if animation_id in self.active_animations:
                self.active_animations[animation_id]['active'] = False
            
            # 创建新动画状态
            animation_state = {
                'active': True,
                'start_time': time.time(),
                'last_update': 0,
                'frame_count': 0
            }
            self.active_animations[animation_id] = animation_state
        
        def animation_loop():
            """优化的动画循环"""
            while animation_state['active']:
                current_time = time.time()
                
                # 限制帧率
                if current_time - animation_state['last_update'] >= interval:
                    # 提交UI更新任务
                    self.thread_manager.submit_ui_task(
                        update_callback, 
                        animation_state['frame_count']
                    )
                    
                    animation_state['last_update'] = current_time
                    animation_state['frame_count'] += 1
                    
                    # 检查最大持续时间
                    if max_duration and (current_time - animation_state['start_time']) > max_duration:
                        break
                
                # 智能休眠
                time.sleep(interval * 0.5)
            
            # 清理动画状态
            with self.animation_lock:
                if animation_id in self.active_animations:
                    del self.active_animations[animation_id]
        
        # 使用线程池执行动画
        self.thread_manager.submit_background_task(animation_loop)
    
    def stop_animation(self, animation_id: str):
        """停止指定动画"""
        with self.animation_lock:
            if animation_id in self.active_animations:
                self.active_animations[animation_id]['active'] = False
    
    def stop_all_animations(self):
        """停止所有动画"""
        with self.animation_lock:
            for animation_state in self.active_animations.values():
                animation_state['active'] = False
            self.active_animations.clear()


# 全局线程管理器
_thread_manager = None
_animation_optimizer = None

def get_thread_manager() -> OptimizedThreadManager:
    """获取全局线程管理器"""
    global _thread_manager
    if _thread_manager is None:
        # 根据CPU核心数设置合理的线程数
        import os
        max_workers = min(8, os.cpu_count() or 4)
        _thread_manager = OptimizedThreadManager(max_workers=max_workers)
    return _thread_manager

def get_animation_optimizer() -> AnimationOptimizer:
    """获取动画优化器"""
    global _animation_optimizer
    if _animation_optimizer is None:
        _animation_optimizer = AnimationOptimizer(get_thread_manager())
    return _animation_optimizer

def optimize_existing_threads():
    """优化现有的线程使用"""
    thread_count_before = threading.active_count()
    
    # 获取当前所有线程
    current_threads = threading.enumerate()
    
    # print(f"🔍 当前线程数: {thread_count_before}")  # 移除输出
    # print("📋 线程列表:")  # 移除输出
    
    thread_types = {}
    for thread in current_threads:
        thread_type = thread.name.split('-')[0] if '-' in thread.name else thread.name
        thread_types[thread_type] = thread_types.get(thread_type, 0) + 1
    
    for thread_type, count in sorted(thread_types.items()):
        # print(f"   {thread_type}: {count}个")  # 移除输出
        pass
    
    return thread_types
