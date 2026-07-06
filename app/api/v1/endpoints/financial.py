from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List
from app.core.security import get_current_user, check_admin
from app.infrastructure.database.session import get_db
from app.infrastructure.models.user_model import UserModel
from app.infrastructure.models.financial_model import EarningRecordModel
from app.api.v1.schemas.financial_schemas import EarningResponse

router = APIRouter(prefix="/financial", tags=["Financial"])

@router.get("/my-earnings", response_model=List[EarningResponse])
def get_my_earnings(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    earnings = db.query(EarningRecordModel).filter(
        EarningRecordModel.professional_id == current_user.id
    ).order_by(EarningRecordModel.created_at.desc()).all()
    return earnings

@router.get("/total-earnings")
def get_total_earnings(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    total = db.query(func.sum(EarningRecordModel.net_earning)).filter(
        EarningRecordModel.professional_id == current_user.id,
        EarningRecordModel.is_withdrawn == False
    ).scalar() or 0
    
    return {"total_earnings": float(total)}

@router.post("/withdraw")
def request_withdrawal(
    amount: float,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    total = db.query(func.sum(EarningRecordModel.net_earning)).filter(
        EarningRecordModel.professional_id == current_user.id,
        EarningRecordModel.is_withdrawn == False
    ).scalar() or 0
    
    if amount > total:
        raise HTTPException(status_code=400, detail="Insufficient balance")
    
    return {"message": "Withdrawal request submitted", "amount": amount}

@router.get("/admin/all-earnings")
def get_all_earnings(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    earnings = db.query(EarningRecordModel).all()
    total = sum(e.net_earning for e in earnings)
    return {"total_system_earnings": total, "count": len(earnings)}
