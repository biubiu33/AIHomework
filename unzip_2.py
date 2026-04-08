import os
import shutil
import sys
from pathlib import Path

# 尝试导入 patool
try:
    import patoolib
except ImportError:
    print("请先安装 patool 库: pip install patool")
    sys.exit(1)


def register_7zip_path():
    """
    尝试自动将 7-Zip 添加到环境变量中，
    解决 'command not found' 或 rar 解压失败的问题。
    """
    # 常见的 7-Zip 安装路径
    possible_paths = [
        r"C:\Program Files\7-Zip",
        r"C:\Program Files (x86)\7-Zip"
    ]

    current_path = os.environ.get('PATH', '')
    found = False

    for p in possible_paths:
        if os.path.exists(p) and p not in current_path:
            os.environ['PATH'] += f";{p}"
            print(f"[系统] 已临时将 7-Zip 路径加入环境变量: {p}")
            found = True
            break

    if not found:
        # 简单检查一下是否能调用 7z
        if shutil.which("7z") is None and shutil.which("rar") is None:
            print("⚠️ 警告: 未在默认路径找到 7-Zip 或 WinRAR。如果后续解压报错，请确保您安装了 7-Zip。")


def safe_extract(file_path, extract_to):
    """
    使用 patool 进行万能解压
    """
    try:
        # 创建输出目录
        if not os.path.exists(extract_to):
            os.makedirs(extract_to)

        # patoolib 会自动处理 rar, zip, 7z 等格式
        # outdir 指定解压目录
        # verbosity=-1 静音模式，防止刷屏
        patoolib.extract_archive(str(file_path), outdir=str(extract_to), verbosity=-1)
        return True
    except Exception as e:
        # 如果出错，打印简短的错误信息
        print(f"❌ [解压失败] {file_path.name}: {e}")
        # 如果解压失败，删除可能创建的空文件夹
        if os.path.exists(extract_to) and not os.listdir(extract_to):
            os.rmdir(extract_to)
        return False


def recursive_unzip(directory):
    """
    递归遍历目录，解压所有压缩包并删除原压缩包
    """
    has_extracted = False
    # 支持的压缩包后缀
    archive_extensions = ['.zip', '.rar', '.7z', '.tar', '.gz']

    # 遍历当前目录下的所有文件
    for root, dirs, files in os.walk(directory):
        for file in files:
            file_path = Path(root) / file
            file_ext = file_path.suffix.lower()

            if file_ext in archive_extensions:
                extract_folder = file_path.with_suffix('')

                # 避免文件夹重名
                if extract_folder.exists():
                    extract_folder = extract_folder.with_name(f"{extract_folder.name}_extracted")

                print(f"正在解压: {file_path.name} ...")

                if safe_extract(file_path, str(extract_folder)):
                    # 解压成功后，删除原压缩包
                    try:
                        os.remove(file_path)
                    except PermissionError:
                        print(f"⚠️ 警告: 无法删除原文件 (可能被占用): {file_path.name}")

                    has_extracted = True
                    # 递归处理新解压出来的文件夹
                    recursive_unzip(extract_folder)

    return has_extracted


def main():
    source_zip = "homework.zip"  # 您的源文件
    output_dir = "all_students_homework"

    # 1. 配置环境
    register_7zip_path()

    if not os.path.exists(source_zip) and not os.path.exists(output_dir):
        print(f"找不到文件: {source_zip}")
        return

    # 2. 解压最外层 (如果还没解压的话)
    if os.path.exists(source_zip):
        print(f"--- 开始解压主文件: {source_zip} ---")
        safe_extract(source_zip, output_dir)
    else:
        print(f"--- 主压缩包不存在，假设已解压，开始扫描目录: {output_dir} ---")

    # 3. 递归解压内部所有嵌套文件
    print(f"--- 开始递归扫描并解压嵌套压缩包 ---")
    recursive_unzip(output_dir)

    print(f"\n✅ 处理完成！所有文件已展开至: {output_dir}")


if __name__ == "__main__":
    main()