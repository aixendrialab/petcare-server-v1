from __future__ import annotations
from typing import Optional, List
from fastapi import APIRouter
from product_kernel.security.deps import PrincipalParam, require_auth
from pydantic import BaseModel, Field

from services.vet_service import VetService, VetRegisterCmd

router = APIRouter(prefix="/api/v1", tags=["vet"], dependencies=[require_auth()])
_svc = VetService()

class VetLocationIn(BaseModel):
    name: Optional[str] = None
    line1: Optional[str] = None
    line2: Optional[str] = None
    city: Optional[str] = None
    lat: Optional[float] = None
    lng: Optional[float] = None
    hours: Optional[str] = None
    is_primary: Optional[bool] = False

class VetProfileIn(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    legal_name: Optional[str] = None
    display_name: Optional[str] = None
    business_email: Optional[str] = None
    billing_email: Optional[str] = None
    billing_address: Optional[str] = None
    gstin: Optional[str] = None
    pan: Optional[str] = None
    qualifications: Optional[str] = None
    license_no: Optional[str] = None
    experience_years: Optional[int] = 0
    specialties: List[str] = Field(default_factory=list)
    visit_in_clinic: bool = True
    visit_video: bool = True
    fee_in_clinic: Optional[int] = 0
    fee_video: Optional[int] = 0
    slot_minutes: int = 15
    locations: List[VetLocationIn] = Field(default_factory=list)

@router.get("/users/vet/profile")
async def vet_profile(principal: PrincipalParam):
    return await _svc.get_profile(principal.uid) or {"profile": None, "locations": []}

@router.put("/users/vet/register")
async def vet_register(body: VetProfileIn, principal: PrincipalParam):
    payload = body.model_dump()
    cmd = VetRegisterCmd(
        name=payload.get("name"),
        email=payload.get("email"),
        profile={k: v for k, v in payload.items() if k not in {"name", "email", "locations"}},
        locations=payload.get("locations") or [],
    )
    return await _svc.register(principal.uid, cmd)
