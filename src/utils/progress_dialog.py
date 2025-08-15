"""
进度显示工具
用于显示长时间操作的进度
"""

import customtkinter as ctk
import threading
import time

class ProgressWindow:
    """进度显示窗口"""
    
    def __init__(self, parent, title="处理中...", message="请稍候..."):
        self.parent = parent
        self.window = None
        self.progress_bar = None
        self.message_label = None
        self.cancelled = False
        self.title = title
        self.message = message
        
    def show(self):
        """显示进度窗口"""
        if self.window:
            return
            
        self.window = ctk.CTkToplevel(self.parent)
        self.window.title(self.title)
        self.window.geometry("400x150")
        self.window.resizable(False, False)
        
        # 居中显示
        self.window.transient(self.parent)
        self.window.grab_set()
        
        # 消息标签
        self.message_label = ctk.CTkLabel(
            self.window,
            text=self.message,
            font=ctk.CTkFont(size=14)
        )
        self.message_label.pack(pady=20)
        
        # 进度条
        self.progress_bar = ctk.CTkProgressBar(self.window)
        self.progress_bar.pack(pady=10, padx=20, fill="x")
        self.progress_bar.set(0)
        
        # 取消按钮
        cancel_btn = ctk.CTkButton(
            self.window,
            text="取消",
            command=self.cancel,
            width=100
        )
        cancel_btn.pack(pady=10)
        
        # 防止窗口关闭
        self.window.protocol("WM_DELETE_WINDOW", self.cancel)
        
        self.window.update()
        
    def update_progress(self, value, message=None):
        """更新进度"""
        if self.window and not self.cancelled:
            self.progress_bar.set(value)
            if message and self.message_label:
                self.message_label.configure(text=message)
            self.window.update()
            
    def update_message(self, message):
        """更新消息"""
        if self.window and not self.cancelled and self.message_label:
            self.message_label.configure(text=message)
            self.window.update()
            
    def cancel(self):
        """取消操作"""
        self.cancelled = True
        self.close()
        
    def close(self):
        """关闭窗口"""
        if self.window:
            self.window.grab_release()
            self.window.destroy()
            self.window = None
            
    def is_cancelled(self):
        """检查是否被取消"""
        return self.cancelled

class BackgroundTask:
    """后台任务执行器"""
    
    def __init__(self, parent, task_func, callback=None, error_callback=None):
        self.parent = parent
        self.task_func = task_func
        self.callback = callback
        self.error_callback = error_callback
        self.progress_window = None
        self.result = None
        self.error = None
        
    def run_with_progress(self, title="处理中...", message="请稍候..."):
        """运行任务并显示进度"""
        self.progress_window = ProgressWindow(self.parent, title, message)
        self.progress_window.show()
        
        # 在后台线程中执行任务
        thread = threading.Thread(target=self._execute_task, daemon=True)
        thread.start()
        
        # 返回进度窗口以便外部控制
        return self.progress_window
        
    def _execute_task(self):
        """执行任务"""
        try:
            # 执行任务，传入进度回调
            self.result = self.task_func(self._progress_callback)
            
            # 在主线程中执行回调
            if not self.progress_window.is_cancelled():
                self.parent.after(0, self._on_success)
            
        except Exception as e:
            self.error = e
            # 在主线程中执行错误回调
            if not self.progress_window.is_cancelled():
                self.parent.after(0, self._on_error)
        
        finally:
            # 关闭进度窗口
            if self.progress_window:
                self.parent.after(0, self.progress_window.close)
    
    def _progress_callback(self, value, message=None):
        """进度回调"""
        if self.progress_window and not self.progress_window.is_cancelled():
            self.parent.after(0, lambda: self.progress_window.update_progress(value, message))
            return not self.progress_window.is_cancelled()
        return False
        
    def _on_success(self):
        """成功回调"""
        if self.callback:
            self.callback(self.result)
            
    def _on_error(self):
        """错误回调"""
        if self.error_callback:
            self.error_callback(self.error)

def run_with_progress(parent, task_func, title="处理中...", message="请稍候...", 
                     callback=None, error_callback=None):
    """便捷函数：运行带进度显示的任务"""
    task = BackgroundTask(parent, task_func, callback, error_callback)
    return task.run_with_progress(title, message)
