#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
应用程序配置管理
Application Configuration Manager
"""

import os
import json
from typing import Dict, Any

class AppConfig:
    """应用程序配置管理器"""
    
    def __init__(self):
        """初始化配置"""
        self.config_file = os.path.join(os.path.expanduser("~"), ".imgclip_config.json")
        self.default_config = {
            "window": {
                "width": 1000,
                "height": 700,
                "min_width": 800,
                "min_height": 600,
                "resizable": True
            },
            "ui": {
                "theme": "light"  # light, dark
            },
            "appearance": {
                "mode": "dark",  # dark, light, system
                "theme": "blue"  # blue, green, dark-blue
            },
            "image": {
                "default_output_format": "png",
                "default_quality": 85,
                "max_preview_size": (800, 600),
                "supported_formats": ["png", "jpg", "jpeg", "gif", "webp", "bmp", "tiff"]
            },
            "paths": {
                "default_save_directory": os.path.join(os.path.expanduser("~"), "Pictures"),
                "temp_directory": os.path.join(os.getcwd(), "temp"),
                "log_directory": os.path.join(os.getcwd(), "logs"),
                "cache_directory": os.path.join(os.getcwd(), "temp")
            },
            "author": {
                "name": "GIFflow",
                "version": "1.0.0",
                "description": "免费图片编辑软件 - 请勿收费使用",
                "github": "https://github.com/your-username/imgclip",
                "license": "MIT License - 完全免费使用"
            }
        }
        
        self.config = self.load_config()
    
    def load_config(self) -> Dict[str, Any]:
        """加载配置文件"""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    # 合并默认配置和用户配置
                    return self._merge_config(self.default_config, config)
            else:
                return self.default_config.copy()
        except Exception:
            # 使用默认配置
            return self.default_config.copy()
    
    def save_config(self):
        """保存配置到文件"""
        try:
            os.makedirs(os.path.dirname(self.config_file), exist_ok=True)
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=2, ensure_ascii=False)
        except Exception:
            pass
    
    def _merge_config(self, default: Dict, user: Dict) -> Dict:
        """合并默认配置和用户配置"""
        result = default.copy()
        for key, value in user.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._merge_config(result[key], value)
            else:
                result[key] = value
        return result
    
    def get(self, key: str, default=None):
        """获取配置值"""
        keys = key.split('.')
        value = self.config
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        return value
    
    def set(self, key: str, value):
        """设置配置值"""
        keys = key.split('.')
        config = self.config
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        config[keys[-1]] = value
        self.save_config()
    
    def ensure_temp_directory(self):
        """确保临时目录存在"""
        temp_dir = self.get("paths.temp_directory")
        os.makedirs(temp_dir, exist_ok=True)
        return temp_dir
    
    def ensure_cache_directory(self):
        """确保缓存目录存在"""
        cache_dir = self.get("paths.cache_directory")
        os.makedirs(cache_dir, exist_ok=True)
        return cache_dir
