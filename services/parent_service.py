from __future__ import annotations
from typing import Optional, List
from datetime import date

from product_kernel.services.base_service import BaseService
from repos.pet_repo import PetsRepo
from repos.roles_repo import RolesRepo
from repos.user_repo import UsersRepo


def _to_date(x):
    if not x: return None
    if isinstance(x, date): return x
    return date.fromisoformat(x)

class ParentService(BaseService):
    users: UsersRepo
    roles: RolesRepo
    pets:  PetsRepo

    async def register_profile(
        self, uid: int, name: Optional[str], email: Optional[str], pets: Optional[List[dict]] = None
    ) -> dict:
        await self.users.update(uid, name=name, email=email)

        if pets is not None:
            # Bulk replace is simplest & consistent with your repo
            await self.pets.replace_all(uid, pets)

        roles = [{"role": r} for r in await self.roles.list(uid)]
        u = await self.users.get(uid)
        active = {"role": u["active_role"]} if u and u.get("active_role") else None
        return {"ok": True, "roles": roles, "active": active}
