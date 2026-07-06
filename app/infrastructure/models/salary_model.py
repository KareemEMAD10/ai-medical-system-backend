from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Float, Boolean, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from app.infrastructure.database.base import Base

class SalaryModel(Base):
    __tablename__ = "salaries"
    __table_args__ = {'extend_existing': True}
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    role = Column(String(50), nullable=False)
    base_salary = Column(Float, default=0.0)
    bonus_percent = Column(Float, default=0.0)
    per_visit_rate = Column(Float, default=0.0)
    per_service_rate = Column(Float, default=0.0)
    is_active = Column(Boolean, default=True)
    effective_from = Column(DateTime, nullable=False)
    effective_to = Column(DateTime, nullable=True)
    updated_by = Column(Integer, ForeignKey("users.id"))
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    notes = Column(Text, nullable=True)
    
    user = relationship("UserModel", foreign_keys=[user_id], back_populates="salary")
    updater = relationship("UserModel", foreign_keys=[updated_by])

class PayrollModel(Base):
    __tablename__ = "payrolls"
    __table_args__ = {'extend_existing': True}
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    month = Column(Integer, nullable=False)
    year = Column(Integer, nullable=False)
    base_amount = Column(Float, default=0.0)
    bonus_amount = Column(Float, default=0.0)
    deductions = Column(Float, default=0.0)
    net_amount = Column(Float, default=0.0)
    status = Column(String(50), default="pending")
    paid_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    notes = Column(Text, nullable=True)
    
    user = relationship("UserModel", foreign_keys=[user_id])
