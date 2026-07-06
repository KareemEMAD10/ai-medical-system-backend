from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import Optional, Dict, Any, List
from app.infrastructure.models.financial_model import EarningRecordModel, FinancialTransactionModel

class FinancialRepository:
    def __init__(self, db: Session):
        self.db = db
    
    def create_earning(self, earning_data: Dict[str, Any]) -> EarningRecordModel:
        earning = EarningRecordModel(**earning_data)
        self.db.add(earning)
        self.db.commit()
        self.db.refresh(earning)
        return earning
    
    def get_professional_earnings(self, professional_id: int) -> List[EarningRecordModel]:
        return self.db.query(EarningRecordModel).filter(
            EarningRecordModel.professional_id == professional_id
        ).order_by(EarningRecordModel.created_at.desc()).all()
    
    def get_total_earnings(self, professional_id: int, include_withdrawn: bool = False) -> float:
        query = self.db.query(func.sum(EarningRecordModel.net_earning)).filter(
            EarningRecordModel.professional_id == professional_id
        )
        if not include_withdrawn:
            query = query.filter(EarningRecordModel.is_withdrawn == False)
        
        return query.scalar() or 0
    
    def create_transaction(self, transaction_data: Dict[str, Any]) -> FinancialTransactionModel:
        transaction = FinancialTransactionModel(**transaction_data)
        self.db.add(transaction)
        self.db.commit()
        self.db.refresh(transaction)
        return transaction
    
    def get_professional_transactions(self, professional_id: int) -> List[FinancialTransactionModel]:
        return self.db.query(FinancialTransactionModel).filter(
            FinancialTransactionModel.user_id == professional_id
        ).order_by(FinancialTransactionModel.created_at.desc()).all()
