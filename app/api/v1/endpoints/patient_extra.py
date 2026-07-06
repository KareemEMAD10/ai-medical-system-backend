from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.core.security import get_current_user, check_patient
from app.infrastructure.database.session import get_db
from app.infrastructure.models.user_model import UserModel
from app.infrastructure.models.medical_record_model import MedicalRecordModel
from app.infrastructure.models.price_model import LabRequestModel, RadiologyRequestModel

router = APIRouter(prefix="/patients", tags=["Patients Extra"])

@router.get("/my-doctors")
def get_my_doctors(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_patient)
):
    doctors = db.query(UserModel).filter(UserModel.role == "doctor").all()
    
    result = []
    for doctor in doctors:
        records_count = db.query(MedicalRecordModel).filter(
            MedicalRecordModel.patient_id == current_user.id,
            MedicalRecordModel.doctor_id == doctor.id
        ).count()
        
        if records_count > 0:
            result.append({
                "id": doctor.id,
                "name": doctor.username,
                "specialty": doctor.specialty,
                "visits": records_count,
            })
    
    return result
