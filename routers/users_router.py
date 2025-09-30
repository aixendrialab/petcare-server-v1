from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional, List
from product_kernel.security.deps import PrincipalParam, require_auth
from services.user_service import UserService

router = APIRouter(prefix="/api/v1", tags=["me"], dependencies=[require_auth()])
svc = UserService()

@router.get("/me")
async def me(principal: PrincipalParam):
    return await svc.me(principal.uid)

# ---------- PETS ----------

class PetsIn(BaseModel):
    pets: List[dict]

@router.get("/me/pets")
async def me_pets(principal: PrincipalParam):
    return await svc.me_pets(principal.uid)

@router.post("/me/pets")
async def post_me_pets(body: PetsIn, principal: PrincipalParam):
    return await svc.post_pets(principal.uid, body.pets)

@router.put("/me/pets")
async def put_me_pets(body: PetsIn, principal: PrincipalParam):
    return await svc.put_pets(principal.uid, body.pets)

@router.delete("/me/pets/{pet_id}")
async def delete_me_pet(pet_id: int, principal: PrincipalParam):
    return await svc.delete_pet(principal.uid, pet_id)

# ---------- ROLES & ACTIVE ----------

class RolesIn(BaseModel):
    roles: List[str]

@router.post("/me/roles")
async def post_me_roles(body: RolesIn, principal: PrincipalParam):
    return await svc.add_roles(principal.uid, body.roles)

class ActiveIn(BaseModel):
    role: str

@router.post("/me/active")
async def post_me_active(body: ActiveIn, principal: PrincipalParam):
    return await svc.set_active(principal.uid, body.role)

@router.get("/me/active")
async def me_active(principal: PrincipalParam):
    return await svc.me_active(principal.uid)
