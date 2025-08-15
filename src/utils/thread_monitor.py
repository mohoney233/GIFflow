"""
线程监控工具
用于实时追踪程序中的线程数量和状态
"""

import threading
import time
from datetime import datetime

class ThreadMonitor:
    """线程监控器"""
    
    def __init__(self):
        self.monitoring = False
        self.monitor_thread = None
        self.last_count = 0
        
    def start_monitoring(self, interval=2.0):
        """开始监控线程"""
        if self.monitoring:
            return
            
        self.monitoring = True
        self.monitor_thread = threading.Thread(target=self._monitor_loop, args=(interval,), daemon=True)
        self.monitor_thread.start()
        print(f"📊 [线程监控] 开始监控，间隔: {interval}秒")
        
    def stop_monitoring(self):
        """停止监控线程"""
        self.monitoring = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=1.0)
        print("📊 [线程监控] 停止监控")
        
    def _monitor_loop(self, interval):
        """监控循环"""
        while self.monitoring:
            try:
                current_count = threading.active_count()
                
                # 只在线程数量变化时打印
                if current_count != self.last_count:
                    timestamp = datetime.now().strftime("%H:%M:%S")
                    threads = threading.enumerate()
                    
                    print(f"📊 [{timestamp}] 线程数变化: {self.last_count} -> {current_count}")
                    
                    # 打印线程详情
                    main_threads = [t for t in threads if not t.daemon]
                    daemon_threads = [t for t in threads if t.daemon]
                    
                    if main_threads:
                        print(f"   主线程({len(main_threads)}): {[t.name for t in main_threads]}")
                    if daemon_threads:
                        print(f"   守护线程({len(daemon_threads)}): {[t.name for t in daemon_threads[:5]]}{'...' if len(daemon_threads) > 5 else ''}")
                    
                    self.last_count = current_count
                
                time.sleep(interval)
                
            except Exception as e:
                print(f"线程监控错误: {e}")
                time.sleep(interval)
    
    def print_current_status(self):
        """打印当前线程状态"""
        threads = threading.enumerate()
        count = len(threads)
        
        timestamp = datetime.now().strftime("%H:%M:%S")
        print(f"\n📊 [{timestamp}] 当前线程状态:")
        print(f"   总数: {count}")
        
        main_threads = [t for t in threads if not t.daemon]
        daemon_threads = [t for t in threads if t.daemon]
        
        if main_threads:
            print(f"   主线程({len(main_threads)}):")
            for t in main_threads:
                print(f"     - {t.name} ({'alive' if t.is_alive() else 'dead'})")
        
        if daemon_threads:
            print(f"   守护线程({len(daemon_threads)}):")
            for t in daemon_threads[:8]:  # 只显示前8个
                print(f"     - {t.name} ({'alive' if t.is_alive() else 'dead'})")
            if len(daemon_threads) > 8:
                print(f"     ... 还有{len(daemon_threads) - 8}个守护线程")
        print()

# 全局监控器实例
_global_monitor = None

def get_thread_monitor():
    """获取全局线程监控器"""
    global _global_monitor
    if _global_monitor is None:
        _global_monitor = ThreadMonitor()
    return _global_monitor

def start_thread_monitoring(interval=2.0):
    """开始线程监控"""
    monitor = get_thread_monitor()
    monitor.start_monitoring(interval)

def stop_thread_monitoring():
    """停止线程监控"""
    monitor = get_thread_monitor()
    monitor.stop_monitoring()

def print_thread_status():
    """打印当前线程状态"""
    monitor = get_thread_monitor()
    monitor.print_current_status()
