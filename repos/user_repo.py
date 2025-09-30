from __future__ import annotations
from typing import Optional, Dict, Any
from sqlalchemy import select, update
from product_kernel.repos.base import RepoBase
from db.models import User

class UsersRepo(RepoBase[User]):
    async def by_phone(self, phone: str) -> Optional[Dict[str, Any]]:
        row = (await self.session.execute(select(User).where(User.phone == phone))).scalar_one_or_none()
        if not row: return None
        return {"id": row.id, "phone": row.phone, "email": row.email, "name": row.name, "active_role": row.active_role}

    async def create(self, *, phone: str, name: str | None = None, email: str | None = None) -> Dict[str, Any]:
        u = User(phone=phone, name=name, email=email)
        self.session.add(u)
        await self.session.flush()
        return {"id": u.id, "phone": u.phone, "email": u.email, "name": u.name, "active_role": u.active_role}

    async def get(self, id_: int) -> Optional[Dict[str, Any]]:
        u = await self.session.get(User, id_)
        if not u: return None
        return {"id": u.id, "phone": u.phone, "email": u.email, "name": u.name, "active_role": u.active_role}

    async def update(self, id_: int, **values) -> int:
        clean = {k: v for k, v in values.items() if v is not None}
        if not clean: return 0
        res = await self.session.execute(update(User).where(User.id == id_).values(**clean))
        return res.rowcount or 0

    async def set_active_role(self, uid: int, role: str) -> None:
        await self.session.execute(update(User).where(User.id == uid).values(active_role=role))
