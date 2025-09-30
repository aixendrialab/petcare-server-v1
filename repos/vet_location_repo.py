# adapters/sqlalchemy/vet_repo.py
from __future__ import annotations

from product_kernel.repos.base import RepoBase
from sqlalchemy import select, delete
from db.models import VetLocation


class VetLocationRepo(RepoBase[VetLocation]):
    async def replace_locations(self, uid: int, locations: list[dict]):
        await self.session.execute(delete(VetLocation).where(VetLocation.user_id == uid))
        for l in locations or []:
            self.session.add(
                VetLocation(
                    user_id=uid,
                    **{
                        k: v
                        for k, v in l.items()
                        if k in {"name", "line1", "line2", "city", "lat", "lng", "hours", "is_primary"}
                    }
                )
            )
        rows = (await self.session.execute(select(VetLocation).where(VetLocation.user_id == uid))).scalars().all()
        return [ {"id": r.id, "name": r.name} for r in rows ]

