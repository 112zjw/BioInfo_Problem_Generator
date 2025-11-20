import os
import sys
import subprocess
import threading
import time
import webbrowser

def resource_path(relative_path):
    """获取资源文件的绝对路径"""
    try:
        # PyInstaller创建临时文件夹，将路径存储在_MEIPASS中
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    
    return os.path.join(base_path, relative_path)

def start_backend():
    """启动后端服务"""
    # 获取后端目录路径
    if getattr(sys, 'frozen', False):
        # 如果是打包后的exe文件
        backend_dir = resource_path("BackEnd/bioinfo_problem_backend")
    else:
        # 如果是源码运行
        backend_dir = os.path.join(os.path.dirname(__file__), "BackEnd", "bioinfo_problem_backend")
    
    os.chdir(backend_dir)
    
    # 激活虚拟环境并启动后端
    if sys.platform.startswith("win"):
        activate_script = os.path.join(".venv", "Scripts", "activate.bat")
        if os.path.exists(activate_script):
            # 使用虚拟环境
            cmd = f'"{activate_script}" && python main.py'
        else:
            # 直接使用系统Python
            cmd = "python main.py"
        
        # 在新进程中启动后端服务
        backend_process = subprocess.Popen(cmd, shell=True)
        return backend_process
    else:
        # Unix/Linux/MacOS系统
        activate_script = os.path.join(".venv", "bin", "activate")
        if os.path.exists(activate_script):
            cmd = f"source {activate_script} && python main.py"
        else:
            cmd = "python main.py"
            
        backend_process = subprocess.Popen(cmd, shell=True, executable="/bin/bash")
        return backend_process

def open_frontend():
    """等待前端服务启动后打开前端页面"""
    # 等待前端服务启动（后端3秒 + 前端构建3秒）
    time.sleep(6)
    
    # 打开浏览器访问前端页面
    webbrowser.open("http://localhost:5173")

def main():
    """主函数"""
    print("正在启动生物信息题目生成系统...")
    
    # 在单独线程中启动前端页面
    frontend_thread = threading.Thread(target=open_frontend)
    frontend_thread.daemon = True
    frontend_thread.start()
    
    # 启动后端服务
    backend_process = start_backend()
    
    try:
        # 等待后端进程结束
        backend_process.wait()
    except KeyboardInterrupt:
        # 处理Ctrl+C中断
        print("\n正在关闭系统...")
        backend_process.terminate()
        backend_process.wait()

if __name__ == "__main__":
    main()