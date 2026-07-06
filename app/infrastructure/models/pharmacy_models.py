from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Float, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from app.infrastructure.database.base import Base

class PharmacyPrescriptionModel(Base):
    __tablename__ = "pharmacy_prescriptions"
    __table_args__ = {'extend_existing': True}
    
    id = Column(Integer, primary_key=True)
    patient_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    doctor_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    pharmacist_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    medications = Column(Text, nullable=False)
    instructions = Column(Text, nullable=True)
    status = Column(String(50), default="pending")
    total_amount = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    dispensed_at = Column(DateTime, nullable=True)
    
    # Relationships
    patient = relationship("UserModel", foreign_keys=[patient_id])
    doctor = relationship("UserModel", foreign_keys=[doctor_id])
    pharmacist = relationship("UserModel", foreign_keys=[pharmacist_id])

class PharmacyMedicationModel(Base):
    __tablename__ = "pharmacy_medications"
    __table_args__ = {'extend_existing': True}
    
    id = Column(Integer, primary_key=True)
    name = Column(String(200), nullable=False)
    category = Column(String(100), nullable=True)
    sub_category = Column(String(100), nullable=True)
    price = Column(Float, default=0.0)
    quantity = Column(Integer, default=0)
    unit = Column(String(50), default="قرص")
    description = Column(Text, nullable=True)
    requires_prescription = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)
