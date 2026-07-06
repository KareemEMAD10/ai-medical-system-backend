from sqlalchemy.orm import Session
from datetime import datetime
from app.infrastructure.models.user_model import UserModel
from app.infrastructure.models.medical_record_model import MedicalRecordModel, ChronicDiseaseModel

class PatientService:
    def __init__(self, db: Session):
        self.db = db
    
    def create_medical_record(self, record_data: dict, doctor_id: int) -> MedicalRecordModel:
        patient = self.db.query(UserModel).filter(
            UserModel.id == record_data['patient_id'],
            UserModel.role == "patient"
        ).first()
        
        if not patient:
            raise ValueError("Patient not found")
        
        new_record = MedicalRecordModel(
            patient_id=record_data['patient_id'],
            doctor_id=doctor_id,
            chief_complaint=record_data['chief_complaint'],
            symptoms=record_data['symptoms'],
            vital_signs=record_data['vital_signs'],
            differential_diagnosis=record_data['differential_diagnosis'],
            diagnosis=record_data['diagnosis'],
            treatment_plan=record_data['treatment_plan'],
            notes=record_data.get('notes'),
            is_chronic=record_data.get('is_chronic', False),
            is_approved=True
        )
        
        self.db.add(new_record)
        self.db.commit()
        self.db.refresh(new_record)
        
        if record_data.get('is_chronic'):
            chronic = ChronicDiseaseModel(
                patient_id=record_data['patient_id'],
                disease_name=record_data['diagnosis'],
                diagnosed_date=new_record.created_at
            )
            self.db.add(chronic)
            self.db.commit()
        
        return new_record
    
    def get_patient_records(self, patient_id: int) -> list:
        records = self.db.query(MedicalRecordModel).filter(
            MedicalRecordModel.patient_id == patient_id
        ).order_by(MedicalRecordModel.created_at.desc()).all()
        return records
    
    def get_chronic_diseases(self, patient_id: int) -> list:
        diseases = self.db.query(ChronicDiseaseModel).filter(
            ChronicDiseaseModel.patient_id == patient_id,
            ChronicDiseaseModel.is_active == True
        ).all()
        return diseases
