# app.py
from __future__ import annotations
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from product_kernel.db.middleware import DBSessionMiddleware
from routers.health_router import router as health_router
from routers.auth_router import router as auth_router
from routers.users_router import router as users_router
from routers.parent_router import router as parent_router
from routers.vet_router import router as vet_router

def _pick_db_url() -> str:
    return (
        os.getenv("TEST_DATABASE_URL")
        or os.getenv("DATABASE_URL")
        or "postgresql+asyncpg://postgres:postgres@localhost:5432/petdb"
    )

@asynccontextmanager
async def lifespan(app: FastAPI):
    db_url = _pick_db_url()
    engine = create_async_engine(db_url, pool_pre_ping=True)
    SessionMaker: async_sessionmaker[AsyncSession] = async_sessionmaker(engine, expire_on_commit=False)
    app.state.DB_URL = db_url
    app.state.engine = engine
    app.state.async_sessionmaker = SessionMaker
    try:
        yield
    finally:
        await engine.dispose()

app = FastAPI(title="pet-app", lifespan=lifespan)

# ✅ CORS for mobile/web (Expo dev server, localhost, etc.)
# set CORS_ALLOW_ORIGINS env to a comma list (e.g. http://localhost:19006,http://127.0.0.1:19006)
origins = [o for o in os.getenv("CORS_ALLOW_ORIGINS", "*").split(",") if o]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,          # or ["*"] during dev
    allow_credentials=True,
    allow_methods=["*"],            # includes POST and answers OPTIONS
    allow_headers=["*"],            # include Authorization, Content-Type, etc.
)

app.add_middleware(DBSessionMiddleware)  # reads app.state.async_sessionmaker lazily

app.include_router(health_router)
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(parent_router)
app.include_router(vet_router)
