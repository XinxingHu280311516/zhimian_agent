"""
简历模块 —— 需求原文拆解：
    用户上传简历，做解析，解析后的内容存入 MySQL，           → 第 1 步：extract_pdf_text
    接着调用模型分析解析后的简历做总结，                     → 第 2 步：summarize_resume
    总结的内容存入 MySQL，                                 → app.py 里 UPDATE 落库
    总结之后的评分、内容、建议前端界面展示                   → 前端读接口展示
"""
import json

try:
    import pymupdf as fitz   # 新版 PyMuPDF 推荐的导入名
except ImportError:
    import fitz              # 旧版兜底

from modules.config import TEXT_MODEL, client

MAX_PDF_SIZE = 10 * 1024 * 1024   # 上传大小上限：10MB
MAX_RESUME_CHARS = 6000           # 喂给大模型的简历上限字符数（防 token 超限）


# ############################# 第 1 步：解析 #############################
def extract_pdf_text(pdf_bytes: bytes) -> str:
    """
    用 PyMuPDF 把 PDF 里的文字抠出来。

    为什么需要它：PDF 是排版指令不是文本，必须解析库翻译。
    原理：fitz.open 打开 → 逐页 page.get_text() 抽文字 → 拼接。
    只能提取"文字型 PDF"，扫描件没有文字层会返回空。
    """
    parts = []
    with fitz.open(stream=pdf_bytes, filetype="pdf") as doc:
        if doc.is_encrypted:
            raise ValueError("PDF 文件已加密，无法解析")
        for page in doc:
            parts.append(page.get_text())
    return "\n".join(parts).strip()


# ############################# 第 2 步：总结 #############################
def summarize_resume(resume_text: str) -> dict:
    """
    把简历全文交给大模型，产出五维总结（分数/评语/建议）。
    提示词四要点：角色设定 / 任务清晰 / 格式硬约束+样例 / 材料注入。
    """
    prompt = f"""你是一位资深的 HR 与简历评审专家。请从以下五个维度评价这份简历：
1. 专业技能
2. 项目经验
3. 教育背景
4. 实习或工作经历
5. 整体表达与排版

严格要求：只输出 JSON，禁止输出任何其他内容。JSON 格式如下：
{{
  "candidate_summary": "候选人整体情况的一段话概括",
  "dimensions": [
    {{"name": "专业技能", "score": 85, "comment": "该维度的评语", "suggestions": ["改进建议1", "改进建议2"]}},
    {{"name": "项目经验", "score": 80, "comment": "...", "suggestions": ["..."]}},
    {{"name": "教育背景", "score": 75, "comment": "...", "suggestions": ["..."]}},
    {{"name": "实习或工作经历", "score": 70, "comment": "...", "suggestions": ["..."]}},
    {{"name": "整体表达与排版", "score": 82, "comment": "...", "suggestions": ["..."]}}
  ],
  "overall": {{"score": 79, "summary": "总体评价与最重要的2-3条改进方向"}}
}}
其中 name 必须依次使用上面五个维度名称，score 为 0-100 的整数，suggestions 给 1-3 条。

简历内容：
{resume_text[:MAX_RESUME_CHARS]}
"""
    result = client.chat.completions.create(
        model=TEXT_MODEL,
        messages=[{"role": "system", "content": prompt}],
    ).choices[0].message.content
    return _parse_json(result)


def _parse_json(text: str) -> dict:
    """
    容错解析大模型输出的 JSON。

    为什么需要容错：模型偶尔不听话，会在 JSON 外面裹一句
    "好的，以下是评价："，直接 json.loads 就崩了。
    技巧：找第一个 { 和最后一个 }，截中间那段再解析（丢弃前后废话）。
    彻底失败时降级返回原文，保证接口不崩。
    """
    try:
        start = text.find("{")
        end = text.rfind("}")
        data = json.loads(text[start:end + 1])
        if isinstance(data, dict) and isinstance(data.get("dimensions"), list):
            return data
    except Exception:
        pass
    # 降级：模型没按格式输出，把原文塞进 summary 让用户看得见
    return {
        "candidate_summary": "",
        "dimensions": [],
        "overall": {"score": 0, "summary": (text or "总结生成失败").strip()[:500]},
    }