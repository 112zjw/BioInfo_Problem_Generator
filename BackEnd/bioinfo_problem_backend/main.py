from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from starlette.responses import RedirectResponse
from pydantic import BaseModel
from typing import List, Optional, Tuple
from pathlib import Path
import base64
import io
import json
import logging
import mimetypes
import os
import re
import sys
import time
import uuid
import uvicorn
import requests

try:
    from PyPDF2 import PdfReader
except Exception:  # pragma: no cover - optional dependency
    PdfReader = None

try:
    from docx import Document
except Exception:  # pragma: no cover - optional dependency
    Document = None


class Question(BaseModel):
    id: str
    type: str
    stem: str
    options: Optional[List[str]] = None
    answer: str
    score: int = 0
    explanation: Optional[str] = None
    knowledge_point: Optional[str] = None


class GenerateResponse(BaseModel):
    is_bio: bool
    message: str
    questions: List[Question] = []


QUESTION_TEMPLATES = {
    "easy": {
        "single": [
            {
                "stem": "【初中】下列关于 {topic} 的说法中，哪一项是正确的？",
                "options": [
                    "与 {topic} 相关的生物结构或基本功能描述正确",
                    "主要讨论文学作品中的人物情感",
                    "只涉及简单的数学计算，与生物无关",
                    "介绍日常生活中的理财方式",
                ],
                "answer": "A",
                "explanation": "初中阶段以记忆和理解为主，A 项围绕 {topic} 的基本生物学知识展开。",
            },
            {
                "stem": "【初中】关于 {topic} 的实验目的，下列哪一项最合适？",
                "options": [
                    "观察或比较有关 {topic} 的基本现象",
                    "分析小说情节的发展",
                    "研究股票价格的涨跌规律",
                    "证明一个纯数学定理",
                ],
                "answer": "A",
                "explanation": "题干强调与 {topic} 相关的简单实验目的，符合初中生物常见表述。",
            },
        ],
        "multiple": [
            {
                "stem": "【初中】在学习 {topic} 时，下列哪些做法有助于理解生物概念？（多选）",
                "options": [
                    "结合课本插图认识结构和名称",
                    "通过简单实验观察现象",
                    "只背诵与生物无关的生活常识",
                    "与同学讨论实验结果和感受",
                ],
                "answer": "ABD",
                "explanation": "A、B、D 有助于初中生理解生物概念，C 与生物学习无直接关系。",
            },
        ],
        "judge": [
            {
                "stem": "【初中】判断：学习 {topic} 时，只需要死记硬背，不需要观察和思考。",
                "answer": "错误",
                "explanation": "初中生物强调观察和思考，不能只靠死记硬背。",
            },
        ],
        "short": [
            {
                "stem": "【初中】用简短的话说明 {topic} 与日常生活之间的一种联系。",
                "answer": "示例：说明 {topic} 与健康、环境或日常习惯之间的简单关系。",
            },
        ],
    },
    "medium": {
        "single": [
            {
                "stem": "【高中】下列关于 {topic} 的表述中，哪一项最符合高中生物知识？",
                "options": [
                    "准确概括 {topic} 所涉及的主要结构与功能",
                    "只从文学角度解读文本含义",
                    "强调经济学模型而忽略生物学解释",
                    "完全脱离 {topic} 的实验背景进行推理",
                ],
                "answer": "A",
                "explanation": "A 项体现了对 {topic} 的概括与理解，符合高中生物考查方式。",
            },
            {
                "stem": "【高中】若要进一步研究 {topic}，下列哪一项设计思路最合理？",
                "options": [
                    "设置对照组与实验组，控制除研究因素外的其他变量",
                    "不加任何控制，随意改变实验条件",
                    "只凭主观想象给出结论，不做实验",
                    "完全依赖与生物无关的社会调查数据",
                ],
                "answer": "A",
                "explanation": "高中生物强调科学实验设计，A 项符合变量控制和对照原则。",
            },
        ],
        "multiple": [
            {
                "stem": "【高中】围绕 {topic} 的研究，下列哪些分析属于常见的生物学思路？（多选）",
                "options": [
                    "分析相关细胞或组织结构的变化",
                    "比较不同处理组的实验数据",
                    "讨论与生物无关的政治事件",
                    "结合图像或表格归纳规律",
                ],
                "answer": "ABD",
                "explanation": "A、B、D 体现了典型的高中生物分析方法，C 与生物内容无关。",
            },
        ],
        "judge": [
            {
                "stem": "【高中】判断：在研究 {topic} 时，只要相关因变量发生变化，就一定是自变量变化造成的。",
                "answer": "错误",
                "explanation": "还可能受到未控制因素影响，需要结合实验设计综合判断因果关系。",
            },
        ],
        "short": [
            {
                "stem": "【高中】概括 {topic} 所体现的一个核心生物学原理，并简要说明理由。",
                "answer": "示例：可从稳态调节、遗传信息传递、物质和能量流动等角度进行归纳说明。",
            },
        ],
    },
    "hard": {
        "single": [
            {
                "stem": "【大学】关于 {topic} 的研究结论，下列哪一项表述最为严谨？",
                "options": [
                    "在给定实验条件和样本范围内，对 {topic} 得出了数据支持的结论",
                    "根据少量现象随意推断普遍规律",
                    "完全依据主观经验给出判断",
                    "忽略实验限制，声称结论适用于所有生物体系",
                ],
                "answer": "A",
                "explanation": "大学阶段强调证据与适用范围，A 项符合科研论文常见表述。",
            },
            {
                "stem": "【大学】若围绕 {topic} 设计后续研究，下列哪一方案更符合科学研究思路？",
                "options": [
                    "基于现有结果提出可检验的假设，并选择合适的实验或计算方法验证",
                    "只重复原实验而不思考新的问题",
                    "随意堆砌与主题无关的复杂技术",
                    "完全依赖未验证的理论推断",
                ],
                "answer": "A",
                "explanation": "A 项体现了提出假设—设计实验—验证假设的完整研究思路。",
            },
        ],
        "multiple": [
            {
                "stem": "【大学】在深入分析 {topic} 时，下列哪些属于合理的生物学或生物信息学方法？（多选）",
                "options": [
                    "结合多组学或多模态数据进行综合分析",
                    "构建合适的数学模型或计算模型并进行参数估计",
                    "引入与研究无关的社会经济指标作为主要变量",
                    "通过功能实验验证关键基因、蛋白或通路的作用",
                ],
                "answer": "ABD",
                "explanation": "A、B、D 体现了大学及科研阶段常用的综合分析和验证手段，C 不合适。",
            },
        ],
        "judge": [
            {
                "stem": "【大学】判断：只要在 {topic} 的研究中使用了复杂算法，就一定属于高质量研究。",
                "answer": "错误",
                "explanation": "研究质量取决于科学问题、实验设计与数据解释，算法复杂度并非唯一标准。",
            },
        ],
        "short": [
            {
                "stem": "【大学】请简要提出一个围绕 {topic} 的后续研究设想，并说明其生物学意义。",
                "answer": "示例：结合现有结果提出新的机制假设，说明可通过何种实验或计算方法加以验证及其潜在应用。",
            },
        ],
    },
}


