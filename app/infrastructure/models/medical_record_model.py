from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Boolean, Text, JSON, Float
from sqlalchemy.orm import relationship
from datetime import datetime
from app.infrastructure.database.base import Base

# ============================================================
# ===== 1. MedicalRecordModel =====
# ============================================================
class MedicalRecordModel(Base):
    __tablename__ = "medical_records"
    __table_args__ = {'extend_existing': True}
    
    id = Column(Integer, primary_key=True)
    patient_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    doctor_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    appointment_id = Column(Integer, ForeignKey("appointments.id"), nullable=True)
    
    facility_name = Column(String(200), nullable=True, default="غير محدد")
    chief_complaint = Column(Text, nullable=False)
    symptoms = Column(JSON, default=list)
    vital_signs = Column(JSON, default=dict)
    differential_diagnosis = Column(JSON, default=list)
    diagnosis = Column(Text, nullable=False)
    treatment_plan = Column(Text)
    notes = Column(Text)
    
    is_chronic = Column(Boolean, default=False)
    is_approved = Column(Boolean, default=False)
    status = Column(String(20), default="completed")
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # ===== Relationships =====
    patient = relationship("UserModel", foreign_keys=[patient_id], back_populates="medical_records_as_patient")
    doctor = relationship("UserModel", foreign_keys=[doctor_id], back_populates="medical_records_as_doctor")
    appointment = relationship("AppointmentModel", foreign_keys=[appointment_id])
    ai_explanations = relationship("AIExplanationModel", back_populates="record")
    files = relationship("MedicalFileModel", back_populates="record")
    medications = relationship("PrescriptionMedicationModel", back_populates="record")


# ============================================================
# ===== 2. ChronicDiseaseModel =====
# ============================================================
class ChronicDiseaseModel(Base):
    __tablename__ = "chronic_diseases"
    __table_args__ = {'extend_existing': True}
    
    id = Column(Integer, primary_key=True)
    patient_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    disease_name = Column(String(200), nullable=False)
    diagnosed_date = Column(DateTime, nullable=False)
    is_active = Column(Boolean, default=True)
    notes = Column(Text)
    severity = Column(String(20), default="medium")
    symptoms = Column(JSON, default=list)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    patient = relationship("UserModel", foreign_keys=[patient_id])


# ============================================================
# ===== 3. MedicalFileModel =====
# ============================================================
class MedicalFileModel(Base):
    __tablename__ = "medical_files"
    __table_args__ = {'extend_existing': True}
    
    id = Column(Integer, primary_key=True)
    patient_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    record_id = Column(Integer, ForeignKey("medical_records.id"), nullable=True)
    
    file_name = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_size = Column(Integer, default=0)
    file_type = Column(String(50))
    description = Column(Text)
    is_approved = Column(Boolean, default=False)
    uploaded_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    record = relationship("MedicalRecordModel", back_populates="files")
    uploader = relationship("UserModel", foreign_keys=[uploaded_by])


# ============================================================
# ===== 4. MedicationStockModel =====
# ============================================================
class MedicationStockModel(Base):
    __tablename__ = "medication_stock"
    __table_args__ = {'extend_existing': True}
    
    id = Column(Integer, primary_key=True)
    medication_id = Column(Integer, ForeignKey("medications.id"), nullable=False)
    movement_type = Column(String(20), nullable=False)
    quantity = Column(Integer, nullable=False)
    price_per_unit = Column(Float, default=0)
    total_price = Column(Float, default=0)
    reference_number = Column(String(100), nullable=True)
    notes = Column(Text, nullable=True)
    performed_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    medication = relationship("MedicationModel", back_populates="stock_movements")
    performer = relationship("UserModel", foreign_keys=[performed_by])


# ============================================================
# ===== 5. PrescriptionMedicationModel =====
# ============================================================
class PrescriptionMedicationModel(Base):
    __tablename__ = "prescription_medications"
    __table_args__ = {'extend_existing': True}
    
    id = Column(Integer, primary_key=True)
    prescription_id = Column(Integer, ForeignKey("prescriptions.id"), nullable=False)
    medication_id = Column(Integer, ForeignKey("medications.id"), nullable=False)
    record_id = Column(Integer, ForeignKey("medical_records.id"), nullable=True)
    
    dosage = Column(String(50), nullable=False)
    frequency = Column(String(50), nullable=False)
    duration_days = Column(Integer, default=7)
    instructions = Column(Text, nullable=True)
    quantity = Column(Integer, default=1)
    is_dispensed = Column(Boolean, default=False)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    prescription = relationship("PrescriptionModel", backref="prescription_medications")
    medication = relationship("MedicationModel", back_populates="prescriptions")
    record = relationship("MedicalRecordModel", back_populates="medications")


# ============================================================
# ===== 6. PatientAllergyModel =====
# ============================================================
class PatientAllergyModel(Base):
    __tablename__ = "patient_allergies"
    __table_args__ = {'extend_existing': True}
    
    id = Column(Integer, primary_key=True)
    patient_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    allergy_type = Column(String(20), nullable=False)
    allergen = Column(String(200), nullable=False)
    severity = Column(String(20), default="moderate")
    reaction = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    patient = relationship("UserModel", foreign_keys=[patient_id])


# ============================================================
# ===== 7. LabTestModel =====
# ============================================================
class LabTestModel(Base):
    __tablename__ = "lab_tests"
    __table_args__ = {'extend_existing': True}
    
    id = Column(Integer, primary_key=True)
    patient_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    doctor_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    record_id = Column(Integer, ForeignKey("medical_records.id"), nullable=True)
    
    test_name = Column(String(200), nullable=False)
    test_type = Column(String(50), nullable=True)
    result = Column(Text, nullable=True)
    normal_range = Column(String(100), nullable=True)
    is_abnormal = Column(Boolean, default=False)
    status = Column(String(20), default="pending")
    notes = Column(Text, nullable=True)
    
    requested_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    patient = relationship("UserModel", foreign_keys=[patient_id])
    doctor = relationship("UserModel", foreign_keys=[doctor_id])
    record = relationship("MedicalRecordModel", foreign_keys=[record_id])


# ============================================================
# ===== 8. RadiologyScanModel =====
# ============================================================
class RadiologyScanModel(Base):
    __tablename__ = "radiology_scans"
    __table_args__ = {'extend_existing': True}
    
    id = Column(Integer, primary_key=True)
    patient_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    doctor_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    record_id = Column(Integer, ForeignKey("medical_records.id"), nullable=True)
    
    scan_type = Column(String(100), nullable=False)
    body_part = Column(String(100), nullable=True)
    result = Column(Text, nullable=True)
    impression = Column(Text, nullable=True)
    status = Column(String(20), default="pending")
    notes = Column(Text, nullable=True)
    
    requested_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    patient = relationship("UserModel", foreign_keys=[patient_id])
    doctor = relationship("UserModel", foreign_keys=[doctor_id])
    record = relationship("MedicalRecordModel", foreign_keys=[record_id])