import os
import shutil
import subprocess
import sys

def build_project():
    """构建项目并打包为exe文件"""
    # 获取项目根目录
    project_root = os.path.dirname(os.path.abspath(__file__))
    
    # 1. 构建前端项目
    print("正在构建前端项目...")
    frontend_dir = os.path.join(project_root, "FrontEnd", "BioInfoProblemGenerator")
    os.chdir(frontend_dir)
    
    # 安装前端依赖并构建
    result = subprocess.run([sys.executable, "-m", "npm", "install"], capture_output=True, text=True)
    if result.returncode != 0:
        print("npm install 失败，尝试使用系统npm命令...")
        result = subprocess.run(["npm", "install"], capture_output=True, text=True)
        if result.returncode != 0:
            print("npm install 失败:", result.stderr)
            return False
    
    result = subprocess.run([sys.executable, "-m", "npm", "run", "build"], capture_output=True, text=True)
    if result.returncode != 0:
        print("npm run build 失败，尝试使用系统npm命令...")
        result = subprocess.run(["npm", "run", "build"], capture_output=True, text=True)
        if result.returncode != 0:
            print("npm run build 失败:", result.stderr)
            return False
    
    print("前端项目构建完成!")
    
    # 2. 将前端构建结果复制到后端app_dist目录
    print("正在复制前端文件到后端...")
    frontend_dist = os.path.join(frontend_dir, "dist")
    backend_app_dist = os.path.join(project_root, "BackEnd", "bioinfo_problem_backend", "app_dist")
    
    # 如果app_dist目录已存在，先删除
    if os.path.exists(backend_app_dist):
        shutil.rmtree(backend_app_dist)
    
    # 复制前端构建结果到后端app_dist目录
    shutil.copytree(frontend_dist, backend_app_dist)
    print(f"前端文件已复制到 {backend_app_dist}")
    
    # 3. 使用PyInstaller打包
    print("正在使用PyInstaller打包...")
    os.chdir(project_root)
    
    # 运行PyInstaller
    result = subprocess.run([
        sys.executable, "-m", "PyInstaller", 
        "--onefile", 
        "--name", "bioinfo_generator",
        "--add-data", "BackEnd;BackEnd",
        "--icon", "FrontEnd/BioInfoProblemGenerator/public/favicon.ico",
        "launcher.py"
    ], capture_output=True, text=True)
    
    if result.returncode != 0:
        print("PyInstaller打包失败:")
        print(result.stderr)
        return False
    
    print("项目打包完成! 可执行文件位于 dist/bioinfo_generator.exe")
    return True

if __name__ == "__main__":
    if build_project():
        print("项目打包成功!")
    else:
        print("项目打包失败!")
        sys.exit(1)