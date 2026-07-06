from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel
from app.core.security import get_current_user, check_patient, check_doctor
from app.infrastructure.database.session import get_db
from app.infrastructure.models.user_model import UserModel
from app.infrastructure.models.medical_record_model import MedicalRecordModel, ChronicDiseaseModel
from app.application.services.notification_service import NotificationService
from app.api.v1.schemas.patient_schemas import MedicalRecordCreate, MedicalRecordResponse, ChronicDiseaseResponse

router = APIRouter(prefix="/patients", tags=["Patients"])

# ============================================================
# ===== Schemas =====
# ============================================================
class ChronicDiseaseCreate(BaseModel):
    disease_name: str
    diagnosed_date: Optional[datetime] = None
    notes: Optional[str] = None
    is_active: bool = True

# ============================================================
# ===== جلب جميع المرضى =====
# ============================================================
@router.get("")
def get_patients(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """جلب جميع المرضى"""
    patients = db.query(UserModel).filter(UserModel.role == "patient").all()
    return [{"id": p.id, "username": p.username, "email": p.email} for p in patients]

@router.get("/all")
def get_all_patients(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    patients = db.query(UserModel).filter(UserModel.role == "patient").all()
    return [{"id": p.id, "username": p.username, "email": p.email} for p in patients]

# ============================================================
# ===== إنشاء سجل طبي (المعدل) =====
# ============================================================
@router.post("/medical-records", response_model=MedicalRecordResponse)
def create_medical_record(
    record: MedicalRecordCreate,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_doctor)
):
    # ✅ التحقق من وجود المريض
    patient = db.query(UserModel).filter(
        UserModel.id == record.patient_id, 
        UserModel.role == "patient"
    ).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    
    # ✅ التحقق من الحقول المطلوبة
    if not record.chief_complaint or not record.chief_complaint.strip():
        raise HTTPException(status_code=400, detail="الشكوى الرئيسية مطلوبة")
    if not record.diagnosis or not record.diagnosis.strip():
        raise HTTPException(status_code=400, detail="التشخيص مطلوب")
    
    # ✅ معالجة vital_signs بشكل آمن
    vital_signs = {}
    if record.vital_signs:
        if hasattr(record.vital_signs, 'dict'):
            vital_signs = record.vital_signs.dict()
        elif isinstance(record.vital_signs, dict):
            vital_signs = record.vital_signs
    
    # ✅ إنشاء السجل الطبي
    new_record = MedicalRecordModel(
        patient_id=record.patient_id,
        doctor_id=current_user.id,
        chief_complaint=record.chief_complaint.strip(),
        symptoms=record.symptoms or [],
        vital_signs=vital_signs,
        differential_diagnosis=record.differential_diagnosis or [],
        diagnosis=record.diagnosis.strip(),
        treatment_plan=record.treatment_plan or "",
        notes=record.notes or "",
        is_chronic=record.is_chronic or False,
        is_approved=True
    )
    db.add(new_record)
    db.commit()
    db.refresh(new_record)
    
    # ✅ إضافة مرض مزمن إذا كان مطلوباً
    if record.is_chronic:
        chronic = ChronicDiseaseModel(
            patient_id=record.patient_id,
            disease_name=record.diagnosis,
            diagnosed_date=new_record.created_at
        )
        db.add(chronic)
        db.commit()
    
    return new_record

# ============================================================
# ===== جلب سجلاتي الطبية (للمريض) =====
# ============================================================
@router.get("/medical-records", response_model=List[MedicalRecordResponse])
def get_my_records(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_patient)
):
    records = db.query(MedicalRecordModel).filter(
        MedicalRecordModel.patient_id == current_user.id
    ).order_by(MedicalRecordModel.created_at.desc()).all()
    
    result = []
    for r in records:
        doctor = db.query(UserModel).filter(UserModel.id == r.doctor_id).first()
        result.append({
            "id": r.id,
            "patient_id": r.patient_id,
            "patient_name": current_user.username,
            "doctor_id": r.doctor_id,
            "doctor_name": doctor.username if doctor else None,
            "chief_complaint": r.chief_complaint,
            "symptoms": r.symptoms,
            "vital_signs": r.vital_signs,
            "differential_diagnosis": r.differential_diagnosis,
            "diagnosis": r.diagnosis,
            "treatment_plan": r.treatment_plan,
            "notes": r.notes,
            "is_chronic": r.is_chronic,
            "created_at": r.created_at
        })
    return result

