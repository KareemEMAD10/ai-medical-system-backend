from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime
from app.core.security import check_lab_tech, get_current_user
from app.infrastructure.database.session import get_db
from app.infrastructure.models.user_model import UserModel
from app.infrastructure.models.price_model import LabRequestModel
from app.application.services.notification_service import NotificationService

router = APIRouter(prefix="/lab-techs", tags=["Lab Technicians"])

@router.get("/pending-tests")
def get_pending_tests(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_lab_tech)
):
    tests = db.query(LabRequestModel).filter(
        LabRequestModel.status == "pending"
    ).all()
    
    result = []
    for t in tests:
        patient = db.query(UserModel).filter(UserModel.id == t.patient_id).first()
        doctor = db.query(UserModel).filter(UserModel.id == t.doctor_id).first()
        result.append({
            "id": t.id,
            "patient_name": patient.username if patient else None,
            "doctor_name": doctor.username if doctor else None,
            "test_type": t.test_type,
            "test_name": t.test_name,
            "description": t.description,
            "requested_at": t.requested_at
        })
    
    return result

@router.post("/complete-test/{test_id}")
def complete_test(
    test_id: int,
    result_data: dict,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_lab_tech)
):
    test = db.query(LabRequestModel).filter(
        LabRequestModel.id == test_id,
        LabRequestModel.status == "pending"
    ).first()
    
    if not test:
        raise HTTPException(status_code=404, detail="Test request not found")
    
    test.status = "completed"
    test.lab_tech_id = current_user.id
    test.result = result_data.get("result", "")
    test.completed_at = datetime.utcnow()
    db.commit()
    
    # 🔔 إشعار للدكتور باكتمال التحليل
    notification_service = NotificationService(db)
    notification_service.send_notification_to_doctor(
        doctor_id=test.doctor_id,
        title="🧪 نتيجة تحليل جاهزة",
        message=f"تم اكتمال تحليل {test.test_name} للمريض. النتيجة متاحة للمراجعة.",
        notification_type="success"
    )
    
    # 🔔 إشعار للمريض باكتمال التحليل
    notification_service.send_notification_to_patient(
        patient_id=test.patient_id,
        title="🧪 نتيجة تحليل جاهزة",
        message=f"نتيجة تحليل {test.test_name} أصبحت جاهزة. يمكنك مراجعة طبيبك.",
        notification_type="info"
    )
    
    return {"message": "Test completed successfully", "test_id": test_id}

@router.get("/statistics")
def get_lab_tech_statistics(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_lab_tech)
):
    completed = db.query(LabRequestModel).filter(
        LabRequestModel.lab_tech_id == current_user.id,
        LabRequestModel.status == "completed"
    ).count()
    
    pending = db.query(LabRequestModel).filter(
        LabRequestModel.status == "pending"
    ).count()
    
    return {
        "completed_tests": completed,
        "pending_tests": pending
    }
