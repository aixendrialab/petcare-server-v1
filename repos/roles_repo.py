from __future__ import annotations
from sqlalchemy import select, update

from product_kernel.repos.base import RepoBase  # unified base pulls session from context
from db.models import UserRole

class RolesRepo(RepoBase[UserRole]):
    async def ensure(self, uid: int, role: str) -> None:
        exists = await self.session.execute(
            select(UserRole).where(UserRole.user_id == uid, UserRole.role == role)
        )
        if not exists.scalar_one_or_none():
            self.session.add(UserRole(user_id=uid, role=role))

    async def list(self, uid: int) -> list[str]:
        rows = await self.session.execute(
            select(UserRole.role).where(UserRole.user_id == uid)
        )
        return [r[0] for r in rows.all()]
