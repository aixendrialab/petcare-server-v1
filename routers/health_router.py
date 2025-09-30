# adapters/http/health_router.py
from fastapi import APIRouter, status
from fastapi.responses import JSONResponse
from sqlalchemy import text

# <-- NEW: pull the request-scoped AsyncSession from the kernel context
from product_kernel.db.context import get_session

router = APIRouter(prefix="/api/v1", tags=["health"])

@router.get("/health", include_in_schema=False)
def health():
    return {"ok": True}

@router.get("/ready", include_in_schema=False)
async def ready():
    """
    Readiness probe: verifies DB connectivity using the request-scoped AsyncSession.
    Requires DBSessionMiddleware to be installed on the app.
    """
    try:
        session = get_session()  # request-scoped AsyncSession
        await session.execute(text("select 1"))
        return {"db": "ok"}
    except Exception as e:
        # Common cases:
        # - RuntimeError if DBSessionMiddleware isn't installed (no session in context)
        # - DB connectivity exceptions if the database is down
        return JSONResponse(
            {"db": "down", "error": str(e)},
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

@router.get("/info", include_in_schema=False)
def info():
    import os
    return {
        "name": "pet-app",
        "env": os.getenv("APP_ENV", "dev"),
        "version": os.getenv("APP_VERSION", "dev"),
    }
