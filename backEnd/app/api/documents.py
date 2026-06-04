from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Any
from datetime import datetime
from app.core.database import get_db
from app.models.models import Document, DocumentVersion, Encounter

router = APIRouter(prefix="/documents", tags=["documents"])


class DocumentSave(BaseModel):
    content: dict[str, Any]
    doctor_id: str


class DocumentOut(BaseModel):
    id: str
    encounter_id: str
    patient_id: str
    content: dict[str, Any]
    version: int
    status: str
    updated_at: datetime

    model_config = {"from_attributes": True}


@router.get("/{document_id}", response_model=DocumentOut)
async def get_document(document_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Document).where(Document.id == document_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


@router.put("/{document_id}", response_model=DocumentOut)
async def save_document(document_id: str, data: DocumentSave, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Document).where(Document.id == document_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    # 保存历史版本
    version_snapshot = DocumentVersion(
        document_id=doc.id,
        version=doc.version,
        content=doc.content,
        changed_by=data.doctor_id,
    )
    db.add(version_snapshot)

    # 更新当前版本
    doc.content = data.content
    doc.version += 1
    doc.updated_at = datetime.utcnow()

    await db.commit()
    await db.refresh(doc)
    return doc


@router.post("/{document_id}/submit", response_model=DocumentOut)
async def submit_document(document_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Document).where(Document.id == document_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    doc.status = "submitted"
    await db.commit()
    await db.refresh(doc)
    return doc
