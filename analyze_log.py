import re
import os


def analyze_log():
    log_file = "log.txt"
    output_report = "failed_list.txt"

    # 集合用于去重（同一个学生可能有多个文件解压失败，只需记录一次）
    failed_students = set()
    failed_files = []

    # 检查日志文件是否存在
    if not os.path.exists(log_file):
        print(f"错误：找不到日志文件 {log_file}")
        return

    print(f"正在分析 {log_file} ...\n")

    # 定义匹配错误的正则表达式
    # 匹配模式： "[错误] 无法解压文件 <路径>: <原因>"
    # 您的日志示例： [错误] 无法解压文件 all_students_homework\210307191025-位子晖\W计算机191-210307191025-位子晖.rar: Failed the read enough data...
    pattern = re.compile(r"无法解压文件\s+(.*?):\s+")

    with open(log_file, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            # 查找是否包含错误关键词
            if "无法解压文件" in line or "Failed" in line:
                match = pattern.search(line)
                if match:
                    full_path = match.group(1).strip()

                    # 1. 记录具体失败的文件名
                    failed_files.append(full_path)

                    # 2. 尝试提取学生姓名/文件夹名
                    # 路径通常是: all_students_homework/学号-姓名/作业.rar
                    # 我们将路径分割，找到 all_students_homework 的下一级
                    parts = full_path.replace('\\', '/').split('/')

                    try:
                        # 假设 "all_students_homework" 是根目录，我们要找它后面的一层
                        if "all_students_homework" in parts:
                            idx = parts.index("all_students_homework")
                            if idx + 1 < len(parts):
                                student_name = parts[idx + 1]
                                failed_students.add(student_name)
                        else:
                            # 如果路径结构不同，回退到取文件所在的文件夹名
                            if len(parts) > 1:
                                failed_students.add(parts[-2])
                    except ValueError:
                        pass

    # --- 输出结果 ---

    print("-" * 30)
    print(f"统计完成！共发现 {len(failed_files)} 个文件解压失败。\n")

    if failed_students:
        print(f"🔴 以下 {len(failed_students)} 位学生的作业存在问题：")
        for student in sorted(list(failed_students)):
            print(f"  - {student}")

        # 保存到文件
        with open(output_report, 'w', encoding='utf-8') as f_out:
            f_out.write(f"解压失败名单统计 ({len(failed_students)}人):\n")
            for student in sorted(list(failed_students)):
                f_out.write(f"{student}\n")

            f_out.write("\n\n--- 详细失败文件路径 ---\n")
            for file in failed_files:
                f_out.write(f"{file}\n")

        print(f"\n✅ 详细名单已保存至: {output_report}")
    else:
        print("🎉 未在日志中发现明确的解压错误记录。")


if __name__ == "__main__":
    analyze_log()