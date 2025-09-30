from __future__ import annotations
from dataclasses import dataclass
from fastapi import HTTPException, status
import os, time, jwt  # PyJWT

from product_kernel.services.base_service import BaseService
from repos.roles_repo import RolesRepo
from repos.user_repo import UsersRepo

@dataclass
class OtpRequestCmd:
    phone: str

@dataclass
class OtpVerifyCmd:
    phone: str
    otp: str

class AuthService(BaseService):
    users: UsersRepo
    roles: RolesRepo

    async def request_otp(self, cmd: OtpRequestCmd) -> dict:
        # TODO: implement real OTP send here
        return {"ok": True}

    async def verify_otp(self, cmd: OtpVerifyCmd) -> dict:
        valid_otp = os.getenv("AUTH_VALID_OTP", "123456")
        if cmd.otp != valid_otp:
            # tests assert 400 here
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="invalid otp")

        u = await self.users.by_phone(cmd.phone)
        if not u:
            u = await self.users.create(phone=cmd.phone)
        uid = int(u["id"])

        # ensure default role exists
        await self.roles.ensure(uid, "parent")

        token = jwt.encode(
            {"uid": uid, "sub": cmd.phone, "iat": int(time.time()), "exp": int(time.time()) + 3600},
            os.getenv("AUTH_JWT_SECRET", "dev-secret"),
            algorithm="HS256",
        )

        roles = [{"role": r} for r in await self.roles.list(uid)]
        u2 = await self.users.get(uid)
        active = {"role": u2["active_role"]} if u2 and u2.get("active_role") else None

        return {
            "ok": True,
            "uid": uid,
            "phone": cmd.phone,
            "token": token,
            "type": "actual",
            "roles": roles,
            "active": active,
        }