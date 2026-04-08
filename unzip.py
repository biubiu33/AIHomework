import os
import zipfile
import tarfile
import shutil
from pathlib import Path

# 尝试导入可选库
try:
    import py7zr
except ImportError:
    py7zr = None
try:
    import rarfile
except ImportError:
    rarfile = None


def fix_encoding(name):
    """
    修复 Zip 文件中常见的中文乱码问题 (cp437 -> gbk)
    """
    try:
        return name.encode('cp437').decode('gbk')
    except:
        return name


def extract_archive(file_path, extract_to):
    """
    根据后缀名选择解压方式
    """
    file_path = str(file_path)
    file_ext = os.path.splitext(file_path)[1].lower()

    try:
        if file_ext == '.zip':
            with zipfile.ZipFile(file_path, 'r') as zf:
                for file in zf.namelist():
                    # 处理中文路径
                    fixed_name = fix_encoding(file)
                    target_path = os.path.join(extract_to, fixed_name)

                    # 防止路径穿越
                    if not os.path.abspath(target_path).startswith(os.path.abspath(extract_to)):
                        continue

                    if file.endswith('/'):  # 是目录
                        os.makedirs(target_path, exist_ok=True)
                    else:  # 是文件
                        os.makedirs(os.path.dirname(target_path), exist_ok=True)
                        with open(target_path, 'wb') as f:
                            f.write(zf.read(file))
            return True

        elif file_ext == '.7z' and py7zr:
            with py7zr.SevenZipFile(file_path, mode='r') as z:
                z.extractall(path=extract_to)
            return True

        elif file_ext == '.rar' and rarfile:
            with rarfile.RarFile(file_path) as rf:
                rf.extractall(path=extract_to)
            return True

    except Exception as e:
        print(f"[错误] 无法解压文件 {file_path}: {e}")
        return False

    return False


def recursive_unzip(directory):
    """
    递归遍历目录，解压所有压缩包并删除原压缩包
    """
    has_extracted = False

    # 遍历当前目录下的所有文件
    for root, dirs, files in os.walk(directory):
        for file in files:
            file_path = Path(root) / file
            file_ext = file_path.suffix.lower()

            # 检查是否为支持的压缩格式
            if file_ext in ['.zip', '.rar', '.7z']:
                # 创建一个与压缩包同名的文件夹（去掉后缀）
                extract_folder = file_path.with_suffix('')

                # 为了避免文件夹重名冲突，如果文件夹已存在，加个后缀
                if extract_folder.exists():
                    extract_folder = extract_folder.with_name(f"{extract_folder.name}_extracted")

                print(f"正在解压: {file_path.name} -> {extract_folder.name}")

                if extract_archive(file_path, str(extract_folder)):
                    # 解压成功后，删除原压缩包，避免重复处理
                    os.remove(file_path)
                    has_extracted = True

                    # **关键步骤**：对新解压出来的文件夹立即进行递归处理
                    recursive_unzip(extract_folder)

    return has_extracted


def main():
    source_zip = "homework.zip"  # 这里修改您的文件名
    output_dir = "all_students_homework"

    if not os.path.exists(source_zip):
        print(f"找不到文件: {source_zip}")
        return

    # 1. 解压最外层
    print(f"--- 开始解压主文件: {source_zip} ---")
    extract_archive(source_zip, output_dir)

    # 2. 递归解压内部所有嵌套文件
    print(f"--- 开始递归扫描并解压嵌套压缩包 ---")
    recursive_unzip(output_dir)

    print(f"\n✅ 第一步处理完成！所有文件已解压至: {output_dir}")


if __name__ == "__main__":
    main()