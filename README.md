# Switch - 本地文件格式转换工具

> PDF / Word / PPT / 图片 / 音频 / 视频 格式转换 | 纯本地处理，不上传任何文件

---

## 功能概览

| 分类 | 工具 |
|------|------|
| **PDF 转换** | 合并、拆分、压缩、旋转、删除页面、水印、加密、解密、添加页码、提取文本 |
| **Word 转换** | PDF 转 Word |
| **PPT 转换** | 图片转 PPT、PPT 转图片 |
| **图片转换** | 图片转 PDF、PDF 转图片、格式互转（JPG/PNG/WebP/BMP/GIF）、压缩、旋转 |
| **音频转换** | 格式互转（MP3/WAV/OGG/FLAC/AAC）、提取视频音频 |
| **视频转换** | 格式互转（MP4/AVI/MKV/MOV/WebM）、视频转 GIF、提取音频 |

所有文件处理均在本地完成，**不会上传到任何服务器**。

---

## 技术栈

| 组件 | 技术 |
|------|------|
| GUI 框架 | CustomTkinter（基于 tkinter 的现代 UI） |
| PDF 引擎 | PyMuPDF (MuPDF) |
| 图片处理 | Pillow |
| 文档处理 | python-docx, python-pptx |
| 音视频转码 | FFmpeg（已内置到 exe） |
| 打包工具 | PyInstaller（单文件 exe） |

---

## 快速开始

### 下载可执行文件

从 Releases 页面下载 `Switch.exe`（约 103 MB），双击即可运行。

### 从源码运行

```powershell
# 1. 克隆仓库
git clone https://github.com/YOUR_USERNAME/Switch.git
cd Switch

# 2. 安装依赖
pip install -r requirements.txt

# 3. 运行
python main.py
```

### 构建 exe

```powershell
pip install pyinstaller
python -m PyInstaller --onefile --noconsole --collect-all customtkinter --collect-all PIL --add-data "ffmpeg.exe;." --hidden-import PIL._tkinter_finder --hidden-import docx --hidden-import fitz --hidden-import pptx --hidden-import pydub --name "Switch" main.py
```

---

## 项目结构

```
Switch/
├── main.py              # 入口文件
├── requirements.txt     # 依赖清单
├── core/
│   └── pdf_processor.py # 核心处理引擎
├── ui/
│   ├── app.py           # 主窗口 + 侧边栏导航
│   ├── views.py         # 所有工具的视图类
│   └── pages/           # 6 个分类页面
│       ├── _base.py     # 页面基类
│       ├── pdf_page.py
│       ├── word_page.py
│       ├── ppt_page.py
│       ├── image_page.py
│       ├── audio_page.py
│       └── video_page.py
├── dist/
│   └── Switch.exe       # 编译后的可执行文件
└── ffmpeg.exe           # 内置 FFmpeg 二进制
```

---

## 截图

![Switch 主界面](screenshots/main.png)

---

## 开发说明

本项目完全用 Python 开发，GUI 使用 CustomTkinter。核心 PDF 操作基于 PyMuPDF，
音视频转换通过内置 FFmpeg 完成，无需用户额外安装任何外部工具。

### 本地依赖路径

如果系统 Python 的 site-packages 不可写，依赖会安装到项目内的
`py-libs/Python314/site-packages/` 目录下，`main.py` 启动时会自动加载。

### 打包原理

PyInstaller 会将 Python 解释器、所有依赖库、以及 FFmpeg 二进制打包到单个
`Switch.exe` 中。启动时自解压到临时目录，使用 `sys._MEIPASS` 定位资源文件。

---

## License

MIT
