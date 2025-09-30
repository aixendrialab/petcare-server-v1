# adapters/sqlalchemy/vet_repo.py
from __future__ import annotations

from product_kernel.repos.base import RepoBase
from sqlalchemy import select, delete
from db.models import VetProfile, VetLocation


class VetProfileRepo(RepoBase[VetProfile]):
    async def get_profile(self, uid: int):
        p = (
            await self.session.execute(select(VetProfile).where(VetProfile.user_id == uid))
        ).scalar_one_or_none()
        locs = (
            await self.session.execute(select(VetLocation).where(VetLocation.user_id == uid))
        ).scalars().all()

        if not p and not locs:
            return None

        return {
            "profile": None
            if not p
            else {
                "legal_name": p.legal_name,
                "display_name": p.display_name,
                "business_email": p.business_email,
                "billing_email": p.billing_email,
                "billing_address": p.billing_address,
                "gstin": p.gstin,
                "pan": p.pan,
                "qualifications": p.qualifications,
                "license_no": p.license_no,
                "experience_years": p.experience_years,
                "specialties": (p.specialties or "").split(",") if p and p.specialties else [],
                "visit_in_clinic": p.visit_in_clinic,
                "visit_video": p.visit_video,
                "fee_in_clinic": p.fee_in_clinic,
                "fee_video": p.fee_video,
                "slot_minutes": p.slot_minutes,
            },
            "locations": [
                {
                    "id": l.id,
                    "name": l.name,
                    "line1": l.line1,
                    "line2": l.line2,
                    "city": l.city,
                    "lat": l.lat,
                    "lng": l.lng,
                    "hours": l.hours,
                    "is_primary": l.is_primary,
                }
                for l in locs
            ],
        }

    async def upsert_profile(self, uid: int, profile: dict) -> dict:
        p = (
            await self.session.execute(select(VetProfile).where(VetProfile.user_id == uid))
        ).scalar_one_or_none()
        if not p:
            p = VetProfile(user_id=uid)
            self.session.add(p)
            await self.session.flush()

        for k, v in (profile or {}).items():
            if k == "specialties" and isinstance(v, list):
                setattr(p, k, ",".join(v))
            elif hasattr(p, k):
                setattr(p, k, v)

        return await self.get_profile(uid)