from fastapi import HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.jwt import authx_config, security
from app.models import UserRolesModel


def get_client_ip(request: Request) -> str:
    return request.headers.get("X-Forwarded-For", request.client.host).split(",")[0].strip()


def get_current_user_id(request: Request) -> int:
    token = request.cookies.get(authx_config.JWT_ACCESS_COOKIE_NAME)
    payload = security._decode_token(token)
    return int(payload.sub)


async def is_admin(user_id: int, session: AsyncSession):
    query = select(UserRolesModel).where(UserRolesModel.user_id == user_id)
    result = await session.execute(query)
    role = result.scalar_one_or_none()
    if not role or not role.is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")

