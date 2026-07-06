from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Float, Boolean, Enum as SQLEnum, Text
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.infrastructure.database.base import Base

class TransactionTypeEnum(enum.Enum):
    CREDIT = "credit"
    DEBIT = "debit"

class TransactionStatusEnum(enum.Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    REFUNDED = "refunded"

class FinancialTransactionModel(Base):
    __tablename__ = "financial_transactions"
    
    id = Column(Integer, primary_key=True)
    account_type = Column(String(50), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    transaction_type = Column(SQLEnum(TransactionTypeEnum), nullable=False)
    amount = Column(Float, nullable=False)
    description = Column(Text)
    patient_id = Column(Integer, ForeignKey("users.id"))
    reference_id = Column(Integer)
    status = Column(SQLEnum(TransactionStatusEnum), default=TransactionStatusEnum.PENDING)
    payment_method = Column(String(50))
    created_at = Column(DateTime, default=datetime.utcnow)
    
    user = relationship("UserModel", foreign_keys=[user_id])

class EarningRecordModel(Base):
    __tablename__ = "earning_records"
    
    id = Column(Integer, primary_key=True)
    professional_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    professional_role = Column(String(50), nullable=False)
    service_type = Column(String(100), nullable=False)
    patient_id = Column(Integer, ForeignKey("users.id"))
    amount = Column(Float, nullable=False)
    commission_percent = Column(Float, default=0.0)
    net_earning = Column(Float, nullable=False)
    is_withdrawn = Column(Boolean, default=False)
    withdrawn_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Fixed relationship - specify foreign_keys explicitly
    professional = relationship(
        "UserModel", 
        foreign_keys=[professional_id],
        back_populates="earnings"
    )
