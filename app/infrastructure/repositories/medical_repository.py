from sqlalchemy.orm import Session
from typing import Optional, Dict, Any, List
from app.infrastructure.models.medical_record_model import MedicalRecordModel, ChronicDiseaseModel

class MedicalRepository:
    def __init__(self, db: Session):
        self.db = db
    
    def create_record(self, record_data: Dict[str, Any]) -> MedicalRecordModel:
        record = MedicalRecordModel(**record_data)
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record
    
    def get_record_by_id(self, record_id: int) -> Optional[MedicalRecordModel]:
        return self.db.query(MedicalRecordModel).filter(MedicalRecordModel.id == record_id).first()
    
    def get_patient_records(self, patient_id: int) -> List[MedicalRecordModel]:
        return self.db.query(MedicalRecordModel).filter(
            MedicalRecordModel.patient_id == patient_id
        ).order_by(MedicalRecordModel.created_at.desc()).all()
    
    def get_doctor_records(self, doctor_id: int) -> List[MedicalRecordModel]:
        return self.db.query(MedicalRecordModel).filter(
            MedicalRecordModel.doctor_id == doctor_id
        ).order_by(MedicalRecordModel.created_at.desc()).all()
    
    def create_chronic_disease(self, disease_data: Dict[str, Any]) -> ChronicDiseaseModel:
        disease = ChronicDiseaseModel(**disease_data)
        self.db.add(disease)
        self.db.commit()
        self.db.refresh(disease)
        return disease
    
    def get_patient_chronic_diseases(self, patient_id: int) -> List[ChronicDiseaseModel]:
        return self.db.query(ChronicDiseaseModel).filter(
            ChronicDiseaseModel.patient_id == patient_id,
            ChronicDiseaseModel.is_active == True
        ).all()
