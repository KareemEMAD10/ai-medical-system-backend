from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Float, Boolean, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from app.infrastructure.database.base import Base

class ServicePriceModel(Base):
    __tablename__ = "service_prices"
    __table_args__ = {'extend_existing': True}
    
    id = Column(Integer, primary_key=True)
    role = Column(String(50), nullable=False)
    service_type = Column(String(100), nullable=False)
    base_price = Column(Float, default=0.0)
    admin_commission_percent = Column(Float, default=10.0)
    professional_commission_percent = Column(Float, default=90.0)
    is_active = Column(Boolean, default=True)
    updated_by = Column(Integer, ForeignKey("users.id"))
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    updater = relationship("UserModel", foreign_keys=[updated_by], back_populates="prices_updated")

class PrescriptionModel(Base):
    __tablename__ = "prescriptions"
    __table_args__ = {'extend_existing': True}
    
    id = Column(Integer, primary_key=True)
    patient_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    doctor_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    pharmacist_id = Column(Integer, ForeignKey("users.id"))
    medications = Column(Text, nullable=False)
    instructions = Column(Text)
    status = Column(String(50), default="pending")
    total_amount = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    dispensed_at = Column(DateTime)
    
    patient = relationship("UserModel", foreign_keys=[patient_id], back_populates="prescriptions_as_patient")
    doctor = relationship("UserModel", foreign_keys=[doctor_id], back_populates="prescriptions_as_doctor")
    pharmacist = relationship("UserModel", foreign_keys=[pharmacist_id])

class LabRequestModel(Base):
    __tablename__ = "lab_requests"
    __table_args__ = {'extend_existing': True}
    
    id = Column(Integer, primary_key=True)
    patient_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    doctor_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    lab_tech_id = Column(Integer, ForeignKey("users.id"))
    test_type = Column(String(100), nullable=False)
    test_name = Column(String(200), nullable=False)
    description = Column(Text)
    status = Column(String(50), default="pending")
    result = Column(Text)
    total_amount = Column(Float, default=0.0)
    amount = Column(Float, default=0.0)  # إضافة حقل amount ليتوافق مع الـ Frontend
    requested_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime)
    
    patient = relationship("UserModel", foreign_keys=[patient_id])
    doctor = relationship("UserModel", foreign_keys=[doctor_id], back_populates="lab_requests_as_doctor")

class RadiologyRequestModel(Base):
    __tablename__ = "radiology_requests"
    __table_args__ = {'extend_existing': True}
    
    id = Column(Integer, primary_key=True)
    patient_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    doctor_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    radiology_tech_id = Column(Integer, ForeignKey("users.id"))
    scan_type = Column(String(100), nullable=False)
    body_part = Column(String(100), nullable=False)
    description = Column(Text)
    status = Column(String(50), default="pending")
    scheduled_date = Column(DateTime)
    result = Column(Text)
    total_amount = Column(Float, default=0.0)
    requested_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime)
    
    patient = relationship("UserModel", foreign_keys=[patient_id])
    doctor = relationship("UserModel", foreign_keys=[doctor_id], back_populates="radiology_requests_as_doctor")