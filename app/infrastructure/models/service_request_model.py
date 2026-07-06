from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Float, Boolean, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from app.infrastructure.database.base import Base

class ServiceRequestModel(Base):
    __tablename__ = "service_requests"
    __table_args__ = {'extend_existing': True}
    
    id = Column(Integer, primary_key=True)
    patient_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    doctor_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    provider_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # lab_tech/radiology_tech/pharmacist
    service_type = Column(String(50), nullable=False)  # lab, radiology, pharmacy
    service_details = Column(Text, nullable=False)  # JSON string of details
    status = Column(String(50), default="pending")  # pending, paid, in_progress, completed, delivered
    result = Column(Text, nullable=True)  # result for lab/radiology
    payment_id = Column(Integer, ForeignKey("payments.id"), nullable=True)
    amount = Column(Float, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    
    patient = relationship("UserModel", foreign_keys=[patient_id])
    doctor = relationship("UserModel", foreign_keys=[doctor_id])
    provider = relationship("UserModel", foreign_keys=[provider_id])
    payment = relationship("PaymentModel", foreign_keys=[payment_id])
