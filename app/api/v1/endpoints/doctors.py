from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.core.security import get_current_user, check_doctor, check_admin
from app.infrastructure.database.session import get_db
from app.infrastructure.models.user_model import UserModel
from app.infrastructure.models.medical_record_model import MedicalRecordModel
from app.infrastructure.models.appointment_model import AppointmentModel
from app.api.v1.schemas.auth_schemas import UserResponse
from datetime import datetime

router = APIRouter(prefix="/doctors", tags=["Doctors"])

@router.get("/all", response_model=List[dict])
def get_all_doctors(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """جلب جميع الأطباء"""
    doctors = db.query(UserModel).filter(UserModel.role == "doctor", UserModel.is_verified == True).all()
    
    result = []
    for doctor in doctors:
        patients_count = db.query(MedicalRecordModel).filter(
            MedicalRecordModel.doctor_id == doctor.id
        ).distinct(MedicalRecordModel.patient_id).count()
        
        result.append({
            "id": doctor.id,
            "name": doctor.username,
            "specialty": doctor.specialty,
            "experience": 5,
            "rating": 4.5,
            "patients_count": patients_count,
            "email": doctor.email,
        })
    
    return result

@router.get("/my-patients")
def get_my_patients(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_doctor)
):
    """
    جلب المرضى الذين تعامل معهم الدكتور فعلاً:
    - من خلال السجلات الطبية
    - أو من خلال المواعيد المعتمدة
    """
    # جلب المرضى من السجلات الطبية
    medical_patients = db.query(MedicalRecordModel.patient_id).filter(
        MedicalRecordModel.doctor_id == current_user.id
    ).distinct().all()
    
    # جلب المرضى من المواعيد المعتمدة
    appointment_patients = db.query(AppointmentModel.patient_id).filter(
        AppointmentModel.doctor_id == current_user.id,
        AppointmentModel.status == "approved"
    ).distinct().all()
    
    # دمج المعرفين
    patient_ids = set()
    for p in medical_patients:
        patient_ids.add(p[0])
    for p in appointment_patients:
        patient_ids.add(p[0])
    
    if not patient_ids:
        return []
    
    # جلب بيانات المرضى
    patients = db.query(UserModel).filter(
        UserModel.id.in_(patient_ids),
        UserModel.role == "patient"
    ).all()
    
    result = []
    for patient in patients:
        # عدد السجلات الطبية لهذا المريض مع هذا الدكتور
        records_count = db.query(MedicalRecordModel).filter(
            MedicalRecordModel.patient_id == patient.id,
            MedicalRecordModel.doctor_id == current_user.id
        ).count()
        
        # عدد المواعيد المعتمدة
        appointments_count = db.query(AppointmentModel).filter(
            AppointmentModel.patient_id == patient.id,
            AppointmentModel.doctor_id == current_user.id,
            AppointmentModel.status == "approved"
        ).count()
        
        result.append({
            "id": patient.id,
            "username": patient.username,
            "email": patient.email,
            "records_count": records_count,
            "appointments_count": appointments_count
        })
    
    return result

@router.get("/my-records")
def get_my_records(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_doctor)
):
    records = db.query(MedicalRecordModel).filter(
        MedicalRecordModel.doctor_id == current_user.id
    ).order_by(MedicalRecordModel.created_at.desc()).all()
    
    result = []
    for r in records:
        patient = db.query(UserModel).filter(UserModel.id == r.patient_id).first()
        result.append({
            "id": r.id,
            "patient_id": r.patient_id,
            "patient_name": patient.username if patient else None,
            "doctor_id": r.doctor_id,
            "doctor_name": current_user.username,
            "chief_complaint": r.chief_complaint,
            "symptoms": r.symptoms,
            "diagnosis": r.diagnosis,
            "treatment_plan": r.treatment_plan,
            "created_at": r.created_at
        })
    return result

@router.get("/statistics")
def get_doctor_statistics(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_doctor)
):
    total_patients = db.query(MedicalRecordModel).filter(
        MedicalRecordModel.doctor_id == current_user.id
    ).distinct(MedicalRecordModel.patient_id).count()
    
    # لو مفيش سجلات طبية، جيب من المواعيد المعتمدة
    if total_patients == 0:
        total_patients = db.query(AppointmentModel).filter(
            AppointmentModel.doctor_id == current_user.id,
            AppointmentModel.status == "approved"
        ).distinct(AppointmentModel.patient_id).count()
    
    total_records = db.query(MedicalRecordModel).filter(
        MedicalRecordModel.doctor_id == current_user.id
    ).count()
    
    if total_records == 0:
        total_records = db.query(AppointmentModel).filter(
            AppointmentModel.doctor_id == current_user.id,
            AppointmentModel.status == "approved"
        ).count()
    
    chronic_cases = db.query(MedicalRecordModel).filter(
        MedicalRecordModel.doctor_id == current_user.id,
        MedicalRecordModel.is_chronic == True
    ).count()
    
    return {
        "total_patients": total_patients,
        "total_records": total_records,
        "chronic_cases": chronic_cases
    }