# ============================================================
# ===== جلب سجل طبي محدد =====
# ============================================================
@router.get("/medical-records/{record_id}", response_model=MedicalRecordResponse)
def get_medical_record_by_id(
    record_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """جلب تفاصيل سجل طبي معين"""
    record = db.query(MedicalRecordModel).filter(
        MedicalRecordModel.id == record_id
    ).first()
    
    if not record:
        raise HTTPException(status_code=404, detail="السجل الطبي غير موجود")
    
    # التحقق من الصلاحية
    if current_user.role == "patient" and record.patient_id != current_user.id:
        raise HTTPException(status_code=403, detail="غير مصرح لك بالوصول إلى هذا السجل")
    if current_user.role == "doctor" and record.doctor_id != current_user.id:
        raise HTTPException(status_code=403, detail="غير مصرح لك بالوصول إلى هذا السجل")
    
    doctor = db.query(UserModel).filter(UserModel.id == record.doctor_id).first()
    patient = db.query(UserModel).filter(UserModel.id == record.patient_id).first()
    
    return {
        "id": record.id,
        "patient_id": record.patient_id,
        "patient_name": patient.username if patient else None,
        "doctor_id": record.doctor_id,
        "doctor_name": doctor.username if doctor else None,
        "chief_complaint": record.chief_complaint,
        "symptoms": record.symptoms,
        "vital_signs": record.vital_signs,
        "differential_diagnosis": record.differential_diagnosis,
        "diagnosis": record.diagnosis,
        "treatment_plan": record.treatment_plan,
        "notes": record.notes,
        "is_chronic": record.is_chronic,
        "created_at": record.created_at
    }

# ============================================================
# ===== جلب سجلات مريض معين (للدكتور) =====
# ============================================================
@router.get("/{patient_id}/medical-records", response_model=List[MedicalRecordResponse])
def get_patient_records(
    patient_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_doctor)
):
    records = db.query(MedicalRecordModel).filter(
        MedicalRecordModel.patient_id == patient_id
    ).order_by(MedicalRecordModel.created_at.desc()).all()
    
    patient = db.query(UserModel).filter(UserModel.id == patient_id).first()
    result = []
    for r in records:
        result.append({
            "id": r.id,
            "patient_id": r.patient_id,
            "patient_name": patient.username if patient else None,
            "doctor_id": r.doctor_id,
            "doctor_name": current_user.username,
            "chief_complaint": r.chief_complaint,
            "symptoms": r.symptoms,
            "vital_signs": r.vital_signs,
            "differential_diagnosis": r.differential_diagnosis,
            "diagnosis": r.diagnosis,
            "treatment_plan": r.treatment_plan,
            "notes": r.notes,
            "is_chronic": r.is_chronic,
            "created_at": r.created_at
        })
    return result

# ============================================================
# ===== الأمراض المزمنة =====
# ============================================================
@router.get("/chronic-diseases", response_model=List[ChronicDiseaseResponse])
def get_chronic_diseases(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_patient)
):
    diseases = db.query(ChronicDiseaseModel).filter(
        ChronicDiseaseModel.patient_id == current_user.id,
        ChronicDiseaseModel.is_active == True
    ).all()
    return diseases

# ============================================================
# ===== جلب الأطباء مع التقييمات =====
# ============================================================
@router.get("/my-doctors")
def get_my_doctors(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_patient)
):
    """جلب الأطباء الذين تعامل معهم المريض مع متوسط التقييمات"""
    from app.infrastructure.models.rating_model import DoctorRatingModel
    from sqlalchemy import func
    
    records = db.query(MedicalRecordModel).filter(
        MedicalRecordModel.patient_id == current_user.id
    ).all()
    
    doctor_ids = set([r.doctor_id for r in records])
    result = []
    for doctor_id in doctor_ids:
        doctor = db.query(UserModel).filter(UserModel.id == doctor_id).first()
        if doctor:
            visits_count = len([r for r in records if r.doctor_id == doctor_id])
            last_visit = max([r.created_at for r in records if r.doctor_id == doctor_id])
            
            # جلب متوسط التقييمات
            avg_rating = db.query(func.avg(DoctorRatingModel.rating)).filter(
                DoctorRatingModel.doctor_id == doctor_id
            ).scalar() or 0
            
            total_ratings = db.query(func.count(DoctorRatingModel.id)).filter(
                DoctorRatingModel.doctor_id == doctor_id
            ).scalar() or 0
            
            # جلب تقييم المريض الحالي لهذا الطبيب
            my_rating = db.query(DoctorRatingModel.rating).filter(
                DoctorRatingModel.patient_id == current_user.id,
                DoctorRatingModel.doctor_id == doctor_id
            ).scalar()
            
            result.append({
                "id": doctor.id,
                "name": doctor.username,
                "specialty": doctor.specialty,
                "visits": visits_count,
                "last_visit": last_visit,
                "average_rating": round(avg_rating, 1),
                "total_ratings": total_ratings,
                "my_rating": my_rating
            })
    
    return result

