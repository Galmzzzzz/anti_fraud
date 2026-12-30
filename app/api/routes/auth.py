import random

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import load_only

from app.api.deps import get_client_ip
from app.core.jwt import authx_config, security
from app.core.password import hash_password, verify_password
from app.db.session import SessionDep, get_session
from app.models import UserDevicesModel, UserRolesModel, UsersModel
from app.schemas import Login, Register


router = APIRouter()


@router.post("/register")
async def register(credential: Register, request: Request, session: SessionDep):
    real_ip = get_client_ip(request)
    countries = ["KZ", "RU", "US", "GB", "CN"]
    country = random.choice(countries)
    hashed_password = hash_password(credential.password)
    user = UsersModel(
        phone_number=credential.phone_number,
        balance=1000,
        password=hashed_password,
        ip=real_ip,
        country=country,
    )
    session.add(user)
    await session.flush()
    role = UserRolesModel(user_id=user.id, is_admin=False)
    session.add(role)
    await session.commit()
    return {"status": "success"}


@router.post("/login")
async def login(
    credential: Login,
    response: Response,
    request: Request,
    session: AsyncSession = Depends(get_session),
):
    async with session.begin():
        query = select(UsersModel).options(load_only(UsersModel.password, UsersModel.id)).where(
            UsersModel.phone_number == credential.phone_number
        )
        result = await session.execute(query)
        user = result.scalars().first()

        if not user or not verify_password(user.password, credential.password):
            raise HTTPException(status_code=401, detail="incorrect username or password")

        token = security.create_access_token(uid=str(user.id))
        real_ip = get_client_ip(request)

        device_query = select(UserDevicesModel).where(
            UserDevicesModel.device == credential.device,
            UserDevicesModel.user_id == user.id,
        )
        device_result = await session.execute(device_query)
        existing_device = device_result.scalars().first()

        if not existing_device:
            new_device = UserDevicesModel(
                device=credential.device[:255],
                user_ip=real_ip,
                user_id=user.id,
                screen_width=credential.screen_width,
                screen_height=credential.screen_height,
            )
            session.add(new_device)
            await session.flush()
            await session.refresh(new_device)
            device_id = new_device.device_id
        else:
            existing_device.user_ip = real_ip
            existing_device.screen_width = credential.screen_width
            existing_device.screen_height = credential.screen_height
            session.add(existing_device)
            await session.flush()
            device_id = existing_device.device_id

    response.set_cookie(
        key=authx_config.JWT_ACCESS_COOKIE_NAME,
        value=token,
        httponly=True,
        secure=False,
        samesite="Lax",
        max_age=3600,
    )
    response.set_cookie(
        "device_id",
        str(device_id),
        httponly=True,
        secure=False,
        max_age=60 * 60 * 24 * 365,
    )

    return {"access_token": token, "device_id": device_id}


@router.post("/logout")
async def logout(response: Response):
    response.delete_cookie(key=authx_config.JWT_ACCESS_COOKIE_NAME)
    response.delete_cookie(key="device_id")
    return {"status": "success", "message": "Logged out successfully"}

