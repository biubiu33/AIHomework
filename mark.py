import os
import json
import nbformat
import pandas as pd
from openai import OpenAI

# ================= 配置区域 =================
# 您的 DeepSeek API Key
API_KEY = "sk-8c4663fad6ca4946a34132a796af0344"  # ⚠️ 请在此处填入您的 Key
BASE_URL = "https://api.deepseek.com"

# 作业根目录 (即您解压后的总目录)
ROOT_DIR = r"D:\WorkSpace\Code\python\aihomework\homework_test"
# ROOT_DIR = r"D:\WorkSpace\Code\python\aihomework\homework\1259196-臧奇颜"

# ===========================================

client = OpenAI(api_key=API_KEY, base_url=BASE_URL)


def extract_notebook_content(file_path):
    """
    读取 ipynb 文件，提取代码和 Markdown 文本
    """
    content_list = []
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            nb = nbformat.read(f, as_version=4)

        content_list.append(f"\n--- 文件名: {os.path.basename(file_path)} ---\n")

        for cell in nb.cells:
            if cell.cell_type == 'code':
                content_list.append(f"[CODE]:\n{cell.source}\n")
            elif cell.cell_type == 'markdown':
                content_list.append(f"[MARKDOWN]:\n{cell.source}\n")

    except Exception as e:
        return f"读取文件 {file_path} 失败: {str(e)}"

    return "\n".join(content_list)


def get_ai_feedback(student_name, code_content):
    """
    调用 DeepSeek API 进行评分
    """
    system_prompt = """
    你是一位负责《人工智能》课程作业批改的专业助教。请根据以下要求对代码进行宽松评分(60-100分)。如果

    【作业要求】：
    1. 任务1(MNIST)：需用CNN实现，必须将训练集划分为'训练集'和'验证集'，并对比全连接网络(FC)的性能。
    2. 任务2(CIFAR-10)：需试验不同CNN模型架构(如增加卷积层)，并比较分类效果。
    3. 代码规范：关键语句需有注释。
    4. 实验分析：代码末尾或Markdown中需包含实验过程说明、性能分析及实际意义解释。

    【输出格式】：
    请仅返回纯 JSON 字符串，不要包含 Markdown 格式标记(```json)，格式如下：
    {
        "score": 85,
        "summary": "简短评价...",
        "missing_points": "未划分验证集; 缺少全连接对比...",
        "analysis_quality": "分析了模型性能，但缺乏实际意义解释"
    }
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
            temperature=0.3,  # 温度低一点，评分更稳定
            response_format={"type": "json_object"}  # 强制 JSON 输出
        )
        return response.choices[0].message.content
    except Exception as e:
        print(f"API 调用失败: {e}")
        return None


def main():
    results = []

    # 遍历所有学生文件夹
    # 假设结构是: root -> 学号-姓名 -> ... -> .ipynb 文件
    for root, dirs, files in os.walk(ROOT_DIR):
        ipynb_files = [f for f in files if f.endswith('.ipynb')]

        if ipynb_files:
            # 这里的 root 应该是包含代码的最底层目录
            # 尝试从路径中提取学生姓名 (假设文件夹名包含学生信息)
            # 例如: ...\1259196-臧奇颜\...
            path_parts = root.split(os.sep)
            student_identifier = "Unknown"

            # 简单逻辑：找到包含数字和中文的文件夹名作为标识，或者直接用当前文件夹名
            for part in path_parts:
                if any(char.isdigit() for char in part) and any('\u4e00' <= char <= '\u9fff' for char in part):
                    student_identifier = part
                    break

            if student_identifier == "Unknown":
                student_identifier = os.path.basename(root)

            print(f"正在批改学生: {student_identifier} (发现 {len(ipynb_files)} 个 Notebook)...")

            # 1. 合并该学生所有 Notebook 的内容
            full_code_context = ""
            for file in ipynb_files:
                file_path = os.path.join(root, file)
                full_code_context += extract_notebook_content(file_path)

            # 2. 截断过长的内容 (DeepSeek context window很大，但为了省钱和速度，可适当截断)
            if len(full_code_context) > 60000:
                full_code_context = full_code_context[:60000] + "\n... (内容过长截断)"

            # 3. 调用 AI
            ai_response = get_ai_feedback(student_identifier, full_code_context)

            if ai_response:
                try:
                    evaluation = json.loads(ai_response)
                    results.append({
                        "学生标识": student_identifier,
                        "文件列表": ", ".join(ipynb_files),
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
        df.to_csv("homework_grading_results.csv", index=False, encoding='utf-8-sig')
        print("\n✅ 所有批改完成！结果已保存至 homework_grading_results.csv")
    else:
        print("\n⚠️ 未找到任何 ipynb 文件或批改失败。")


if __name__ == "__main__":
    main()