# ============================================================
# ===== الأمراض المزمنة لمريض معين (للدكتور) =====
# ============================================================
@router.get("/{patient_id}/chronic-diseases")
def get_patient_chronic_diseases(
    patient_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_doctor)
):
    """
    جلب الأمراض المزمنة لمريض معين (للدكتور فقط)
    """
    chronic_diseases = db.query(ChronicDiseaseModel).filter(
        ChronicDiseaseModel.patient_id == patient_id
    ).all()
    
    result = []
    for disease in chronic_diseases:
        result.append({
            "id": disease.id,
            "patient_id": disease.patient_id,
            "disease_name": disease.disease_name,
            "diagnosed_date": disease.diagnosed_date,
            "notes": disease.notes,
            "is_active": disease.is_active,
            "created_at": disease.created_at
        })
    
    return result

# ============================================================
# ===== إضافة مرض مزمن (للدكتور) =====
# ============================================================
@router.post("/{patient_id}/chronic-diseases")
def add_patient_chronic_disease(
    patient_id: int,
    disease_data: ChronicDiseaseCreate,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_doctor)
):
    """
    إضافة مرض مزمن لمريض (للدكتور فقط)
    """
    # التحقق من وجود المريض
    patient = db.query(UserModel).filter(
        UserModel.id == patient_id,
        UserModel.role == "patient"
    ).first()
    
    if not patient:
        raise HTTPException(status_code=404, detail="المريض غير موجود")
    
    # إنشاء مرض مزمن جديد
    new_disease = ChronicDiseaseModel(
        patient_id=patient_id,
        disease_name=disease_data.disease_name,
        diagnosed_date=disease_data.diagnosed_date or datetime.utcnow(),
        notes=disease_data.notes,
        is_active=disease_data.is_active,
        created_at=datetime.utcnow()
    )
    
    db.add(new_disease)
    db.commit()
    db.refresh(new_disease)
    
    return {
        "success": True,
        "message": "تم إضافة المرض المزمن بنجاح",
        "disease": {
            "id": new_disease.id,
            "disease_name": new_disease.disease_name,
            "diagnosed_date": new_disease.diagnosed_date,
            "notes": new_disease.notes,
            "is_active": new_disease.is_active
        }
    }

# ============================================================
# ===== تحديث مرض مزمن =====
# ============================================================
@router.put("/{patient_id}/chronic-diseases/{disease_id}")
def update_patient_chronic_disease(
    patient_id: int,
    disease_id: int,
    disease_data: ChronicDiseaseCreate,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_doctor)
):
    disease = db.query(ChronicDiseaseModel).filter(
        ChronicDiseaseModel.id == disease_id,
        ChronicDiseaseModel.patient_id == patient_id
    ).first()
    
    if not disease:
        raise HTTPException(status_code=404, detail="المرض غير موجود")
    
    disease.disease_name = disease_data.disease_name
    disease.diagnosed_date = disease_data.diagnosed_date or disease.diagnosed_date
    disease.notes = disease_data.notes
    disease.is_active = disease_data.is_active
    
    db.commit()
    
    return {
        "success": True,
        "message": "تم تحديث المرض المزمن بنجاح"
    }

# ============================================================
# ===== حذف مرض مزمن =====
# ============================================================
@router.delete("/{patient_id}/chronic-diseases/{disease_id}")
def delete_patient_chronic_disease(
    patient_id: int,
    disease_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_doctor)
):
    disease = db.query(ChronicDiseaseModel).filter(
        ChronicDiseaseModel.id == disease_id,
        ChronicDiseaseModel.patient_id == patient_id
    ).first()
    
    if not disease:
        raise HTTPException(status_code=404, detail="المرض غير موجود")
    
    db.delete(disease)
    db.commit()
    
    return {
        "success": True,
        "message": "تم حذف المرض المزمن بنجاح"
    }

