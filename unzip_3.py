import os
import zipfile
import tarfile
import py7zr
import subprocess


WINRAR = r"D:\SoftwareDownload\WinRAR\WinRAR.exe"  # WinRAR 路径

ARCHIVE_EXTS = {".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".tgz"}


def is_archive(path):
    ext = os.path.splitext(path.lower())[1]
    return ext in ARCHIVE_EXTS


def extract_rar(path, output_dir):
    """使用 WinRAR 解压 RAR（最稳定）"""
    print("解压 RAR:", path)
    os.makedirs(output_dir, exist_ok=True)

    cmd = [
        WINRAR,
        "x",
        "-y",
        path,
        output_dir + "\\"
    ]

    subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def extract_one(path, output_dir):
    print(f"解压: {path}")
    ext = os.path.splitext(path.lower())[1]
    os.makedirs(output_dir, exist_ok=True)

    try:
        if ext == ".zip":
            with zipfile.ZipFile(path, "r") as zf:
                zf.extractall(output_dir)

        elif ext == ".rar":
            extract_rar(path, output_dir)

        elif ext == ".7z":
            with py7zr.SevenZipFile(path, mode='r') as z:
                z.extractall(path=output_dir)


        else:
            print("⚠ 不支持格式:", path)

        return True

    except Exception as e:
        print("❌ 解压失败:", path, e)
        return False


def find_all_archives(root):
    archives = []
    for base, dirs, files in os.walk(root):
        for f in files:
            full = os.path.join(base, f)
            if is_archive(full):
                archives.append(full)
    return archives


def recursive_extract(start_file):
    base_dir = os.path.splitext(start_file)[0]
    extract_one(start_file, base_dir)

    while True:
        archives = find_all_archives(base_dir)
        if not archives:
            print("✔ 全部解压完毕")
            break

        for arc in archives:
            out = os.path.splitext(arc)[0]
            ok = extract_one(arc, out)
            if ok:
                try:
                    os.remove(arc)
                except:
                    pass


if __name__ == "__main__":
    START_FILE = r"2025秋研深度学习-实验6 深度学习处理时间序列数据New(附件).zip"
    recursive_extract(START_FILE)