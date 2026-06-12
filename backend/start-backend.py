#!/usr/bin/env python3
import os
import sys
import subprocess
import platform

def create_venv():
    venv_path = ".venv"
    if not os.path.exists(venv_path):
        print("正在使用 py -3.12 创建虚拟环境...")
        create_cmd = ["py", "-3.12", "-m", "venv", venv_path]
        try:
            result = subprocess.run(create_cmd, capture_output=True, text=True)
            if result.returncode != 0:
                print(f"创建失败：{result.stderr}")
                sys.exit(1)
        except FileNotFoundError:
            print("错误：未找到 py 启动器，请确认已安装 Python 并配置环境变量")
            sys.exit(1)
    else:
        print("虚拟环境已存在，跳过创建")

def get_venv_pip_path():
    system = platform.system()
    if system == "Windows":
        return os.path.join(".venv", "Scripts", "pip.exe")
    return os.path.join(".venv", "bin", "pip")

def get_venv_python_path():
    system = platform.system()
    if system == "Windows":
        return os.path.join(".venv", "Scripts", "python.exe")
    return os.path.join(".venv", "bin", "python")

def install_dependencies():
    pip_path = get_venv_pip_path()
    req_file = "requirements.txt"
    if os.path.exists(req_file):
        print("正在安装依赖包...")
        subprocess.run([pip_path, "install", "-r", req_file], check=True)
    else:
        print(f"警告：未找到 {req_file}，跳过依赖安装")

def copy_env_file():
    env_example = ".env.example"
    env_file = ".env"
    if not os.path.exists(env_file) and os.path.exists(env_example):
        print(f"复制 {env_example} 到 {env_file}")
        with open(env_example, "r", encoding="utf-8") as f_src, open(env_file, "w", encoding="utf-8") as f_dst:
            f_dst.write(f_src.read())
        print("提示：请修改 .env 配置文件后再使用！")
    elif not os.path.exists(env_example):
        print("警告：未找到 .env.example")

def start_main():
    python_path = get_venv_python_path()
    main_file = "main.py"
    if not os.path.exists(main_file):
        print("错误：未找到 main.py")
        sys.exit(1)
    print("启动后端服务...")
    subprocess.run([python_path, main_file])

def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(script_dir)

    create_venv()
    install_dependencies()
    copy_env_file()
    start_main()

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"后端启动失败：{e}")
        sys.exit(1)