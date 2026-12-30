from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from authx.exceptions import JWTDecodeError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_client_ip, get_current_user_id
from app.core.config import settings
from app.core.jwt import authx_config, security
from app.db.session import get_session
from app.models import FraudReportsModel, TransactionsModel, UsersModel
from app.schemas import Transaction
from app.services.fraud import check_fraud


router = APIRouter(dependencies=[Depends(security.access_token_required)])


@router.post("/transaction")
async def transaction(data: Transaction, request: Request, session: AsyncSession = Depends(get_session)):
    response = JSONResponse(content={})
    token = request.cookies.get(settings.jwt_access_cookie_name)
    if not token:
        return JSONResponse(status_code=401, content={"detail": "Token missing"})
    try:
        payload = security._decode_token(token)
        sender_id = int(payload.sub)
    except JWTDecodeError:
        response = JSONResponse(status_code=401, content={"detail": "Token expired or invalid"})
        response.delete_cookie(key=settings.jwt_access_cookie_name)
        response.delete_cookie(key="device_id")
        return response

    device_id = request.cookies.get("device_id")
    if not device_id:
        raise HTTPException(status_code=400, detail="device_id cookie missing")
    device_id = int(device_id)

    real_ip = get_client_ip(request)
    sender = await session.get(UsersModel, sender_id, with_for_update=True)
    if not sender:
        raise HTTPException(status_code=404, detail="Sender not found")

    query = select(UsersModel).where(UsersModel.phone_number == data.receiver)
    result = await session.execute(query)
    receiver = result.scalars().first()

    if not receiver:
        raise HTTPException(status_code=404, detail="Receiver not found")

    receiver_data = await session.get(UsersModel, receiver.id, with_for_update=True)

    is_fraud = await check_fraud(sender, data.sum, device_id, real_ip, session)

    if is_fraud:
        tx = TransactionsModel(
            sender_id=sender.id,
            receiver_id=receiver.id,
            sum=data.sum,
            status="blocked",
            is_fraud=True,
            device_id=device_id,
            user_ip=real_ip,
        )
        session.add(tx)
        await session.flush()
        fraud_report = FraudReportsModel(
            transaction_id=tx.id,
            user_id=sender.id,
            reason="ML model flagged transaction as fraud",
            status="open",
        )
        session.add(fraud_report)
        await session.commit()
        return {"status": "blocked", "reason": "fraud_detected"}

    if sender.balance < data.sum:
        raise HTTPException(status_code=400, detail="Insufficient balance")

    sender.balance -= data.sum
    receiver_data.balance += data.sum

    tx = TransactionsModel(
        sender_id=sender.id,
        receiver_id=receiver.id,
        sum=data.sum,
        status="success",
        is_fraud=False,
        device_id=device_id,
        user_ip=real_ip,
    )
    session.add(tx)
    await session.commit()

    return {"status": "success"}


@router.get("/get_transactions")
async def get_transactions(
    request: Request,
    session: AsyncSession = Depends(get_session),
    limit: int = Query(50, gt=0, le=100),
    offset: int = Query(0, ge=0),
):
    user_id = get_current_user_id(request)
    query = (
        select(TransactionsModel)
        .where((TransactionsModel.sender_id == user_id) | (TransactionsModel.receiver_id == user_id))
        .order_by(TransactionsModel.id.desc())
        .limit(limit)
        .offset(offset)
    )
    result = await session.execute(query)
    txs = result.scalars().all()
    return [
        {
            "id": tx.id,
            "sender_id": tx.sender_id,
            "receiver_id": tx.receiver_id,
            "sum": tx.sum,
            "status": tx.status,
            "is_fraud": tx.is_fraud,
            "device_id": tx.device_id,
            "user_ip": tx.user_ip,
            "direction": "sent" if tx.sender_id == user_id else "received",
        }
        for tx in txs
    ]

