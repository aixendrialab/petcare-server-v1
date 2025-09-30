from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from services.auth_service import AuthService, OtpVerifyCmd

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])
svc = AuthService()

class OtpRequestIn(BaseModel):
    phone: str

class OtpVerifyIn(BaseModel):
    phone: str
    otp: str

@router.post("/otp/request")
async def otp_request(body: OtpRequestIn):
    return await svc.request_otp(body)  # or OtpRequestCmd(phone=body.phone)

@router.post("/otp/verify")
async def otp_verify(body: OtpVerifyIn):
    if not body.phone or not body.otp:
        raise HTTPException(status_code=400, detail="invalid OTP")
    # AuthService returns {"ok", "uid", "phone", "token", "type"}
    return await svc.verify_otp(OtpVerifyCmd(phone=body.phone, otp=body.otp))


from product_kernel.security.deps import PrincipalParam, require_auth
from services.user_service import UserService
_user_svc = UserService()

@router.get("/me", dependencies=[require_auth()])
async def auth_me(principal: PrincipalParam):
    return await _user_svc.me(principal.uid)
