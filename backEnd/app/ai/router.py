import asyncio
import json
import os
from pathlib import Path
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.ai.providers import get_provider
from app.core.config import settings

router = APIRouter(prefix="/ai", tags=["ai"])

PROMPTS_PATH = Path(__file__).parent.parent.parent / "config" / "aitip.json"
TEST_XML_DIR = Path(__file__).parent.parent.parent.parent / "testXML"

SYSTEM_QC = """你是一名电子病历质控专家，负责检查病历内容的医学合理性和逻辑一致性。
检查以下问题：
1. 各节点之间是否存在逻辑冲突（如主诉与诊断矛盾）
2. 内容是否符合医学常识
3. 前后描述是否一致

以 JSON 数组格式返回问题列表，每个问题包含：
- nodeId: 有问题的节点ID
- issue: 问题描述
- suggestion: 修改建议

如果没有问题，返回空数组 []。只返回 JSON，不要其他文字。"""


def load_prompts() -> dict:
    with open(PROMPTS_PATH, encoding="utf-8") as f:
        return json.load(f)


class Section(BaseModel):
    key: str
    content: str


class PatientInfo(BaseModel):
    name: str
    gender: str
    age: str
    encounterId: str


class EnhanceAllRequest(BaseModel):
    sections: list[Section]
    patient_info: PatientInfo | None = None


class EnhanceSectionRequest(BaseModel):
    sections: list[Section]
    target_key: str


class GenerateSectionRequest(BaseModel):
    section_name: str
    patient_name: str
    patient_gender: str
    patient_age: str
    encounter_id: str
    all_sections: list[Section] = []


class QCRequest(BaseModel):
    content: dict


def build_sections_text(sections: list, patient_info: PatientInfo | None = None) -> str:
    parts = []
    if patient_info:
        parts.append(
            f"【患者信息】\n"
            f"姓名：{patient_info.name}\n"
            f"性别：{patient_info.gender}\n"
            f"年龄：{patient_info.age}\n"
            f"就诊号：{patient_info.encounterId}"
        )
    parts.extend(f"【{s.key}】\n{s.content}" for s in sections)
    return "\n\n".join(parts)


@router.post("/enhance/all")
async def enhance_all(req: EnhanceAllRequest):
    """
    两轮调用：
    第一轮 - 将病历整体传给大模型，获取整体理解摘要
    第二轮 - 并发地逐节点完善，每次调用携带全文 + 摘要 + 目标节点
    """
    prompts = load_prompts()
    provider = get_provider()
    sections_text = build_sections_text(req.sections, req.patient_info)

    # 第一轮：整体理解
    understand_cfg = prompts["understand"]
    summary = await provider.complete(
        [
            {"role": "system", "content": understand_cfg["system"]},
            {"role": "user", "content": understand_cfg["user_template"].replace("{sections_text}", sections_text)},
        ],
        temperature=settings.ai_enhance_temperature,
        max_tokens=800,
    )

    # 第二轮：并发完善每个节点
    enhance_cfg = prompts["enhance_section"]

    async def enhance_one(section: Section) -> dict:
        user_msg = (
            enhance_cfg["user_template"]
            .replace("{sections_text}", sections_text)
            .replace("{summary}", summary)
            .replace("{target_key}", section.key)
        )
        result = await provider.complete(
            [
                {"role": "system", "content": enhance_cfg["system"]},
                {"role": "user", "content": user_msg},
            ],
            temperature=settings.ai_enhance_temperature,
            max_tokens=settings.ai_enhance_max_tokens,
        )
        try:
            data = json.loads(result)
            return {"key": data["key"], "content": data["content"]}
        except (json.JSONDecodeError, KeyError):
            # 解析失败时保留原内容
            return {"key": section.key, "content": section.content}

    results = await asyncio.gather(*[enhance_one(s) for s in req.sections])
    sections_out = list(results)

    # 调试：将发送内容和返回结果写入 testXML/ailog.xml
    _write_ailog(sections_text, summary, sections_out, req.patient_info)

    return {"sections": sections_out}


