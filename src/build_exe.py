# -*- coding: utf-8 -*-
"""
使用 PyInstaller 將台股多空自動分析儀打包成單一免安裝 Windows 執行檔 (.exe)
"""

import os
import shutil
import subprocess
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DIST_DIR = os.path.join(BASE_DIR, "dist")
BUILD_NAME = "TaiwanMarketAnalyzer"
FINAL_ZH_NAME = "台股多空分析儀.exe"

EXCLUDES = [
    "numpy",
    "pandas",
    "scipy",
    "matplotlib",
    "PIL",
    "Pillow",
    "onnxruntime",
    "pdfplumber",
    "pdfminer",
    "pypdfium2",
    "flask",
    "Flask",
    "werkzeug",
    "jinja2",
    "bs4",
    "beautifulsoup4",
    "markitdown",
    "magika",
    "cryptography",
    "cffi",
    "tkinter",
    "unittest",
    "pydoc",
    "doctest",
    "test",
    "pytest",
]


def main():
    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--console",
        "--name",
        BUILD_NAME,
        "--collect-data",
        "certifi",
    ]
    for mod in EXCLUDES:
        cmd.extend(["--exclude-module", mod])
    cmd.append(os.path.join(BASE_DIR, "app.py"))

    print("Running PyInstaller build...")
    subprocess.check_call(cmd, cwd=BASE_DIR)

    src_exe = os.path.join(DIST_DIR, f"{BUILD_NAME}.exe")
    dst_exe = os.path.join(DIST_DIR, FINAL_ZH_NAME)
    if not os.path.exists(src_exe):
        raise FileNotFoundError(f"Expected exe not found: {src_exe}")

    shutil.copy2(src_exe, dst_exe)
    os.remove(src_exe)
    size_mb = os.path.getsize(dst_exe) / (1024 * 1024)
    print(f"Build succeeded! Portable EXE: {dst_exe} ({size_mb:.2f} MB)")


if __name__ == "__main__":
    main()