app = FastAPI()

origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:5174",
    "http://127.0.0.1:5174",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
TONGYI_API_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"
DASHSCOPE_API_KEY = "sk-fe5efac948bf4f8aaef022efc6bbd0f5"
# 填入通义千问大模型API Key

if not DASHSCOPE_API_KEY:
    logging.warning(
        "DASHSCOPE_API_KEY is not set; LLM calls will fall back to keyword rules."
    )

# 修正部分 Windows 环境下 .js 被识别为 text/plain 的问题，确保前端资源以正确 MIME 类型返回
mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("text/css", ".css")

BASE_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))


def get_app_dist_dir() -> Path:
    return BASE_DIR / "app_dist"


try:
    APP_DIST_DIR = get_app_dist_dir()
    if APP_DIST_DIR.is_dir():
        app.mount(
            "/app",
            StaticFiles(directory=str(APP_DIST_DIR), html=True),
            name="app",
        )
    else:
        logging.warning(
            "app_dist directory not found at %s; frontend UI will not be served.",
            APP_DIST_DIR,
        )
except Exception as e:
    logging.error("Failed to mount frontend static directory: %s", e)


def fallback_check_is_bio(text: str) -> Tuple[bool, str]:
    t = (text or "").lower()
    keywords = [
        "bioinformatics",
        "genome",
        "genomic",
        "sequence",
        "sequencing",
        "rna",
        "dna",
        "protein",
        "transcriptome",
        "omics",
        "alignment",
        "blast",
        "biology",
        "biological",
        "cell",
        "cells",
        "organism",
        "tissue",
        "实验",
        "生物",
        "细胞",
        "组织",
        "菌",
        "基因",
        "基因组",
        "测序",
        "序列",
        "蛋白质",
        "转录组",
        "生物信息",
    ]
    score = sum(1 for k in keywords if k in t)
    if score == 0:
        return False, "根据内容判断与生物主题无关。"
    if score == 1:
        return True, "与生物或生物信息可能相关，基于内容生成了题目。"
    return True, "判定为生物或生物信息相关内容。"


