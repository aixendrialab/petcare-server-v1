from __future__ import annotations
from typing import Optional, List

from fastapi import APIRouter, HTTPException
from product_kernel.security.deps import PrincipalParam, require_auth
from pydantic import BaseModel
from services.parent_service import ParentService

router = APIRouter(prefix="/api/v1/users", tags=["users"], dependencies=[require_auth()])
_svc = ParentService()

class RegisterIn(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    pets: List[dict] = []

@router.post("/register")
async def register_user(body: RegisterIn, principal: PrincipalParam):
    if body.name is None and body.email is None and not body.pets:
        raise HTTPException(status_code=400, detail="name/email/pets required")
    return await _svc.register_profile(principal.uid, name=body.name, email=body.email, pets=body.pets or [])
