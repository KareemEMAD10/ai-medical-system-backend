from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Float, Boolean, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from app.infrastructure.database.base import Base

class MedicationModel(Base):
    __tablename__ = "medications"
    __table_args__ = {'extend_existing': True}
    
    id = Column(Integer, primary_key=True)
    name = Column(String(200), nullable=False)
    category = Column(String(100), nullable=True)
    sub_category = Column(String(100), nullable=True)
    price = Column(Float, default=0)
    quantity = Column(Integer, default=0)
    unit = Column(String(50), default="قرص")
    description = Column(Text, nullable=True)
    requires_prescription = Column(Boolean, default=True)
    
    active_ingredient = Column(String(200), nullable=True)
    concentration = Column(String(50), nullable=True)
    manufacturer = Column(String(200), nullable=True)
    min_quantity = Column(Integer, default=10)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    stock_movements = relationship("MedicationStockModel", back_populates="medication")
    prescriptions = relationship("PrescriptionMedicationModel", back_populates="medication")