def call_glm_chat(model: str, messages: list, temperature: float = 0.3) -> str:
    if not DASHSCOPE_API_KEY:
        raise RuntimeError("DASHSCOPE_API_KEY is not set")
    headers = {
        "Authorization": f"Bearer {DASHSCOPE_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "stream": False,
    }
    resp = requests.post(
        f"{TONGYI_API_BASE_URL}/chat/completions",
        headers=headers,
        json=payload,
        timeout=60,
    )
    resp.raise_for_status()
    data = resp.json()
    return data["choices"][0]["message"]["content"]


def parse_pdf_with_zhipu(pdf: UploadFile) -> str:
    if PdfReader is None:
        logging.warning("PyPDF2 is not installed; cannot parse PDF to text.")
        raise HTTPException(
            status_code=500,
            detail="后端未安装 PyPDF2，无法解析 PDF，请联系管理员在后端环境中执行 `pip install PyPDF2`。",
        )
    try:
        raw = pdf.file.read()
        if not raw:
            raise HTTPException(
                status_code=400,
                detail="上传的 PDF 文件为空或读取失败。",
            )
        reader = PdfReader(io.BytesIO(raw))
        texts: List[str] = []
        for page in reader.pages:
            try:
                t = page.extract_text() or ""
            except Exception:
                t = ""
            if t.strip():
                texts.append(t)
        if not texts:
            raise HTTPException(
                status_code=400,
                detail="无法从 PDF 中提取任何可见文本，可能是扫描件图片或加密文档。",
            )
        return "\n\n".join(texts)
    except HTTPException:
        # 直接把业务错误抛给上层
        raise
    except Exception as e:
        logging.error("parse_pdf_with_zhipu (local PDF parse) error: %s", e)
        raise HTTPException(
            status_code=500,
            detail="解析 PDF 时发生内部错误，请确认文件未损坏或加密。",
        )


def summarize_images_with_glm(images: Optional[List[UploadFile]]) -> str:
    if not images or not DASHSCOPE_API_KEY:
        return ""
    contents = [
        {
            "type": "text",
            "text": "下面是一些生物学相关的图片，请用中文简要总结它们展示的主要内容、实验类型或图表类型。",
        }
    ]
    for upload in images[:3]:
        try:
            raw = upload.file.read()
        except Exception:
            continue
        if not raw:
            continue
        mime = upload.content_type or "image/png"
        b64 = base64.b64encode(raw).decode("utf-8")
        data_url = f"data:{mime};base64,{b64}"
        contents.append({"type": "image_url", "image_url": {"url": data_url}})
    if len(contents) == 1:
        return ""
    messages = [{"role": "user", "content": contents}]
    try:
        return call_glm_chat("qwen-vl-plus", messages)
    except Exception as e:
        logging.error("summarize_images_with_glm error: %s", e)
        return ""


