from sqlalchemy.orm import Session
from sqlalchemy import func
from app.infrastructure.models.financial_model import EarningRecordModel, FinancialTransactionModel

class FinancialService:
    def __init__(self, db: Session):
        self.db = db
    
    def get_professional_earnings(self, professional_id: int) -> list:
        earnings = self.db.query(EarningRecordModel).filter(
            EarningRecordModel.professional_id == professional_id
        ).order_by(EarningRecordModel.created_at.desc()).all()
        return earnings
    
    def get_total_earnings(self, professional_id: int) -> float:
        total = self.db.query(func.sum(EarningRecordModel.net_earning)).filter(
            EarningRecordModel.professional_id == professional_id,
            EarningRecordModel.is_withdrawn == False
        ).scalar() or 0
        return float(total)
    
    def create_earning_record(self, earning_data: dict) -> EarningRecordModel:
        new_earning = EarningRecordModel(
            professional_id=earning_data['professional_id'],
            professional_role=earning_data['professional_role'],
            service_type=earning_data['service_type'],
            patient_id=earning_data.get('patient_id'),
            amount=earning_data['amount'],
            commission_percent=earning_data['commission_percent'],
            net_earning=earning_data['net_earning']
        )
        
        self.db.add(new_earning)
        self.db.commit()
        self.db.refresh(new_earning)
        return new_earning
