import json
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from app.ai.providers import get_provider

router = APIRouter(prefix="/ai", tags=["ai"])

SYSTEM_COMPLETE = "你是一名专业的病历书写助手，根据医生提供的主诉内容，生成规范的现病史草稿。语言简洁专业，符合中国电子病历书写规范。"

SYSTEM_QC = """你是一名电子病历质控专家，负责检查病历内容的医学合理性和逻辑一致性。
检查以下问题：
1. 各节点之间是否存在逻辑冲突（如主诉与诊断矛盾）
2. 内容是否符合医学常识
3. 前后描述是否一致

以 JSON 数组格式返回问题列表，每个问题包含：
- nodeId: 有问题的节点ID（如 chief_complaint、present_illness、diagnosis 等）
- issue: 问题描述
- suggestion: 修改建议

如果没有问题，返回空数组 []。只返回 JSON，不要其他文字。"""


class CompleteRequest(BaseModel):
    chief_complaint: str


class QCRequest(BaseModel):
    content: dict


@router.post("/complete/stream")
async def complete_stream(req: CompleteRequest):
    provider = get_provider()
    messages = [
        {"role": "system", "content": SYSTEM_COMPLETE},
        {"role": "user", "content": f"主诉：{req.chief_complaint}\n\n请生成现病史草稿："},
    ]

    async def event_stream():
        async for chunk in provider.complete_stream(messages, temperature=0.7, max_tokens=1000):
            yield f"data: {json.dumps({'delta': chunk}, ensure_ascii=False)}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.post("/qc/check")
async def qc_check(req: QCRequest):
    provider = get_provider()
    content_text = json.dumps(req.content, ensure_ascii=False, indent=2)
    messages = [
        {"role": "system", "content": SYSTEM_QC},
        {"role": "user", "content": f"请检查以下病历内容：\n\n{content_text}"},
    ]
    result = await provider.complete(messages, temperature=0.3, max_tokens=2000)
    try:
        issues = json.loads(result)
    except json.JSONDecodeError:
        issues = []
    return {"issues": issues}