def classify_is_bio_with_glm(summary_text: str) -> Tuple[bool, str]:
    if not summary_text:
        return False, "内容为空，无法判定为生物信息相关。"
    if not DASHSCOPE_API_KEY:
        raise HTTPException(
            status_code=500,
            detail="大模型 API Key 未设置，无法判定是否为生物相关。",
        )
    prompt = (
        "你是一名生物学/生物信息学助手。下面是一段从 PDF/图片中解析出来的内容摘要：\n\n"  # noqa: E501
        f"\"\"\"{summary_text[:3500]}\"\"\"\n\n"
        "请判断这是否属于广义的生物领域（包括基础生物、生物实验、生物信息学等），只输出 JSON："  # noqa: E501
        "如果无关，输出 {\"is_bio\": false, \"message\": \"简单中文理由\"}; "
        "如果相关，输出 {\"is_bio\": true, \"message\": \"简单中文理由\"}."
    )
    messages = [
        {"role": "system", "content": "你是一个只输出 JSON 的助手。"},
        {"role": "user", "content": prompt},
    ]
    try:
        content = call_glm_chat("qwen-plus", messages)
        data = json.loads(content)
        return bool(data.get("is_bio")), str(data.get("message", ""))
    except Exception as e:
        logging.error("classify_is_bio_with_glm error: %s", e)
        raise HTTPException(
            status_code=502,
            detail="内容分类服务异常，请稍后重试。",
        )


