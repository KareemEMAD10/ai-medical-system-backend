from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime
from app.infrastructure.models.financial_model import EarningRecordModel

class EarningService:
    def __init__(self, db: Session):
        self.db = db
    
    def get_earning_summary(self, professional_id: int) -> dict:
        total_earned = self.db.query(func.sum(EarningRecordModel.net_earning)).filter(
            EarningRecordModel.professional_id == professional_id
        ).scalar() or 0
        
        pending_withdrawal = self.db.query(func.sum(EarningRecordModel.net_earning)).filter(
            EarningRecordModel.professional_id == professional_id,
            EarningRecordModel.is_withdrawn == False
        ).scalar() or 0
        
        withdrawn = self.db.query(func.sum(EarningRecordModel.net_earning)).filter(
            EarningRecordModel.professional_id == professional_id,
            EarningRecordModel.is_withdrawn == True
        ).scalar() or 0
        
        return {
            "total_earned": float(total_earned),
            "pending_withdrawal": float(pending_withdrawal),
            "withdrawn": float(withdrawn)
        }
    
    def request_withdrawal(self, professional_id: int, amount: float) -> dict:
        total = self.db.query(func.sum(EarningRecordModel.net_earning)).filter(
            EarningRecordModel.professional_id == professional_id,
            EarningRecordModel.is_withdrawn == False
        ).scalar() or 0
        
        if amount > total:
            raise ValueError("Insufficient balance")
        
        return {
            "message": "Withdrawal request submitted",
            "amount": amount,
            "remaining_balance": total - amount
        }
