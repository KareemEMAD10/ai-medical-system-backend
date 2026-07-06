from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Float, Boolean, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from app.infrastructure.database.base import Base

class PaymentModel(Base):
    __tablename__ = "payments"
    __table_args__ = {'extend_existing': True}
    
    id = Column(Integer, primary_key=True)
    patient_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    service_type = Column(String(50), nullable=False)  # lab, radiology, pharmacy
    service_id = Column(Integer, nullable=False)  # ID of the request
    amount = Column(Float, nullable=False)
    status = Column(String(50), default="pending")  # pending, completed, failed
    payment_method = Column(String(50), default="cash")
    paid_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    patient = relationship("UserModel", foreign_keys=[patient_id])
