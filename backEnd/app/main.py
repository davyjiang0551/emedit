from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.database import engine, Base
from app.api import patients, documents
from app.api.xml_export import router as xml_router
from app.api.templates import router as templates_router
from app.ai.router import router as ai_router

app = FastAPI(title="emEdit API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(patients.router)
app.include_router(documents.router)
app.include_router(ai_router, prefix="/api")
app.include_router(xml_router, prefix="/api")
app.include_router(templates_router, prefix="/api")


@app.on_event("startup")
async def startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


@app.get("/health")
async def health():
    return {"status": "ok"}
