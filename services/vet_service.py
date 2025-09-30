from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any

from product_kernel.services.base_service import BaseService
from repos.user_repo import UsersRepo
from repos.vet_location_repo import VetLocationRepo
from repos.vet_profile_repo import VetProfileRepo
from repos.roles_repo import RolesRepo  # ensure this import is available


@dataclass
class VetRegisterCmd:
    # convenience fields for updating Users table too
    name: Optional[str] = None
    email: Optional[str] = None
    # profile fields for VetProfile table (already normalized by router)
    profile: Dict[str, Any] = field(default_factory=dict)
    # locations array for VetLocation table
    locations: List[Dict[str, Any]] = field(default_factory=list)


class VetService(BaseService):
    vets: VetProfileRepo
    vet_locs: VetLocationRepo
    users: UsersRepo
    roles: RolesRepo

    async def get_profile(self, uid: int) -> Optional[dict]:
        return await self.vets.get_profile(uid)

    async def register(self, uid: int, cmd: VetRegisterCmd) -> dict:
        """
        Upsert vet profile + locations, ensure role=vet, set active=vet, and
        return a response that includes 'active' (and roles for convenience).
        """
        # 1) Optionally update user's basic name/email
        if cmd.name is not None or cmd.email is not None:
            await self.users.update(uid, name=cmd.name, email=cmd.email)

        # 2) Upsert vet profile (root)
        data = await self.vets.upsert_profile(uid, cmd.profile or {})

        # 3) Replace locations (owned children)
        if cmd.locations is not None:
            data["locations"] = await self.vet_locs.replace_locations(uid, cmd.locations)

        # 4) Ensure vet role and set active context = vet
        await self.roles.ensure(uid, "vet")
        await self.users.set_active_role(uid, "vet")

        # 5) Compose response envelope fields
        data["active"] = {"role": "vet"}
        data["roles"]  = [{"role": r} for r in await self.roles.list(uid)]

        return data
