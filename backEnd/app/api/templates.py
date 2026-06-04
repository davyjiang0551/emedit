from fastapi import APIRouter, HTTPException
import json
import os
from functools import lru_cache

router = APIRouter(prefix="/templates", tags=["templates"])

TEMPLATES_PATH = os.path.join(os.path.dirname(__file__), "../../config/emr_templates.json")


@lru_cache(maxsize=1)
def _load_templates() -> dict:
    with open(TEMPLATES_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


@router.get("")
async def list_templates():
    """获取所有病历类型列表（简要信息）"""
    data = _load_templates()
    return {
        "templates": [
            {"id": t["id"], "name": t["name"], "code": t["code"]}
            for t in data["templates"]
        ]
    }


@router.get("/{template_id}")
async def get_template(template_id: str):
    """获取指定病历类型的完整节点配置"""
    data = _load_templates()
    for t in data["templates"]:
        if t["id"] == template_id:
            return t
    raise HTTPException(status_code=404, detail=f"Template '{template_id}' not found")
