import tkinter as tk
import customtkinter as ctk
from tkinter import filedialog, messagebox
import os


class SettingsDialog:
    def __init__(self, parent, config):
        self.parent = parent
        self.config = config
        self.dialog = None
        self.create_dialog()

    def create_dialog(self):
        """创建设置对话框"""
        self.dialog = ctk.CTkToplevel(self.parent)
        self.dialog.title("⚙️ 设置")
        self.dialog.geometry("500x400")
        self.dialog.transient(self.parent)
        self.dialog.grab_set()
        
        # 居中显示
        self.dialog.geometry(f"+{self.parent.winfo_x() + 50}+{self.parent.winfo_y() + 50}")
        
        # 主容器
        main_frame = ctk.CTkScrollableFrame(self.dialog)
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        self.create_path_settings(main_frame)
        self.create_theme_settings(main_frame)
        self.create_buttons(self.dialog)
        
        # 阻止对话框关闭
        self.dialog.protocol("WM_DELETE_WINDOW", self.on_cancel)

    def create_path_settings(self, parent):
        """创建路径设置区域"""
        # 路径设置标题
        path_title = ctk.CTkLabel(
            parent, 
            text="📁 路径设置", 
            font=ctk.CTkFont(size=16, weight="bold")
        )
        path_title.pack(pady=(0, 10), anchor="w")
        
        # 缓存位置设置
        cache_frame = ctk.CTkFrame(parent)
        cache_frame.pack(fill="x", pady=(0, 10))
        
        cache_label = ctk.CTkLabel(cache_frame, text="缓存位置：")
        cache_label.pack(anchor="w", padx=10, pady=(10, 5))
        
        cache_path_frame = ctk.CTkFrame(cache_frame, fg_color="transparent")
        cache_path_frame.pack(fill="x", padx=10, pady=(0, 10))
        
        self.cache_path_var = tk.StringVar(
            value=self.config.get("paths.cache_directory", os.path.join(os.getcwd(), "temp"))
        )
        self.cache_entry = ctk.CTkEntry(
            cache_path_frame, 
            textvariable=self.cache_path_var,
            width=350
        )
        self.cache_entry.pack(side="left", fill="x", expand=True, padx=(0, 5))
        
        cache_browse_btn = ctk.CTkButton(
            cache_path_frame,
            text="浏览",
            width=60,
            command=self.browse_cache_path
        )
        cache_browse_btn.pack(side="right")
        
        # 日志位置设置
        log_frame = ctk.CTkFrame(parent)
        log_frame.pack(fill="x", pady=(0, 10))
        
        log_label = ctk.CTkLabel(log_frame, text="日志位置：")
        log_label.pack(anchor="w", padx=10, pady=(10, 5))
        
        log_path_frame = ctk.CTkFrame(log_frame, fg_color="transparent")
        log_path_frame.pack(fill="x", padx=10, pady=(0, 10))
        
        self.log_path_var = tk.StringVar(
            value=self.config.get("paths.log_directory", os.path.join(os.getcwd(), "logs"))
        )
        self.log_entry = ctk.CTkEntry(
            log_path_frame, 
            textvariable=self.log_path_var,
            width=350
        )
        self.log_entry.pack(side="left", fill="x", expand=True, padx=(0, 5))
        
        log_browse_btn = ctk.CTkButton(
            log_path_frame,
            text="浏览",
            width=60,
            command=self.browse_log_path
        )
        log_browse_btn.pack(side="right")

    def create_theme_settings(self, parent):
        """创建主题设置区域"""
        # 主题设置标题
        theme_title = ctk.CTkLabel(
            parent, 
            text="🎨 主题设置", 
            font=ctk.CTkFont(size=16, weight="bold")
        )
        theme_title.pack(pady=(20, 10), anchor="w")
        
        # 主题选择
        theme_frame = ctk.CTkFrame(parent)
        theme_frame.pack(fill="x", pady=(0, 10))
        
        theme_label = ctk.CTkLabel(theme_frame, text="界面主题：")
        theme_label.pack(anchor="w", padx=10, pady=(10, 5))
        
        self.theme_var = tk.StringVar(
            value=self.config.get("ui.theme", "light")
        )
        
        theme_radio_frame = ctk.CTkFrame(theme_frame, fg_color="transparent")
        theme_radio_frame.pack(fill="x", padx=10, pady=(0, 10))
        
        light_radio = ctk.CTkRadioButton(
            theme_radio_frame,
            text="浅色主题",
            variable=self.theme_var,
            value="light"
        )
        light_radio.pack(anchor="w", pady=2)
        
        dark_radio = ctk.CTkRadioButton(
            theme_radio_frame,
            text="深色主题",
            variable=self.theme_var,
            value="dark"
        )
        dark_radio.pack(anchor="w", pady=2)
        
        # 视觉优化设置
        visual_frame = ctk.CTkFrame(parent)
        visual_frame.pack(fill="x", pady=(10, 0))
        
        visual_label = ctk.CTkLabel(visual_frame, text="视觉效果：")
        visual_label.pack(anchor="w", padx=10, pady=(10, 5))
        
        visual_options_frame = ctk.CTkFrame(visual_frame, fg_color="transparent")
        visual_options_frame.pack(fill="x", padx=10, pady=(0, 10))
        
        # 视觉优化开关
        self.visual_effects_var = tk.BooleanVar(
            value=self.config.get("ui.visual_effects", True)
        )
        
        visual_effects_checkbox = ctk.CTkCheckBox(
            visual_options_frame,
            text="视觉优化",
            variable=self.visual_effects_var
        )
        visual_effects_checkbox.pack(anchor="w", pady=2)
        
        # 提示文本
        visual_hint = ctk.CTkLabel(
            visual_options_frame,
            text="启用窗口的美化功能，可能引起额外的性能开销",
            font=ctk.CTkFont(size=11),
            text_color=("gray50", "gray60")
        )
        visual_hint.pack(anchor="w", padx=(20, 0), pady=(2, 0))

    def create_buttons(self, parent):
        """创建按钮区域"""
        button_frame = ctk.CTkFrame(parent, fg_color="transparent")
        button_frame.pack(side="bottom", fill="x", padx=20, pady=(0, 20))
        
        # 取消按钮
        cancel_btn = ctk.CTkButton(
            button_frame,
            text="取消",
            width=100,
            command=self.on_cancel,
            fg_color="gray"
        )
        cancel_btn.pack(side="right", padx=(10, 0))
        
        # 确定按钮
        ok_btn = ctk.CTkButton(
            button_frame,
            text="确定",
            width=100,
            command=self.on_ok
        )
        ok_btn.pack(side="right")
        
        # 恢复默认按钮
        reset_btn = ctk.CTkButton(
            button_frame,
            text="恢复默认",
            width=100,
            command=self.on_reset,
            fg_color="orange"
        )
        reset_btn.pack(side="left")

    def browse_cache_path(self):
        """浏览缓存路径"""
        folder = filedialog.askdirectory(
            title="选择缓存目录",
            initialdir=self.cache_path_var.get()
        )
        if folder:
            self.cache_path_var.set(folder)

    def browse_log_path(self):
        """浏览日志路径"""
        folder = filedialog.askdirectory(
            title="选择日志目录",
            initialdir=self.log_path_var.get()
        )
        if folder:
            self.log_path_var.set(folder)

    def on_reset(self):
        """恢复默认设置"""
        if messagebox.askyesno("确认", "是否恢复所有设置为默认值？", parent=self.dialog):
            self.cache_path_var.set(os.path.join(os.getcwd(), "temp"))
            self.log_path_var.set(os.path.join(os.getcwd(), "logs"))
            self.theme_var.set("light")
            self.visual_effects_var.set(True)  # 默认启用视觉效果

    def on_ok(self):
        """确认设置"""
        try:
            # 验证路径
            cache_path = self.cache_path_var.get().strip()
            log_path = self.log_path_var.get().strip()
            
            if not cache_path or not log_path:
                messagebox.showerror("错误", "路径不能为空", parent=self.dialog)
                return
            
            # 尝试创建目录
            try:
                os.makedirs(cache_path, exist_ok=True)
                os.makedirs(log_path, exist_ok=True)
            except Exception as e:
                messagebox.showerror("错误", f"无法创建目录：\n{e}", parent=self.dialog)
                return
            
            # 保存设置
            self.config.set("paths.cache_directory", cache_path)
            self.config.set("paths.log_directory", log_path)
            self.config.set("ui.theme", self.theme_var.get())
            self.config.set("ui.visual_effects", self.visual_effects_var.get())
            
            # 应用主题
            ctk.set_appearance_mode(self.theme_var.get())
            
            messagebox.showinfo(
                "成功", 
                "设置已保存！\n\n某些更改需要重启程序才能完全生效。", 
                parent=self.dialog
            )
            
            self.dialog.destroy()
            
        except Exception as e:
            messagebox.showerror("错误", f"保存设置失败：\n{e}", parent=self.dialog)

    def on_cancel(self):
        """取消设置"""
        self.dialog.destroy()

    def show(self):
        """显示对话框"""
        if self.dialog:
            self.dialog.focus()
            self.dialog.wait_window()
