from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime
from app.core.security import get_current_user, check_doctor, check_patient
from app.infrastructure.database.session import get_db
from app.infrastructure.models.user_model import UserModel
from app.infrastructure.models.service_request_model import ServiceRequestModel
from app.infrastructure.models.payment_model import PaymentModel
from pydantic import BaseModel
import json

router = APIRouter(prefix="/service-requests", tags=["Service Requests"])

class ServiceRequestCreate(BaseModel):
    patient_id: int
    service_type: str
    service_details: dict
    amount: float

@router.post("/")
def create_service_request(
    data: ServiceRequestCreate,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_doctor)
):
    # إنشاء طلب خدمة جديد
    request = ServiceRequestModel(
        patient_id=data.patient_id,
        doctor_id=current_user.id,
        service_type=data.service_type,
        service_details=json.dumps(data.service_details),
        status="pending",
        amount=data.amount
    )
    db.add(request)
    db.commit()
    db.refresh(request)
    
    return {"message": "Service request created", "id": request.id}

@router.get("/my-requests")
def get_my_requests(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    # جلب طلبات الخدمات الخاصة بالمستخدم
    if current_user.role == "patient":
        requests = db.query(ServiceRequestModel).filter(
            ServiceRequestModel.patient_id == current_user.id
        ).order_by(ServiceRequestModel.created_at.desc()).all()
    elif current_user.role == "doctor":
        requests = db.query(ServiceRequestModel).filter(
            ServiceRequestModel.doctor_id == current_user.id
        ).order_by(ServiceRequestModel.created_at.desc()).all()
    else:
        requests = db.query(ServiceRequestModel).order_by(ServiceRequestModel.created_at.desc()).all()
    
    result = []
    for r in requests:
        patient = db.query(UserModel).filter(UserModel.id == r.patient_id).first()
        doctor = db.query(UserModel).filter(UserModel.id == r.doctor_id).first()
        result.append({
            "id": r.id,
            "patient_name": patient.username if patient else None,
            "doctor_name": doctor.username if doctor else None,
            "service_type": r.service_type,
            "service_details": json.loads(r.service_details),
            "status": r.status,
            "result": r.result,
            "amount": r.amount,
            "created_at": r.created_at
        })
    return result

@router.post("/{request_id}/pay")
def pay_for_service(
    request_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_patient)
):
    # دفع تكلفة الخدمة
    request = db.query(ServiceRequestModel).filter(
        ServiceRequestModel.id == request_id,
        ServiceRequestModel.patient_id == current_user.id
    ).first()
    
    if not request:
        raise HTTPException(status_code=404, detail="Request not found")
    
    if request.status != "pending":
        raise HTTPException(status_code=400, detail="Request already processed")
    
    # إنشاء سجل دفع
    payment = PaymentModel(
        patient_id=current_user.id,
        service_type=request.service_type,
        service_id=request.id,
        amount=request.amount,
        status="completed",
        paid_at=datetime.utcnow()
    )
    db.add(payment)
    
    # تحديث حالة الطلب
    request.status = "paid"
    request.payment_id = payment.id
    db.commit()
    
    return {"message": "Payment successful", "amount": request.amount}

@router.put("/{request_id}/assign-provider/{provider_id}")
def assign_provider(
    request_id: int,
    provider_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_doctor)
):
    # تعيين مقدم خدمة (lab_tech, radiology_tech, pharmacist)
    request = db.query(ServiceRequestModel).filter(
        ServiceRequestModel.id == request_id,
        ServiceRequestModel.doctor_id == current_user.id
    ).first()
    
    if not request:
        raise HTTPException(status_code=404, detail="Request not found")
    
    provider = db.query(UserModel).filter(UserModel.id == provider_id).first()
    if not provider:
        raise HTTPException(status_code=404, detail="Provider not found")
    
    request.provider_id = provider_id
    request.status = "in_progress"
    db.commit()
    
    return {"message": f"Provider {provider.username} assigned"}

@router.put("/{request_id}/complete")
def complete_service(
    request_id: int,
    data: dict,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    # إكمال الخدمة (لـ lab_tech, radiology_tech, pharmacist)
    request = db.query(ServiceRequestModel).filter(
        ServiceRequestModel.id == request_id,
        ServiceRequestModel.provider_id == current_user.id
    ).first()
    
    if not request:
        raise HTTPException(status_code=404, detail="Request not found")
    
    request.result = data.get('result', '')
    request.status = "completed"
    request.completed_at = datetime.utcnow()
    db.commit()
    
    return {"message": "Service completed successfully"}