# ============================================================
# ===== جلب تحاليل المريض =====
# ============================================================
@router.get("/{patient_id}/lab-results")
def get_patient_lab_results(
    patient_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    from app.infrastructure.models.price_model import LabRequestModel
    
    patient = db.query(UserModel).filter(UserModel.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="المريض غير موجود")
    
    results = db.query(LabRequestModel).filter(
        LabRequestModel.patient_id == patient_id
    ).order_by(LabRequestModel.requested_at.desc()).all()
    
    return [{
        "id": r.id,
        "test_name": r.test_name,
        "test_type": r.test_type,
        "result": r.result,
        "status": r.status,
        "amount": r.amount,
        "created_at": r.requested_at,
        "completed_at": r.completed_at
    } for r in results]

# ============================================================
# ===== جلب أشعة المريض =====
# ============================================================
@router.get("/{patient_id}/radiology-results")
def get_patient_radiology_results(
    patient_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    from app.infrastructure.models.price_model import RadiologyRequestModel
    
    patient = db.query(UserModel).filter(UserModel.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="المريض غير موجود")
    
    results = db.query(RadiologyRequestModel).filter(
        RadiologyRequestModel.patient_id == patient_id
    ).order_by(RadiologyRequestModel.requested_at.desc()).all()
    
    return [{
        "id": r.id,
        "scan_type": r.scan_type,
        "body_part": r.body_part,
        "result": r.result,
        "status": r.status,
        "total_amount": r.total_amount,
        "created_at": r.requested_at,
        "completed_at": r.completed_at
    } for r in results]

# ============================================================
# ===== جلب روشتات المريض =====
# ============================================================
@router.get("/{patient_id}/prescriptions")
def get_patient_prescriptions(
    patient_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    from app.infrastructure.models.price_model import PrescriptionModel
    
    patient = db.query(UserModel).filter(UserModel.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="المريض غير موجود")
    
    prescriptions = db.query(PrescriptionModel).filter(
        PrescriptionModel.patient_id == patient_id
    ).order_by(PrescriptionModel.created_at.desc()).all()
    
    return [{
        "id": p.id,
        "medications": p.medications,
        "instructions": p.instructions,
        "status": p.status,
        "total_amount": p.total_amount,
        "created_at": p.created_at,
        "dispensed_at": p.dispensed_at
    } for p in prescriptions]

# ============================================================
# ===== جلب مواعيد المريض =====
# ============================================================
@router.get("/{patient_id}/appointments")
def get_patient_appointments(
    patient_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    from app.infrastructure.models.appointment_model import AppointmentModel
    
    patient = db.query(UserModel).filter(UserModel.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="المريض غير موجود")
    
    appointments = db.query(AppointmentModel).filter(
        AppointmentModel.patient_id == patient_id
    ).order_by(AppointmentModel.scheduled_date.desc()).all()
    
    return [{
        "id": a.id,
        "scheduled_date": a.scheduled_date,
        "status": a.status,
        "notes": a.notes,
        "complaint": a.complaint,
        "created_at": a.created_at
    } for a in appointments]

# ============================================================
# ===== جلب ملخص المريض =====
# ============================================================
@router.get("/{patient_id}/summary")
def get_patient_summary(
    patient_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    from app.infrastructure.models.medical_record_model import MedicalRecordModel, ChronicDiseaseModel
    from app.infrastructure.models.price_model import LabRequestModel, RadiologyRequestModel, PrescriptionModel
    
    patient = db.query(UserModel).filter(UserModel.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="المريض غير موجود")
    
    records = db.query(MedicalRecordModel).filter(
        MedicalRecordModel.patient_id == patient_id
    ).order_by(MedicalRecordModel.created_at).all()
    
    last_visit = records[-1].created_at if records else None
    
    diagnoses = [r.diagnosis for r in records if r.diagnosis]
    common_diagnosis = max(set(diagnoses), key=diagnoses.count) if diagnoses else None
    
    total_visits = len(records)
    chronic_count = db.query(ChronicDiseaseModel).filter(
        ChronicDiseaseModel.patient_id == patient_id,
        ChronicDiseaseModel.is_active == True
    ).count()
    lab_count = db.query(LabRequestModel).filter(
        LabRequestModel.patient_id == patient_id
    ).count()
    radiology_count = db.query(RadiologyRequestModel).filter(
        RadiologyRequestModel.patient_id == patient_id
    ).count()
    prescriptions_count = db.query(PrescriptionModel).filter(
        PrescriptionModel.patient_id == patient_id
    ).count()
    
    return {
        "total_visits": total_visits,
        "last_visit": last_visit,
        "common_diagnosis": common_diagnosis,
        "chronic_count": chronic_count,
        "lab_count": lab_count,
        "radiology_count": radiology_count,
        "prescriptions_count": prescriptions_count,
        "patient_id": patient_id,
        "patient_name": patient.username
    }