def generate_questions_with_glm(summary_text: str, cfg: dict) -> List[Question]:
    if not summary_text:
        raise HTTPException(status_code=400, detail="内容为空，无法生成题目。")
    if not DASHSCOPE_API_KEY:
        raise HTTPException(status_code=500, detail="大模型 API Key 未设置，无法生成题目。")
    difficulty = (cfg.get("difficulty") or "medium").lower()
    q_cfgs = cfg.get("question_types") or [{"type": "single", "count": 5, "score": 0}]
    material_snippet = summary_text[:16000]
    level_name = {
        "easy": "初中",
        "medium": "高中",
        "hard": "大学及竞赛",
    }.get(difficulty, "生物学")
    system_prompt = (
        f"你是一名{level_name}生物学/生物信息学命题教师，要为正式考试命题。"
        "上传的 PDF/图片等材料只用于限定考试范围和知识点，你生成的每一道题都应该是自包含的考试题。"
        "题干中不要出现“材料”“本材料”“该材料”“以下材料”“上述材料”“根据材料”“结合材料”等词语或提示，也不要要求学生“根据材料回答问题”。"
        "请使用贴近真实的生活场景、实验/研究情境或应用场景来引出问题，但考查的知识点必须来自给定材料。"
        "题目和解析必须使用中文，不得出现与生物学无关的背景。"
        "不要在题干或解析中使用“生物相关内容”这类空泛表述，要尽量结合材料中的具体概念或对象。"
        "不同题目的问法和句式要尽量多样化，避免重复相同的模板。"
        "在保持与材料主题一致的前提下，可以根据不同难度等级，适度结合你已有的生物学/生物信息学知识进行知识扩展，设计更有思维深度的试题。"
        "你不能输出对材料的概括或总结，只能输出试题及其解析和知识点，格式必须符合要求的 JSON。"
        "每道题需要生成：type、stem、options、answer、explanation、knowledge_point，其中 knowledge_point 应该是不超过10个字的短语，例如“光合作用与细胞器”“细胞周期调控”。"
        "请严格按照要求只输出 JSON，不要包含额外说明性文字。"
    )
    user_instruction = {
        "material": material_snippet,
        "difficulty": difficulty,
        "question_config": q_cfgs,
        "requirements": {
            "language": "zh",
            "avoid_phrases": [
                "材料",
                "本材料",
                "该材料",
                "上述材料",
                "以下材料",
                "根据材料",
                "结合材料",
                "生物相关内容",
            ],
            "diverse_question_styles": True,
            "use_contextual_scenarios": True,
            "knowledge_point_required": True,
            "difficulty_profile": {
                "easy": "围绕教材中的基础概念和直接给出的信息，考查记忆和基本理解。",
                "medium": "在材料基础上进行一到两步推理或信息整合，考查综合理解和简单应用。",
                "hard": "在材料主题范围内，结合更广的生物学/生物信息学知识设计综合性、探究性或情境应用题。",
            },
        },
        "output_schema": {
            "questions": [
                {
                    "type": "single|multiple|judge|short",
                    "stem": "string",
                    "options": ["string"],
                    "answer": "string",
                    "explanation": "string",
                    "knowledge_point": "string",
                }
            ]
        },
    }
    messages = [
        {"role": "system", "content": system_prompt},
        {
            "role": "user",
            "content": (
                "下面是材料内容和出题配置，请根据它们生成试题，并严格按照给定的 JSON 结构返回：\n"
                f"{json.dumps(user_instruction, ensure_ascii=False)}"
            ),
        },
    ]
    try:
        content = call_glm_chat("qwen-plus", messages, temperature=0.7)
        data = json.loads(content)
    except Exception as e:
        logging.error("generate_questions_with_glm error: %s", e)
        raise HTTPException(status_code=502, detail="题目生成服务异常，请稍后重试。")
    if isinstance(data, dict):
        raw_questions = data.get("questions") or []
    elif isinstance(data, list):
        raw_questions = data
    else:
        raw_questions = []
    questions: List[Question] = []
    need_counts: dict[str, int] = {}
    for qc in q_cfgs:
        q_type = str(qc.get("type", "single"))
        count = int(qc.get("count", 0) or 0)
        need_counts[q_type] = need_counts.get(q_type, 0) + count
    type_used: dict[str, int] = {k: 0 for k in need_counts}
    for item in raw_questions:
        try:
            q_type = str(item.get("type") or "single")
            if need_counts and q_type in need_counts and type_used.get(q_type, 0) >= need_counts[q_type]:
                continue
            stem = str(item.get("stem") or "").strip()
            if not stem:
                continue
            options = item.get("options") or None
            if isinstance(options, list):
                cleaned_options: List[str] = []
                for o in options:
                    s = str(o)
                    # 去掉模型可能生成的 "A. ", "B.", "C、" 等前缀，只保留真正的选项内容
                    s = re.sub(r"^[A-DＡ-Ｄ]\s*[\.．、]\s*", "", s).strip()
                    cleaned_options.append(s)
                options = cleaned_options
            else:
                options = None
            answer = str(item.get("answer") or "").strip()
            explanation = item.get("explanation")
            if explanation is not None:
                explanation = str(explanation)
            knowledge_point = item.get("knowledge_point")
            if knowledge_point is not None:
                knowledge_point = str(knowledge_point).strip() or None
                if knowledge_point and len(knowledge_point) > 10:
                    knowledge_point = knowledge_point[:10]
            score = 0
            for qc in q_cfgs:
                if str(qc.get("type", "single")) == q_type:
                    score = int(qc.get("score", 0) or 0)
                    break
            questions.append(
                Question(
                    id=str(uuid.uuid4()),
                    type=q_type,
                    stem=stem,
                    options=options,
                    answer=answer,
                    score=score,
                    explanation=explanation,
                    knowledge_point=knowledge_point,
                )
            )
            if q_type in type_used:
                type_used[q_type] = type_used.get(q_type, 0) + 1
        except Exception:
            continue
    total_needed = sum(need_counts.values()) if need_counts else 0
    if total_needed > 0 and len(questions) < total_needed:
        logging.warning(
            "generate_questions_with_glm returned %d questions, expect %d",
            len(questions),
            total_needed,
        )
        raise HTTPException(status_code=502, detail="生成的题目数量不足。")
    if not questions:
        raise HTTPException(status_code=502, detail="未能生成任何题目。")
    return questions


