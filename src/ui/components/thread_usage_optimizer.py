"""
线程使用优化器
减少不必要的线程创建，统一管理动画和定时任务
"""

import threading
import time
import queue
from concurrent.futures import ThreadPoolExecutor
from typing import Optional, Callable, Any, Dict

class ThreadUsageOptimizer:
    """线程使用优化器"""
    
    def __init__(self, max_workers: int = 8):
        self.max_workers = max_workers
        self.thread_pool = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="Optimized")
        self.animation_timers: Dict[str, Any] = {}
        self.active_animations = set()
        self._shutdown = False
        
        # 启动单一动画管理线程
        self.animation_manager_thread = threading.Thread(
            target=self._animation_manager_loop,
            daemon=True,
            name="AnimationManager"
        )
        self.animation_manager_thread.start()
        
    def submit_task(self, func: Callable, *args, **kwargs):
        """提交任务到线程池"""
        if self._shutdown:
            return None
        return self.thread_pool.submit(func, *args, **kwargs)
    
    def start_animation(self, animation_id: str, update_func: Callable, interval: float = 0.05):
        """启动动画（使用单一管理线程）"""
        if animation_id in self.active_animations:
            return  # 已经在运行
            
        self.active_animations.add(animation_id)
        self.animation_timers[animation_id] = {
            'func': update_func,
            'interval': interval,
            'last_update': time.time(),
            'active': True
        }
    
    def stop_animation(self, animation_id: str):
        """停止指定动画"""
        self.active_animations.discard(animation_id)
        if animation_id in self.animation_timers:
            self.animation_timers[animation_id]['active'] = False
            del self.animation_timers[animation_id]
    
    def _animation_manager_loop(self):
        """动画管理主循环（单线程管理所有动画）"""
        while not self._shutdown:
            current_time = time.time()
            
            # 处理所有活跃动画
            for animation_id in list(self.active_animations):
                if animation_id not in self.animation_timers:
                    self.active_animations.discard(animation_id)
                    continue
                    
                timer_info = self.animation_timers[animation_id]
                
                if not timer_info['active']:
                    self.active_animations.discard(animation_id)
                    continue
                
                # 检查是否需要更新
                if current_time - timer_info['last_update'] >= timer_info['interval']:
                    try:
                        # 在线程池中执行更新函数
                        self.thread_pool.submit(timer_info['func'])
                        timer_info['last_update'] = current_time
                    except Exception as e:
                        print(f"动画更新错误 {animation_id}: {e}")
                        self.stop_animation(animation_id)
            
            # 短暂休眠，避免CPU占用过高
            time.sleep(0.01)  # 10ms精度
    
    def get_thread_count(self):
        """获取当前线程数统计"""
        all_threads = threading.enumerate()
        return {
            'total': len(all_threads),
            'optimized_pool': len([t for t in all_threads if 'Optimized' in t.name]),
            'animation_manager': len([t for t in all_threads if 'AnimationManager' in t.name]),
            'other': len([t for t in all_threads if 'Optimized' not in t.name and 'AnimationManager' not in t.name])
        }
    
    def force_cleanup(self):
        """强制清理所有动画和任务"""
        print("🧹 强制清理线程优化器...")
        
        # 停止所有动画
        for animation_id in list(self.active_animations):
            self.stop_animation(animation_id)
        
        # 等待动画清理完成
        time.sleep(0.1)
        
        print(f"清理完成，剩余活跃动画: {len(self.active_animations)}")
    
    def shutdown(self):
        """关闭优化器"""
        self._shutdown = True
        self.force_cleanup()
        self.thread_pool.shutdown(wait=True)

# 全局实例
_thread_optimizer: Optional[ThreadUsageOptimizer] = None

def get_thread_optimizer() -> ThreadUsageOptimizer:
    """获取线程优化器单例"""
    global _thread_optimizer
    if _thread_optimizer is None:
        _thread_optimizer = ThreadUsageOptimizer()
    return _thread_optimizer

def cleanup_thread_optimizer():
    """清理线程优化器"""
    global _thread_optimizer
    if _thread_optimizer:
        _thread_optimizer.shutdown()
        _thread_optimizer = None

# 便捷函数
def submit_task(func: Callable, *args, **kwargs):
    """提交任务到优化的线程池"""
    return get_thread_optimizer().submit_task(func, *args, **kwargs)

def start_animation(animation_id: str, update_func: Callable, interval: float = 0.05):
    """启动优化的动画"""
    return get_thread_optimizer().start_animation(animation_id, update_func, interval)

def stop_animation(animation_id: str):
    """停止优化的动画"""
    return get_thread_optimizer().stop_animation(animation_id)
