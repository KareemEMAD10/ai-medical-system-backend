from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.core.security import get_current_user, check_patient
from app.infrastructure.database.session import get_db
from app.infrastructure.models.user_model import UserModel
from app.infrastructure.models.medical_record_model import MedicalRecordModel

router = APIRouter(prefix="/patients", tags=["Patients"])

@router.get("/my-doctors")
def get_my_doctors(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_patient)
):
    """جلب الأطباء الذين تعامل معهم المريض"""
    # جلب السجلات الطبية للمريض
    records = db.query(MedicalRecordModel).filter(
        MedicalRecordModel.patient_id == current_user.id
    ).all()
    
    # استخراج معرفات الأطباء الفريدة
    doctor_ids = set([r.doctor_id for r in records])
    
    result = []
    for doctor_id in doctor_ids:
        doctor = db.query(UserModel).filter(UserModel.id == doctor_id).first()
        if doctor:
            visits_count = len([r for r in records if r.doctor_id == doctor_id])
            last_visit = max([r.created_at for r in records if r.doctor_id == doctor_id])
            
            result.append({
                "id": doctor.id,
                "name": doctor.username,
                "specialty": doctor.specialty,
                "visits": visits_count,
                "last_visit": last_visit
            })
    
    return result
