from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from app.infrastructure.database.base import Base  # ✅ هذا السطر مهم جداً

class AIExplanationModel(Base):
    __tablename__ = "ai_explanations"
    __table_args__ = {'extend_existing': True}
    
    id = Column(Integer, primary_key=True)
    record_id = Column(Integer, ForeignKey("medical_records.id"), nullable=True)
    lab_result_id = Column(Integer, ForeignKey("lab_requests.id"), nullable=True)
    radiology_result_id = Column(Integer, ForeignKey("radiology_requests.id"), nullable=True)
    prescription_id = Column(Integer, ForeignKey("prescriptions.id"), nullable=True)
    simplified_text = Column(Text, nullable=False)
    technical_details = Column(Text, nullable=True)
    status = Column(String(50), default="approved")
    created_at = Column(DateTime, default=datetime.utcnow)
    
    record = relationship("MedicalRecordModel", back_populates="ai_explanations")
    lab_result = relationship("LabRequestModel")
    radiology_result = relationship("RadiologyRequestModel")
    prescription = relationship("PrescriptionModel")


class AIReviewRequestModel(Base):
    __tablename__ = "ai_review_requests"
    __table_args__ = {'extend_existing': True}
    
    id = Column(Integer, primary_key=True)
    patient_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    doctor_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    source_type = Column(String(50), nullable=False, default="medical_record")
    source_id = Column(Integer, nullable=False)
    
    request_reason = Column(Text, nullable=False)
    status = Column(String(50), default="pending_doctor")
    ai_response = Column(Text)
    ai_analysis_details = Column(Text)
    doctor_notes = Column(Text, nullable=True)
    priority = Column(String(20), default="normal")
    created_at = Column(DateTime, default=datetime.utcnow)
    approved_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    rejected_at = Column(DateTime, nullable=True)
    rejection_reason = Column(Text, nullable=True)
    
    patient = relationship("UserModel", foreign_keys=[patient_id], backref="ai_requests_as_patient")
    doctor = relationship("UserModel", foreign_keys=[doctor_id], backref="ai_requests_as_doctor")


class AIAnalysisLogModel(Base):
    __tablename__ = "ai_analysis_logs"
    
    id = Column(Integer, primary_key=True)
    request_id = Column(Integer, ForeignKey("ai_review_requests.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    user_role = Column(String(50), nullable=False)
    action = Column(String(50), nullable=False)
    details = Column(Text, nullable=True)
    ip_address = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    request = relationship("AIReviewRequestModel", backref="logs")
    user = relationship("UserModel", backref="ai_logs")