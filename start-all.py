#!/usr/bin/env python3
import os
import sys
import subprocess
import platform
from multiprocessing import Process

def start_backend():
    """启动后端"""
    backend_script = os.path.join("backend", "start-backend.py")
    if os.path.exists(backend_script):
        subprocess.run([sys.executable, backend_script], cwd="backend")
    else:
        print("错误：后端启动脚本不存在")
        sys.exit(1)

def start_frontend():
    """启动前端"""
    frontend_script = os.path.join("frontend", "start-frontend.py")
    if os.path.exists(frontend_script):
        subprocess.run([sys.executable, frontend_script], cwd="frontend")
    else:
        print("错误：前端启动脚本不存在")
        sys.exit(1)

def main():
    print("=== 多模型笔记助手启动器 ===")
    print("1. 仅启动后端")
    print("2. 仅启动前端")
    print("3. 同时启动前后端")
    choice = input("请选择启动方式（1/2/3）：").strip()
    
    if choice == "1":
        start_backend()
    elif choice == "2":
        start_frontend()
    elif choice == "3":
        # 并行启动前后端
        p1 = Process(target=start_backend)
        p2 = Process(target=start_frontend)
        p1.start()
        p2.start()
        p1.join()
        p2.join()
    else:
        print("无效选择")
        sys.exit(1)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n程序已被用户终止")
    except Exception as e:
        print(f"启动失败：{e}")
        sys.exit(1)