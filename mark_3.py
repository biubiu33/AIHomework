import os
import json
import re
import nbformat
import pandas as pd
from openai import OpenAI
import openpyxl

# ================= 配置区域 =================
# 1. 您的 DeepSeek API Key
API_KEY = "sk-8c4663fad6ca4946a34132a796af0344"
BASE_URL = "https://api.deepseek.com"

# 2. 学生作业根目录
ROOT_DIR = r"D:\WorkSpace\Code\python\aihomework\homework_test"

# 3. 您的 Excel 表格路径 (建议另存为 .xlsx 格式以保证兼容性)
EXCEL_PATH = r"D:\WorkSpace\Code\python\aihomework\实验3_卷积神经网络计算机视觉基础.xlsx"
# ===========================================

client = OpenAI(api_key=API_KEY, base_url=BASE_URL)


def extract_notebook_content(file_path):
    """
    读取 ipynb 文件，提取代码、Markdown 文本，并检测是否运行过
    """
    content_list = []
    has_run = False

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            nb = nbformat.read(f, as_version=4)

        content_list.append(f"\n--- 文件名: {os.path.basename(file_path)} ---\n")

        for cell in nb.cells:
            if cell.cell_type == 'code':
                # 检测运行状态：有 execution_count 或 outputs
                if cell.get('execution_count') is not None or len(cell.get('outputs', [])) > 0:
                    has_run = True

                source = cell.source
                content_list.append(f"[CODE CELL]:\n{source}\n")

                if len(cell.get('outputs', [])) > 0:
                    output_summary = "   (包含运行输出结果...)"
                    content_list.append(f"[OUTPUT]: {output_summary}\n")

            elif cell.cell_type == 'markdown':
                content_list.append(f"[MARKDOWN]:\n{cell.source}\n")

    except Exception as e:
        return f"读取失败: {str(e)}", False

    return "\n".join(content_list), has_run


def get_student_id_from_folder(folder_name):
    """
    从文件夹名中提取学号（纯数字部分）
    例如: "2253084-刘艺玮" -> "2253084"
    """
    match = re.search(r'(\d+)', folder_name)
    if match:
        return match.group(1)
    return None


def get_ai_feedback(student_name, code_content, has_executed_flag):
    """
    调用 DeepSeek API 进行评分
    """
    # 动态生成评分约束
    if has_executed_flag:
        status_desc = "【代码已运行】"
        score_constraint = "代码已运行，最低分给 80 分 (80-100)。"
    else:
        status_desc = "【代码未运行】"
        score_constraint = "代码未运行，最高分不超过 90 分 (60-90)。"

    system_prompt = f"""
    你是一位负责《人工智能》课程作业批改的专业助教。

    【评分总原则】：
    1. **宽松评分**：整体打分请保持宽松、鼓励的风格。
    2. **硬性分数约束**：
       - 学生当前状态为：{status_desc}
       - {score_constraint}
       - 请严格遵守上述分数区间的限制。

    【作业内容要求】：
    1. 任务1(MNIST)：CNN实现，划分验证集，对比全连接网络。
    2. 任务2(CIFAR-10)：试验不同CNN架构并对比。
    3. 规范与分析：关键注释，以及实验过程、性能分析和实际意义的解释。

    【输出格式】：
    请仅返回纯 JSON 字符串，不要包含 Markdown 标记，格式如下：
    {{
        "score": 85,
        "summary": "简短评价(100字内)...",
        "missing_points": "扣分点或缺失项...",
        "analysis_quality": "对实验分析部分的评价..."
    }}
    """

    user_prompt = f"学生姓名：{student_name}\n代码内容：\n{code_content}"

    try:
        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.3,
            response_format={"type": "json_object"}
        )
        return response.choices[0].message.content
    except Exception as e:
        print(f"API 调用失败: {e}")
        return None


def update_excel_scores(grade_map, excel_path):
    """
    读取 Excel，匹配 A 列学号，将分数填入 I 列
    grade_map: {'学号字符串': 分数, ...}
    """
    if not os.path.exists(excel_path):
        print(f"❌ 错误：找不到 Excel 文件 {excel_path}")
        return

    print(f"正在打开 Excel 文件: {excel_path} ...")
    try:
        # 加载工作簿
        wb = openpyxl.load_workbook(excel_path)
        sheet = wb.active  # 获取当前活动的 Sheet

        # 统计变量
        success_count = 0

        # 遍历所有行 (从第2行开始，跳过表头)
        for row in sheet.iter_rows(min_row=2):
            cell_id = row[0]  # A列: 学号 (索引0)
            cell_score = row[8]  # I列: 分数 (索引8, A=0, B=1... I=8)

            # 获取 Excel 中的学号 (转为字符串对比)
            if cell_id.value is None:
                continue

            excel_stu_id = str(cell_id.value).strip()

            # 检查这个学号是否在我们的评分字典里
            if excel_stu_id in grade_map:
                score = grade_map[excel_stu_id]
                cell_score.value = score  # 写入分数
                print(f"  -> 写入: 学号 {excel_stu_id} 得分 {score}")
                success_count += 1

        # 保存文件
        wb.save(excel_path)
        print(f"✅ Excel 更新成功！共填入 {success_count} 个成绩。")

    except Exception as e:
        print(f"❌ Excel 操作失败: {e}")
        print("建议：请确保文件没有在 Excel 软件中打开，且格式为 .xlsx")


def main():
    # 存储评分结果: {'学号': 分数}
    grade_map = {}

    print("🚀 开始批量批改作业...")

    # 1. 遍历所有学生文件夹
    for root, dirs, files in os.walk(ROOT_DIR):
        ipynb_files = [f for f in files if f.endswith('.ipynb')]

        if ipynb_files:
            # 获取文件夹名作为标识
            folder_name = os.path.basename(root)

            # 尝试提取学号
            student_id = get_student_id_from_folder(folder_name)
            if not student_id:
                # 如果当前文件夹没找到，试试上一级目录
                parent_folder = os.path.basename(os.path.dirname(root))
                student_id = get_student_id_from_folder(parent_folder)

            # 如果还是找不到学号，跳过或记录错误
            if not student_id:
                print(f"⚠️ 跳过: 无法从路径提取学号 - {root}")
                continue

            print(f"正在批改学号: {student_id} ...")

            # 合并内容并检测运行状态
            full_code_context = ""
            student_has_run = False

            for file in ipynb_files:
                file_path = os.path.join(root, file)
                content, file_run_status = extract_notebook_content(file_path)
                full_code_context += content
                if file_run_status:
                    student_has_run = True

            # 截断过长内容
            if len(full_code_context) > 50000:
                full_code_context = full_code_context[:50000] + "\n... (截断)"

            # 调用 AI
            ai_response = get_ai_feedback(student_id, full_code_context, student_has_run)

            if ai_response:
                try:
                    evaluation = json.loads(ai_response)
                    score = evaluation.get("score", 0)
                    grade_map[student_id] = score
                    print(f"  -> {score} 分 ({'已运行' if student_has_run else '未运行'})")
                except:
                    print(f"  -> JSON 解析失败")

    print("-" * 30)
    print(f"批改完成，准备写入 Excel，共 {len(grade_map)} 条数据。")

    # 2. 将结果写入 Excel
    if grade_map:
        update_excel_scores(grade_map, EXCEL_PATH)
    else:
        print("没有产生任何评分结果。")


if __name__ == "__main__":
    main()