import os
import shutil
import subprocess
import sys

def copy_frontend_to_backend():
    """将前端构建结果复制到后端app_dist目录"""
    project_root = os.path.dirname(os.path.abspath(__file__))
    
    # 源目录：前端构建结果
    frontend_dist = os.path.join(project_root, "FrontEnd", "BioInfoProblemGenerator", "dist")
    
    # 目标目录：后端app_dist
    backend_app_dist = os.path.join(project_root, "BackEnd", "bioinfo_problem_backend", "app_dist")
    
    # 如果目标目录已存在，先删除
    if os.path.exists(backend_app_dist):
        shutil.rmtree(backend_app_dist)
    
    # 复制前端构建结果到后端app_dist目录
    if os.path.exists(frontend_dist):
        shutil.copytree(frontend_dist, backend_app_dist)
        print(f"前端文件已复制到 {backend_app_dist}")
        return True
    else:
        print(f"前端构建目录不存在: {frontend_dist}")
        print("请先构建前端项目: cd FrontEnd/BioInfoProblemGenerator && npm run build")
        return False

def build_with_pyinstaller():
    """使用PyInstaller打包项目"""
    project_root = os.path.dirname(os.path.abspath(__file__))
    os.chdir(project_root)
    
    # 运行PyInstaller
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "bioinfo_generator.spec"
    ]
    
    print("正在使用PyInstaller打包...")
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode != 0:
        print("PyInstaller打包失败:")
        print(result.stderr)
        return False
    
    print("项目打包完成! 可执行文件位于 dist/bioinfo_generator.exe")
    return True

def main():
    """主函数"""
    print("开始构建生物信息题目生成系统...")
    
    # 1. 复制前端文件到后端
    if not copy_frontend_to_backend():
        return False
    
    # 2. 使用PyInstaller打包
    if not build_with_pyinstaller():
        return False
    
    print("项目构建完成!")
    return True

if __name__ == "__main__":
    if main():
        print("项目构建成功!")
    else:
        print("项目构建失败!")
        sys.exit(1)