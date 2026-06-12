#!/usr/bin/env python3
import os
import sys
import subprocess

def check_pnpm():
    """修复Windows下pnpm检测问题"""
    try:
        # shell=True 让系统正常读取全局环境变量
        subprocess.run("pnpm --version", shell=True, capture_output=True, check=True)
    except Exception:
        print("错误：未检测到 pnpm，请执行 npm install -g pnpm 安装！")
        sys.exit(1)

def install_frontend_deps():
    print("正在安装前端依赖...")
    subprocess.run("pnpm i", shell=True, check=True)

def start_frontend_dev():
    print("启动前端开发服务...")
    subprocess.run("pnpm dev", shell=True, check=True)

def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(script_dir)

    check_pnpm()
    install_frontend_deps()
    start_frontend_dev()

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"前端启动失败：{e}")
        sys.exit(1)