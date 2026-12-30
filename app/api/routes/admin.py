from fastapi import APIRouter, Depends, Request
from sqlalchemy import func, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user_id, is_admin
from app.core.jwt import security
from app.db.session import get_session
from app.models import TransactionsModel, UsersModel


router = APIRouter(dependencies=[Depends(security.access_token_required)])


@router.get("/total_sent")
async def total_sent(request: Request, session: AsyncSession = Depends(get_session)):
    user_id = get_current_user_id(request)
    await is_admin(user_id, session)
    query = (
        select(UsersModel.phone_number, func.sum(TransactionsModel.sum).label("total_sent"))
        .join(TransactionsModel, TransactionsModel.sender_id == UsersModel.id)
        .group_by(UsersModel.id)
    )
    result = await session.execute(query)
    rows = result.all()
    return [{"phone_number": phone, "total_sent": total or 0} for phone, total in rows]


@router.delete("/fraud_reports")
async def delete_fraud_reports(request: Request, session: AsyncSession = Depends(get_session)):
    user_id = get_current_user_id(request)
    await is_admin(user_id, session)
    try:
        await session.execute(text("DELETE FROM fraud_reports"))
        await session.commit()
        return {"status": "success", "message": "All fraud reports deleted."}
    except SQLAlchemyError as e:
        await session.rollback()
        return {"status": "error", "message": f"Failed to delete fraud reports: {str(e)}"}

