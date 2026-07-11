# FileKeywordFinder 🔍

> 基于关键词的文件名检索与快速提取工具  |  File keyword search and extract tool

[![Python](https://img.shields.io/badge/Python-3.10+-blue)](https://python.org)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)

---

## 📖 简介 / Introduction

**FileKeywordFinder** 是一款 Windows 桌面工具，输入部分文件名（关键词），即可快速检索匹配文件并一键复制到指定文件夹。

**FileKeywordFinder** is a Windows desktop tool that lets you search files by partial filename keywords, then copy matched files to a target folder with one click.

### 典型场景 / Use Cases

- 从海量图片中，输入编号 `05185` 快速捞出所有包含该编号的图片
- 按 `DSC05785,DSC05786` 逗号分隔多关键词（OR 逻辑）批量提取
- 按 `DSC05785 report` 空格分隔多关键词（AND 逻辑）精准定位

---

## ✨ 功能 / Features

- 🔍 **部分匹配搜索** — 输入文件名片段即可命中，无需完整文件名
- 🔗 **逗号=OR, 空格=AND** — `A,B` 匹配含 A 或 B 的文件，`A B` 匹配同时含 A 和 B 的文件
- ⚡ **实时筛选** — 搜索结果出来后，修改关键词即时过滤，无需重新扫描
- 📂 **递归搜索** — 可勾选"包含子文件夹"
- ☑️ **多选复制** — 表格勾选文件，一键复制到目标文件夹，带进度条
- 🌐 **中英双语 UI** — 自动检测系统语言，也可手动切换
- 🖱️ **右键菜单** — 打开文件 / 打开文件夹 / 复制路径
- 📊 **双击打开** — 双击文件行直接用关联程序打开
- 📏 **排序** — 点击列头按文件名/大小/日期排序

---

## 🚀 快速开始 / Quick Start

### 方式一：直接下载 EXE（无需 Python）

前往 [Releases](../../releases) 页面，下载 `FileKeywordFinder.exe`，双击运行。

### 方式二：从源码运行

```bash
git clone https://github.com/YOUR_USERNAME/FileKeywordFinder.git
cd FileKeywordFinder
pip install -r requirements.txt
python file_keyword_finder.py
```

### 方式三：自行打包 EXE

```bash
pip install -r requirements.txt pyinstaller
python -m PyInstaller --onefile --windowed --name FileKeywordFinder --hidden-import ttkbootstrap --collect-data ttkbootstrap file_keyword_finder.py
```

---

## 📸 截图 / Screenshots

<img width="784" height="587" alt="wwww" src="https://github.com/user-attachments/assets/051f9f96-abcb-4933-a156-cfe95260afed" />



<img width="784" height="587" alt="QQ20260711-205151" src="https://github.com/user-attachments/assets/983cd5f4-befe-4ecc-9904-6df1ef052ba1" />


---

## 🛠️ 技术栈 / Tech Stack

| 层面 | 选择 |
|------|------|
| 语言 | Python 3.10+ |
| GUI | tkinter + ttkbootstrap (现代化主题) |
| 打包 | PyInstaller |
| 依赖 | 仅 `ttkbootstrap` 和 `pillow` |

---

## 📁 项目结构 / Project Structure

```
FileKeywordFinder/
├── file_keyword_finder.py   # 主程序
├── requirements.txt         # Python 依赖
├── build.bat                # 一键打包脚本
├── .gitignore
├── README.md
└── screenshots/             # 截图（可选）
    └── main.png
```

---

## 📄 License

MIT © 2026