def _write_ailog(sections_text: str, summary: str, results: list, patient_info: PatientInfo | None) -> None:
    os.makedirs(TEST_XML_DIR, exist_ok=True)

    patient_xml = ""
    if patient_info:
        patient_xml = (
            "  <patient_info>\n"
            f"    <name>{patient_info.name}</name>\n"
            f"    <gender>{patient_info.gender}</gender>\n"
            f"    <age>{patient_info.age}</age>\n"
            f"    <encounterId>{patient_info.encounterId}</encounterId>\n"
            "  </patient_info>\n"
        )

    results_xml = "\n".join(
        f"  <section key=\"{r['key']}\">\n    <content>{r['content']}</content>\n  </section>"
        for r in results
    )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        "<ailog>\n"
        f"{patient_xml}"
        "  <request>\n"
        f"    <sections_text><![CDATA[{sections_text}]]></sections_text>\n"
        "  </request>\n"
        "  <round1_summary>\n"
        f"    <![CDATA[{summary}]]>\n"
        "  </round1_summary>\n"
        "  <round2_results>\n"
        f"{results_xml}\n"
        "  </round2_results>\n"
        "</ailog>\n"
    )
    (TEST_XML_DIR / "ailog.xml").write_text(xml, encoding="utf-8")


@router.post("/enhance/section")
async def enhance_section(req: EnhanceSectionRequest):
    """单节点完善：基于全病历上下文，仅完善指定分段（无摘要轮）"""
    prompts = load_prompts()
    enhance_cfg = prompts["enhance_section"]
    sections_text = build_sections_text(req.sections)
    user_msg = (
        enhance_cfg["user_template"]
        .replace("{sections_text}", sections_text)
        .replace("{summary}", "")
        .replace("{target_key}", req.target_key)
    )

    provider = get_provider()
    result = await provider.complete(
        [
            {"role": "system", "content": enhance_cfg["system"]},
            {"role": "user", "content": user_msg},
        ],
        temperature=settings.ai_enhance_temperature,
        max_tokens=settings.ai_enhance_max_tokens,
    )
    try:
        data = json.loads(result)
        return {"key": data["key"], "content": data["content"]}
    except (json.JSONDecodeError, KeyError):
        raise HTTPException(status_code=502, detail="大模型返回格式异常")


@router.post("/generate")
async def generate_section(req: GenerateSectionRequest):
    """
    单节点 AI 生成：门诊-单节点策略
    主诉节点不允许被修改，直接返回原内容。
    """
    # 主诉节点受保护，AI 不允许修改
    if req.section_name == "主诉":
        original = next((s.content for s in req.all_sections if s.key == "主诉"), "")
        return {"content": original}

    prompts = load_prompts()
    enhance_cfg = prompts["enhance_section"]
    provider = get_provider()

    # 构建患者信息
    patient_info = PatientInfo(
        name=req.patient_name,
        gender=req.patient_gender,
        age=req.patient_age,
        encounterId=req.encounter_id,
    )

    # 构建病历上下文
    sections_text = build_sections_text(req.all_sections, patient_info)

    # 调用 AI（单轮，不生成摘要）
    user_msg = (
        enhance_cfg["user_template"]
        .replace("{sections_text}", sections_text)
        .replace("{summary}", "")
        .replace("{target_key}", req.section_name)
    )

    result = await provider.complete(
        [
            {"role": "system", "content": enhance_cfg["system"]},
            {"role": "user", "content": user_msg},
        ],
        temperature=settings.ai_enhance_temperature,
        max_tokens=settings.ai_enhance_max_tokens,
    )

    try:
        data = json.loads(result)
        return {"content": data["content"]}
    except (json.JSONDecodeError, KeyError):
        raise HTTPException(status_code=502, detail="AI 返回格式异常")


@router.post("/qc/check")
async def qc_check(req: QCRequest):
    provider = get_provider()
    content_text = json.dumps(req.content, ensure_ascii=False, indent=2)
    messages = [
        {"role": "system", "content": SYSTEM_QC},
        {"role": "user", "content": f"请检查以下病历内容：\n\n{content_text}"},
    ]
    result = await provider.complete(
        messages,
        temperature=settings.ai_qc_temperature,
        max_tokens=settings.ai_qc_max_tokens,
    )
    try:
        issues = json.loads(result)
    except json.JSONDecodeError:
        issues = []
    return {"issues": issues}
