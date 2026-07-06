from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from app.infrastructure.database.base import Base

class ComplaintModel(Base):
    __tablename__ = "complaints"
    
    id = Column(Integer, primary_key=True)
    patient_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    patient_name = Column(String(200), nullable=True)
    title = Column(String(500), nullable=False)
    content = Column(Text, nullable=False)
    status = Column(String(50), default="pending")
    replied_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    patient = relationship("UserModel", foreign_keys=[patient_id])
    replies = relationship("ComplaintReplyModel", back_populates="complaint", cascade="all, delete-orphan")

class ComplaintReplyModel(Base):
    __tablename__ = "complaint_replies"
    
    id = Column(Integer, primary_key=True)
    complaint_id = Column(Integer, ForeignKey("complaints.id"), nullable=False)
    doctor_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    doctor_name = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    action = Column(String(100), nullable=False)
    action_details = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    complaint = relationship("ComplaintModel", back_populates="replies")
    doctor = relationship("UserModel", foreign_keys=[doctor_id])