@app.post("/export-word")
async def export_word(
    payload: GenerateResponse,
    with_answers: bool = False,
):
    """根据前端已经生成好的题目导出 Word 文档。

    前端会把当前的 GenerateResponse 作为 JSON 发送到该接口，
    后端不再重新调用大模型，只负责排版导出。
    """
    if Document is None:
        raise HTTPException(
            status_code=500,
            detail="python-docx 未安装，请先在后端环境中执行 `pip install python-docx`。",
        )

    doc = Document()
    doc.add_heading("生物学试题", level=1)

    questions = payload.questions or []
    for idx, q in enumerate(questions, start=1):
        # 每题标题：题号 + 题型 + 分值
        header = doc.add_paragraph()
        type_label = q.type or "single"
        header_text = f"{idx}. [{type_label}] ({q.score or 0}分)"
        header.add_run(header_text).bold = True

        # 知识点短标签
        if q.knowledge_point:
            kp_para = doc.add_paragraph()
            kp_run = kp_para.add_run(f"【考点】{q.knowledge_point}")
            kp_run.italic = True

        # 题干
        stem_para = doc.add_paragraph()
        stem_para.add_run(q.stem or "")

        # 选项
        if q.options:
            for opt_idx, opt in enumerate(q.options):
                label = chr(ord("A") + opt_idx)
                opt_para = doc.add_paragraph()
                opt_para.add_run(f"{label}. {opt}")

        # 答案与解析（可选）
        if with_answers:
            ans_para = doc.add_paragraph()
            ans_para.add_run(f"【答案】{q.answer}")
            if q.explanation:
                exp_para = doc.add_paragraph()
                exp_para.add_run(f"【解析】{q.explanation}")

        # 题目之间空一行
        doc.add_paragraph("")

    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    filename = "bio_questions_with_answers.docx" if with_answers else "bio_questions_without_answers.docx"
    return StreamingResponse(
        buffer,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


def build_questions(cfg: dict) -> List[Question]:
    description = cfg.get("description") or "某一生物学主题"
    topic = description or "该材料"
    difficulty = (cfg.get("difficulty") or "medium").lower()
    if difficulty not in QUESTION_TEMPLATES:
        difficulty = "medium"

    q_cfgs = cfg.get("question_types", [])
    if not q_cfgs:
        q_cfgs = [{"type": "single", "count": 5}]

    questions: List[Question] = []
    # 记录每个难度+题型已经用到哪一个模板，保证同一难度下题目轮流使用不同表述
    template_offsets: dict[str, int] = {}
    # 记录所有已经使用过的题干，避免整份试卷中出现完全相同的题目
    used_stems: set[str] = set()

    level_templates = QUESTION_TEMPLATES[difficulty]

    for qc in q_cfgs:
        q_type = qc.get("type", "single")
        count = int(qc.get("count", 0) or 0)
        score = int(qc.get("score", 0) or 0)
        for _ in range(count):
            q_id = str(uuid.uuid4())
            templates = level_templates.get(q_type)
            key = f"{difficulty}:{q_type}"
            if templates:
                idx = template_offsets.get(key, 0)
                template = templates[idx % len(templates)]
                template_offsets[key] = idx + 1
                stem = template["stem"].format(topic=topic)
                # 如果题干已经出现过，则在末尾追加“变式”字样以保证不完全重复
                if stem in used_stems:
                    variant_idx = 1
                    alt_stem = f"{stem}（变式{variant_idx}）"
                    while alt_stem in used_stems:
                        variant_idx += 1
                        alt_stem = f"{stem}（变式{variant_idx}）"
                    stem = alt_stem
                raw_options = template.get("options")
                options = (
                    [opt.format(topic=topic) for opt in raw_options]
                    if raw_options is not None
                    else None
                )
                answer = template.get("answer")
                if answer is not None:
                    answer = answer.format(topic=topic)
                explanation = template.get("explanation")
                if explanation:
                    explanation = explanation.format(topic=topic)
            else:
                # 没有为该难度单独配置时，退化为通用的生物题目模板
                if q_type == "multiple":
                    stem = f"针对 {topic} 的研究，下列哪些属于常见的生物分析步骤？（多选）"
                    options = [
                        "获取实验数据并做预处理",
                        "识别与主题相关的基因或代谢通路",
                        "讨论与生物无关的经济现象",
                        "根据实验现象提出新的生物假设",
                    ]
                    answer = "ABD"
                    explanation = "A、B、D 与生物研究直接相关，C 无关。"
                elif q_type == "judge":
                    stem = f"判断：{topic} 的研究重点属于生物领域。"
                    options = None
                    answer = "正确"
                    explanation = f"题干背景与生物相关，故判断为正确。"
                elif q_type == "short":
                    stem = f"概述 {topic} 的关键生物学问题与潜在应用。"
                    options = None
                    answer = "示例：说明研究关注的生物对象、主要发现以及可能的实际应用方向。"
                    explanation = None
                else:
                    stem = f"关于 {topic} 的描述，下列哪项最符合生物研究目的？"
                    options = [
                        f"探究 {topic} 中涉及的生物机制",
                        "介绍文学作品的叙事结构",
                        "讨论抽象数学公式",
                        "描述与研究无关的商业案例",
                    ]
                    answer = "A"
                    explanation = f"只有选项 A 紧扣 {topic} 的生物研究目的。"
            knowledge_point = f"围绕{topic}的基础生物学概念或实验设计。"
            used_stems.add(stem)
            questions.append(
                Question(
                    id=q_id,
                    type=q_type,
                    stem=stem,
                    options=options,
                    answer=answer,
                    score=score,
                    explanation=explanation,
                    knowledge_point=knowledge_point,
                )
            )
    return questions


@app.post("/generate-questions", response_model=GenerateResponse)
async def generate_questions(
    pdf: Optional[UploadFile] = File(None),
    images: Optional[List[UploadFile]] = File(None),
    config: str = Form(...),
):
    cfg = json.loads(config)
    parts: List[str] = []
    if pdf is not None:
        # 让 parse_pdf_with_zhipu 自己抛出清晰的 HTTPException，避免静默失败
        pdf_text = parse_pdf_with_zhipu(pdf)
        if pdf_text:
            parts.append(pdf_text)
    desc = cfg.get("description") or ""
    if desc:
        parts.append(desc)
    try:
        img_summary = summarize_images_with_glm(images)
        if img_summary:
            parts.append(img_summary)
    except Exception as e:
        logging.error("summarize_images_with_glm error: %s", e)
    summary_text = "\n\n".join(parts).strip()
    if not summary_text:
        summary_text = desc
    is_bio, message = classify_is_bio_with_glm(summary_text)
    if not is_bio:
        return GenerateResponse(is_bio=False, message=message or "判定为非生物信息相关。", questions=[])
    questions = generate_questions_with_glm(summary_text, cfg)
    final_msg = message or "判定为生物信息相关，已根据材料内容生成题目。"
    return GenerateResponse(is_bio=True, message=final_msg, questions=questions)


@app.get("/")
async def root():
    if "APP_DIST_DIR" in globals():
        try:
            if isinstance(APP_DIST_DIR, Path) and APP_DIST_DIR.is_dir():
                return RedirectResponse(url="/app/", status_code=307)
        except Exception:
            pass
    return {"status": "ok"}


def main() -> None:
    uvicorn.run(app, host="0.0.0.0", port=8000)


if __name__ == "__main__":
    main()
