# GIFflow

<div align="center">
  <img src="ico_image.png" alt="GIFflow" width="128" height="128">
  
  **🎬 专业的动图处理工具 & 表情包制作神器**
  
  ![Version](https://img.shields.io/badge/version-1.0.0-blue.svg)
  ![Python](https://img.shields.io/badge/python-3.9+-green.svg)
  ![License](https://img.shields.io/badge/license-MIT-brightgreen.svg)
  ![Platform](https://img.shields.io/badge/platform-Windows-lightgrey.svg)
</div>

## 📖 简介

GIFflow 是一款功能强大的动图处理工具，专为表情包制作和图片处理而设计。它提供了直观的图形界面，支持多种图片格式的转换、压缩和编辑，让您轻松创建和处理各种动图内容。

## ✨ 核心功能

### 🖼️ 图片预览与管理
- **实时预览**: 支持多种格式图片的实时预览显示
- **批量处理**: 一次性处理多个图片文件
- **格式支持**: PNG、JPG、JPEG、GIF、WEBP、BMP等主流格式

### ✂️ 剪切板集成
- **一键复制**: 处理结果直接复制到系统剪切板
- **快速粘贴**: 从剪切板直接获取图片进行处理
- **无缝工作流**: 与其他应用程序完美配合

### 🔄 格式转换
- **多格式互转**: 支持各种图片格式之间的相互转换
- **动图处理**: 专业的GIF动图转换和处理功能
- **质量控制**: 可调节转换质量和文件大小

### 🗜️ 智能压缩
- **无损压缩**: 在保持画质的前提下减小文件体积
- **有损压缩**: 可调节压缩比例，平衡质量与大小
- **批量压缩**: 同时处理多个文件的压缩任务

### 🎭 表情包制作
- **动图优化**: 专门针对表情包使用场景的优化
- **尺寸调整**: 快速调整到常用的表情包尺寸
- **格式适配**: 自动适配微信等各种社交平台的格式要求

## 🚀 快速开始

### 系统要求
- **操作系统**: Windows 10/11
- **内存**: 建议 4GB 以上
- **存储空间**: 至少 100MB 可用空间

### 安装方式

#### 方式一：直接使用（推荐）
1. 下载最新版本的 `GIFflow.exe`
2. 双击运行即可，无需安装

#### 方式二：从源码运行
```bash
# 克隆项目
git clone https://github.com/mohoney233/GIFflow.git
cd GIFflow

# 安装依赖
pip install -r requirements.txt

# 运行程序
python main.py
```

## 🎯 使用指南

### 基础操作

1. **打开图片**
   - 点击"选择文件"按钮选择图片
   - 或可以复制图片到剪切板里，再粘贴到程序中
   - 对于网页里的动态WEBP图，可以复制图片链接到程序中，再导出为GIF图

2. **预览图片**
   - 程序会自动在预览区域显示所选图片
   - 支持缩放和查看图片详细信息

3. **处理图片**
   - 选择需要的处理操作（转换、压缩等）
   - 设置相关参数
   - 点击"开始处理"

4. **保存结果**
   - 处理完成后可选择保存位置
   - 或直接复制到剪切板使用

### 高级功能

#### 批量处理
- 支持同时选择多个文件进行批量处理
- 可设置统一的输出格式和质量参数
- 自动保存到指定文件夹

#### 动图优化
- 针对GIF动图提供专门的优化选项
- 可调整帧率、颜色数量等参数
- 有效减小文件大小同时保持动画效果

#### 表情包模式
- 预设常用表情包尺寸（128x128、256x256等）
- 自动裁剪和适配功能
- 一键生成适合各平台的表情包格式

## 🛠️ 技术特性

- **🔧 现代化架构**: 基于 Python + CustomTkinter 构建
- **⚡ 高性能处理**: 使用 Pillow 库进行图像处理
- **🎨 美观界面**: 现代化的用户界面设计
- **📦 单文件部署**: 打包为单个可执行文件，便于分发
- **🔒 安全可靠**: 本地处理，不上传任何数据到服务器

## 📋 项目结构

```
GIFflow/
├── src/                    # 源代码目录
│   ├── core/              # 核心功能模块
│   │   ├── image_processor.py    # 图像处理核心
│   │   └── clipboard_manager.py  # 剪切板管理
│   ├── ui/                # 用户界面
│   │   ├── components/    # UI组件
│   │   └── main_window.py # 主窗口
│   └── utils/             # 工具模块
│       └── resource_manager.py   # 资源管理
├── main.py                # 程序入口
├── build_exe.py          # 打包脚本
├── ico_image.ico         # 程序图标
├── ico_image.png         # 帮助图标
└── README.md             # 项目说明
```

## 🔧 开发指南

### 环境配置
```bash
# 安装开发依赖
pip install customtkinter Pillow pyperclip pywin32

# 安装打包工具（可选）
pip install pyinstaller
```

### 构建可执行文件
```bash
# 运行打包脚本
python build_exe.py

# 生成的可执行文件位于 dist/ 目录
```

### 依赖说明
- **customtkinter**: 现代化的GUI框架
- **Pillow**: 强大的图像处理库
- **pyperclip**: 跨平台剪切板操作
- **pywin32**: Windows系统API支持

## 🤝 贡献指南

欢迎对项目进行贡献！您可以：

1. **报告问题**: 在 Issues 中报告发现的bug或提出改进建议
2. **提交代码**: Fork 项目后提交 Pull Request
3. **完善文档**: 帮助改进文档和使用说明
4. **功能建议**: 提出新功能的想法和建议

### 开发规范
- 遵循 PEP 8 Python 代码规范
- 为新功能添加相应的测试
- 更新相关文档说明
- 提交时请写明详细的commit信息

## 📜 更新日志

### v1.0.0 (2025-08-15)
- ✨ 初始版本发布
- 🖼️ 支持多种图片格式预览和转换
- ✂️ 完整的剪切板操作功能
- 🗜️ 智能压缩算法实现
- 🎭 表情包制作专用模式
- 📦 单文件可执行程序打包

## 📞 支持与反馈

如果您在使用过程中遇到问题或有任何建议，请通过以下方式联系：

- **Issues**: [GitHub Issues](https://github.com/your-username/GIFflow/issues)
- **Email**: your-email@example.com
- **讨论**: [GitHub Discussions](https://github.com/your-username/GIFflow/discussions)

## 📄 许可证

本项目采用 [MIT 许可证](LICENSE) 开源。

---

<div align="center">
  <strong>🎉 感谢使用 GIFflow！</strong><br>
  如果这个项目对您有帮助，请考虑给我们一个 ⭐ Star
</div>
