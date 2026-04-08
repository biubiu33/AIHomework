import os
import json
import nbformat
import pandas as pd
from openai import OpenAI

# ================= 配置区域 =================
# 您的 DeepSeek API Key
API_KEY = "sk-8c4663fad6ca4946a34132a796af0344"  # ⚠️ 请在此处填入您的 Key
BASE_URL = "https://api.deepseek.com"

# 作业根目录
ROOT_DIR = r"D:\WorkSpace\Code\python\aihomework\homework"
# ===========================================

client = OpenAI(api_key=API_KEY, base_url=BASE_URL)


def extract_notebook_content(file_path):
    """
    读取 ipynb 文件，提取代码、Markdown 文本，并检测是否运行过
    返回: (文本内容, 是否已运行_bool)
    """
    content_list = []
    has_run = False

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            nb = nbformat.read(f, as_version=4)

        content_list.append(f"\n--- 文件名: {os.path.basename(file_path)} ---\n")

        for cell in nb.cells:
            if cell.cell_type == 'code':
                # 检测运行状态：如果有执行编号(execution_count)或有输出(outputs)，则认为运行过
                if cell.get('execution_count') is not None or len(cell.get('outputs', [])) > 0:
                    has_run = True

                source = cell.source
                # 即使没运行，也要把代码放入 prompt
                content_list.append(f"[CODE CELL]:\n{source}\n")

                # 如果有输出，适当截取一点输出给大模型看（辅助判断）
                if len(cell.get('outputs', [])) > 0:
                    output_summary = "   (包含运行输出结果...)"
                    content_list.append(f"[OUTPUT]: {output_summary}\n")

            elif cell.cell_type == 'markdown':
                content_list.append(f"[MARKDOWN]:\n{cell.source}\n")

    except Exception as e:
        return f"读取文件 {file_path} 失败: {str(e)}", False

    return "\n".join(content_list), has_run


def get_ai_feedback(student_name, code_content, has_executed_flag):
    """
    调用 DeepSeek API 进行评分
    """

    # 根据检测结果，动态生成评分约束
    if has_executed_flag:
        status_desc = "【代码已运行】（检测到执行记录）"
        score_constraint = "由于代码已运行，**最低分不能低于 80 分** (80-100)。"
    else:
        status_desc = "【代码未运行】（未检测到执行记录或输出）"
        score_constraint = "由于代码未运行，**最高分不能超过 90 分** (0-90)。"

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

    user_prompt = f"""
    学生姓名：{student_name}

    学生提交的代码内容如下：
    {code_content}
    """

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


def main():
    results = []

    # 遍历所有学生文件夹
    for root, dirs, files in os.walk(ROOT_DIR):
        ipynb_files = [f for f in files if f.endswith('.ipynb')]

        if ipynb_files:
            # 提取学生标识
            path_parts = root.split(os.sep)
            student_identifier = "Unknown"
            for part in path_parts:
                if any(char.isdigit() for char in part) and any('\u4e00' <= char <= '\u9fff' for char in part):
                    student_identifier = part
                    break
            if student_identifier == "Unknown":
                student_identifier = os.path.basename(root)

            print(f"正在批改学生: {student_identifier} (发现 {len(ipynb_files)} 个 Notebook)...")

            # 1. 合并内容并检测运行状态
            full_code_context = ""
            student_has_run = False  # 只要有一个文件运行过，就算运行过

            for file in ipynb_files:
                file_path = os.path.join(root, file)
                content, file_run_status = extract_notebook_content(file_path)
                full_code_context += content
                if file_run_status:
                    student_has_run = True

            # 打印状态给用户看
            status_str = "✅ 检测到运行记录 (保底80分)" if student_has_run else "⚠️ 未检测到运行记录 (封顶90分)"
            print(f"  -> {status_str}")

            # 2. 截断过长内容
            if len(full_code_context) > 60000:
                full_code_context = full_code_context[:60000] + "\n... (内容过长截断)"

            # 3. 调用 AI (传入运行状态)
            ai_response = get_ai_feedback(student_identifier, full_code_context, student_has_run)

            if ai_response:
                try:
                    evaluation = json.loads(ai_response)
                    results.append({
                        "学生标识": student_identifier,
                        "运行状态": "已运行" if student_has_run else "未运行",
                        "分数": evaluation.get("score", 0),
                        "评语": evaluation.get("summary", ""),
                        "扣分点": evaluation.get("missing_points", ""),
                        "分析质量": evaluation.get("analysis_quality", "")
                    })
                    print(f"  -> 评分完成: {evaluation.get('score')} 分")
                except json.JSONDecodeError:
                    print(f"  -> JSON 解析失败: {ai_response}")
            else:
                print("  -> API 无响应")

    # 保存结果
    if results:
        df = pd.DataFrame(results)
        # 将列顺序调整得好看一点
        cols = ["学生标识", "分数", "运行状态", "评语", "扣分点", "分析质量"]
        df = df[cols]
        df.to_csv("homework_grading_results_v2.csv", index=False, encoding='utf-8-sig')
        print("\n✅ 所有批改完成！结果已保存至 homework_grading_results_v2.csv")
    else:
        print("\n⚠️ 未找到任何 ipynb 文件或批改失败。")


if __name__ == "__main__":
    main()