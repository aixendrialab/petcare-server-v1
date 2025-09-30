# adapters/sqlalchemy/pet_repo.py
from __future__ import annotations

from product_kernel.repos.base import RepoBase
from sqlalchemy import select, delete
from db.models import Pet


class PetsRepo(RepoBase[Pet]):
    async def list_for_user(self, uid: int) -> list[dict]:
        rows = (
            await self.session.execute(select(Pet).where(Pet.user_id == uid))
        ).scalars().all()
        return [
            {
                "id": r.id,
                "name": r.name,
                "breed": r.breed,
                "gender": r.gender,
                "vaccine_status": r.vaccine_status,
                "rewards": r.rewards,
                "picture_uri": r.picture_uri,
            }
            for r in rows
        ]

    async def replace_all(self, uid: int, pets: list[dict]) -> None:
        await self.session.execute(delete(Pet).where(Pet.user_id == uid))
        for p in pets or []:
            self.session.add(
                Pet(
                    user_id=uid,
                    name=p.get("name"),
                    breed=p.get("breed"),
                    gender=p.get("gender"),
                    vaccine_status=p.get("vaccine_status"),
                    rewards=p.get("rewards"),
                    picture_uri=p.get("picture_uri"),
                )
            )
