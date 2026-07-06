from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime
from app.core.security import get_current_user, check_patient, check_doctor, check_radiology_tech
from app.infrastructure.database.session import get_db
from app.infrastructure.models.user_model import UserModel
from app.infrastructure.models.price_model import RadiologyRequestModel

router = APIRouter(prefix="/radiology", tags=["Radiology"])

@router.get("/my-results")
def get_my_radiology_results(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_patient)
):
    results = db.query(RadiologyRequestModel).filter(
        RadiologyRequestModel.patient_id == current_user.id
    ).order_by(RadiologyRequestModel.requested_at.desc()).all()
    return [{"id": r.id, "scan_type": r.scan_type, "body_part": r.body_part, "result": r.result, "status": r.status, "created_at": r.requested_at} for r in results]

@router.get("/requests")
def get_radiology_requests(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    if current_user.role == "doctor":
        requests = db.query(RadiologyRequestModel).filter(
            RadiologyRequestModel.doctor_id == current_user.id
        ).order_by(RadiologyRequestModel.requested_at.desc()).all()
    elif current_user.role == "radiology_tech":
        requests = db.query(RadiologyRequestModel).filter(
            RadiologyRequestModel.status == "pending"
        ).order_by(RadiologyRequestModel.requested_at.desc()).all()
    else:
        requests = db.query(RadiologyRequestModel).order_by(RadiologyRequestModel.requested_at.desc()).all()
    
    result = []
    for r in requests:
        patient = db.query(UserModel).filter(UserModel.id == r.patient_id).first()
        doctor = db.query(UserModel).filter(UserModel.id == r.doctor_id).first()
        result.append({
            "id": r.id,
            "patient_name": patient.username if patient else None,
            "doctor_name": doctor.username if doctor else None,
            "scan_type": r.scan_type,
            "body_part": r.body_part,
            "status": r.status,
            "result": r.result,
            "requested_at": r.requested_at,
            "completed_at": r.completed_at
        })
    return result

@router.post("/requests")
def create_radiology_request(
    data: dict,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_doctor)
):
    new_request = RadiologyRequestModel(
        patient_id=data['patient_id'],
        doctor_id=current_user.id,
        scan_type=data['scan_type'],
        body_part=data['body_part'],
        description=data.get('description', ''),
        status="pending",
        requested_at=datetime.utcnow()
    )
    db.add(new_request)
    db.commit()
    db.refresh(new_request)
    return {"message": "Request created", "id": new_request.id}

@router.put("/requests/{request_id}/complete")
def complete_radiology_request(
    request_id: int,
    data: dict,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_radiology_tech)
):
    request = db.query(RadiologyRequestModel).filter(RadiologyRequestModel.id == request_id).first()
    if not request:
        raise HTTPException(status_code=404, detail="Request not found")
    request.status = "completed"
    request.result = data.get('result', '')
    request.completed_at = datetime.utcnow()
    request.radiology_tech_id = current_user.id
    db.commit()
    return {"message": "Request completed"}

@router.get("/scan-types")
def get_scan_types(current_user = Depends(get_current_user)):
    return [
        "أشعة سينية (X-Ray)",
        "أشعة مقطعية (CT Scan)",
        "رنين مغناطيسي (MRI)",
        "موجات فوق صوتية (Ultrasound)",
        "أشعة تلفزيونية (Fluoroscopy)",
        "الماموجرام (Mammogram)",
        "قياس كثافة العظام (DEXA)"
    ]
