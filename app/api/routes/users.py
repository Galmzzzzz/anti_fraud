from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user_id
from app.core.jwt import security
from app.db.session import get_session
from app.models import UserDevicesModel, UserRolesModel, UsersModel


router = APIRouter(dependencies=[Depends(security.access_token_required)])


@router.get("/me")
async def get_me(request: Request, session: AsyncSession = Depends(get_session)):
    user_id = get_current_user_id(request)
    user = await session.get(UsersModel, user_id)

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    devices_query = select(UserDevicesModel).where(UserDevicesModel.user_id == user_id)
    result = await session.execute(devices_query)
    devices = result.scalars().all()
    role_query = select(UserRolesModel).where(UserRolesModel.user_id == user_id)
    role_result = await session.execute(role_query)
    role = role_result.scalar_one_or_none()
    is_admin = role.is_admin if role else False

    return {
        "id": user.id,
        "phone_number": user.phone_number,
        "balance": user.balance,
        "country": user.country,
        "ip": user.ip,
        "is_admin": is_admin,
        "devices": [
            {
                "device_id": d.device_id,
                "device": d.device,
                "user_ip": d.user_ip,
                "screen_width": d.screen_width,
                "screen_height": d.screen_height,
            }
            for d in devices
        ],
    }

