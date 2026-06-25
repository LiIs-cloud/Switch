"""Switch - 本地文件格式转换工具"""

import sys
import os
from pathlib import Path

# Ensure local site-packages are on path
_libs = Path(__file__).resolve().parent / "py-libs" / "Python314" / "site-packages"
if _libs.exists():
    sys.path.insert(0, str(_libs))

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent))

import customtkinter as ctk
from ui.app import App


def main():
    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("blue")
    app = App()
    app.run()


if __name__ == "__main__":
    main()
