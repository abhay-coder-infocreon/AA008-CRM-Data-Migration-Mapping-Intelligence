import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes.migration_routes import router

app = FastAPI(
    title="CRM Data Migration Mapping Intelligence",
    description="Deterministic, explainable CRM schema mapping MVP. No production migration writes.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv(
        "CRM_ALLOWED_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,"
        "http://localhost:4173,http://127.0.0.1:4173",
    ).split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok"}


app.include_router(router)
