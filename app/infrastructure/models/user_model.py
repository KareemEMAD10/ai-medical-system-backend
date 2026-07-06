from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, JSON, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from app.infrastructure.database.base import Base

class UserModel(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True)
    username = Column(String(100), nullable=False) 
    email = Column(String(200), unique=True, nullable=False) 
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(50), nullable=False)
    specialty = Column(String(100))
    gender = Column(String(20))
    facility_name = Column(String(200))
    license_number = Column(String(100))
    # ====== الحقول الجديدة ======
    national_id = Column(String(20), unique=True, nullable=True)  
    phone = Column(String(20), nullable=True)
    profile_picture = Column(String(500), nullable=True)
    # ===========================
    is_verified = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Medical records relationships
    medical_records_as_doctor = relationship(
        "MedicalRecordModel", 
        foreign_keys="MedicalRecordModel.doctor_id", 
        back_populates="doctor"
    )
    medical_records_as_patient = relationship(
        "MedicalRecordModel", 
        foreign_keys="MedicalRecordModel.patient_id", 
        back_populates="patient"
    )
    
    # Prescriptions relationships
    prescriptions_as_doctor = relationship(
        "PrescriptionModel", 
        foreign_keys="PrescriptionModel.doctor_id", 
        back_populates="doctor"
    )
    prescriptions_as_patient = relationship(
        "PrescriptionModel", 
        foreign_keys="PrescriptionModel.patient_id", 
        back_populates="patient"
    )
    
    # Lab requests relationships
    lab_requests_as_doctor = relationship(
        "LabRequestModel", 
        foreign_keys="LabRequestModel.doctor_id", 
        back_populates="doctor"
    )
    
    # Radiology requests relationships
    radiology_requests_as_doctor = relationship(
        "RadiologyRequestModel", 
        foreign_keys="RadiologyRequestModel.doctor_id", 
        back_populates="doctor"
    )
    
    # Earnings relationship - fixed
    earnings = relationship(
        "EarningRecordModel", 
        foreign_keys="EarningRecordModel.professional_id",
        back_populates="professional"
    )
    
    # Prices updated relationship
    prices_updated = relationship(
        "ServicePriceModel", 
        foreign_keys="ServicePriceModel.updated_by",
        back_populates="updater"
    )
    
    # ========== العلاقات الجديدة لـ Attendance و Salary ==========
    attendances = relationship(
        "AttendanceModel", 
        foreign_keys="AttendanceModel.user_id", 
        back_populates="user"
    )
    
    salary = relationship(
        "SalaryModel", 
        foreign_keys="SalaryModel.user_id", 
        back_populates="user"
    )
    
    payrolls = relationship(
        "PayrollModel", 
        foreign_keys="PayrollModel.user_id"
    )