from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.security import get_current_user, check_patient, check_doctor
from app.infrastructure.database.session import get_db
from app.infrastructure.models.complaint_model import ComplaintModel, ComplaintReplyModel
from app.infrastructure.models.user_model import UserModel
from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List

router = APIRouter(prefix="/complaints", tags=["Complaints"])

# ========== Schemas ==========
class ComplaintCreate(BaseModel):
    title: str
    content: str

class ComplaintReply(BaseModel):
    complaint_id: int
    doctor_id: int
    doctor_name: str
    message: str
    action: str
    action_details: Optional[str] = None
    replied_at: Optional[datetime] = None


# ========== 1. إنشاء شكوى جديدة ==========
@router.post("")
def create_complaint(
    data: ComplaintCreate,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_patient)
):
    complaint = ComplaintModel(
        patient_id=current_user.id,
        patient_name=current_user.username,
        title=data.title,
        content=data.content,
        status="pending",
        created_at=datetime.utcnow()
    )
    db.add(complaint)
    db.commit()
    db.refresh(complaint)
    return {"message": "تم إرسال الشكوى بنجاح", "id": complaint.id}


# ========== 2. جلب جميع الشكاوى (حسب الدور) ==========
@router.get("")
def get_all_complaints(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    if current_user.role == "doctor":
        complaints = db.query(ComplaintModel).order_by(ComplaintModel.created_at.desc()).all()
    else:
        complaints = db.query(ComplaintModel).filter(
            ComplaintModel.patient_id == current_user.id
        ).order_by(ComplaintModel.created_at.desc()).all()
    
    result = []
    for c in complaints:
        patient = db.query(UserModel).filter(UserModel.id == c.patient_id).first()
        
        # جلب الردود
        replies = db.query(ComplaintReplyModel).filter(
            ComplaintReplyModel.complaint_id == c.id
        ).order_by(ComplaintReplyModel.created_at.asc()).all()
        
        result.append({
            "id": c.id,
            "patient_id": c.patient_id,
            "patient_name": patient.username if patient else c.patient_name,
            "title": c.title,
            "content": c.content,
            "status": c.status,
            "created_at": c.created_at,
            "replied_at": c.replied_at,
            "replies": [
                {
                    "id": r.id,
                    "doctor_id": r.doctor_id,
                    "doctor_name": r.doctor_name,
                    "message": r.message,
                    "action": r.action,
                    "action_details": r.action_details,
                    "created_at": r.created_at
                } for r in replies
            ]
        })
    return result


# ========== 3. جلب شكاوى الدكتور (جميع الشكاوى مع الردود) ==========
@router.get("/doctor")
def get_doctor_complaints(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_doctor)
):
    complaints = db.query(ComplaintModel).order_by(ComplaintModel.created_at.desc()).all()
    result = []
    for c in complaints:
        patient = db.query(UserModel).filter(UserModel.id == c.patient_id).first()
        
        # جلب الردود
        replies = db.query(ComplaintReplyModel).filter(
            ComplaintReplyModel.complaint_id == c.id
        ).order_by(ComplaintReplyModel.created_at.asc()).all()
        
        result.append({
            "id": c.id,
            "patient_id": c.patient_id,
            "patient_name": patient.username if patient else c.patient_name,
            "title": c.title,
            "content": c.content,
            "status": c.status,
            "created_at": c.created_at,
            "replied_at": c.replied_at,
            "replies": [
                {
                    "id": r.id,
                    "doctor_id": r.doctor_id,
                    "doctor_name": r.doctor_name,
                    "message": r.message,
                    "action": r.action,
                    "action_details": r.action_details,
                    "created_at": r.created_at
                } for r in replies
            ]
        })
    return result


# ========== 4. جلب شكاوى مريض معين (للدكتور) ==========
@router.get("/patient/{patient_id}")
def get_patient_complaints(
    patient_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_doctor)
):
    """جلب جميع شكاوى مريض معين مع الردود"""
    patient = db.query(UserModel).filter(UserModel.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="المريض غير موجود")
    
    complaints = db.query(ComplaintModel).filter(
        ComplaintModel.patient_id == patient_id
    ).order_by(ComplaintModel.created_at.desc()).all()
    
    result = []
    for c in complaints:
        replies = db.query(ComplaintReplyModel).filter(
            ComplaintReplyModel.complaint_id == c.id
        ).order_by(ComplaintReplyModel.created_at.asc()).all()
        
        result.append({
            "id": c.id,
            "title": c.title,
            "content": c.content,
            "status": c.status,
            "created_at": c.created_at,
            "replied_at": c.replied_at,
            "replies": [
                {
                    "id": r.id,
                    "doctor_id": r.doctor_id,
                    "doctor_name": r.doctor_name,
                    "message": r.message,
                    "action": r.action,
                    "action_details": r.action_details,
                    "created_at": r.created_at
                } for r in replies
            ]
        })
    
    return {
        "patient_id": patient.id,
        "patient_name": patient.username,
        "complaints": result
    }


# ========== 5. جلب شكاوى المريض الحالي ==========
@router.get("/my")
def get_my_complaints(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_patient)
):
    complaints = db.query(ComplaintModel).filter(
        ComplaintModel.patient_id == current_user.id
    ).order_by(ComplaintModel.created_at.desc()).all()
    
    result = []
    for complaint in complaints:
        replies = db.query(ComplaintReplyModel).filter(
            ComplaintReplyModel.complaint_id == complaint.id
        ).order_by(ComplaintReplyModel.created_at.asc()).all()
        
        result.append({
            "id": complaint.id,
            "title": complaint.title,
            "content": complaint.content,
            "status": complaint.status,
            "created_at": complaint.created_at,
            "replied_at": complaint.replied_at,
            "replies": [
                {
                    "id": r.id,
                    "doctor_id": r.doctor_id,
                    "doctor_name": r.doctor_name,
                    "message": r.message,
                    "action": r.action,
                    "action_details": r.action_details,
                    "created_at": r.created_at
                } for r in replies
            ]
        })
    
    return result


# ========== 6. جلب تفاصيل شكوى معينة مع الردود ==========
@router.get("/{complaint_id}")
def get_complaint_details(
    complaint_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    complaint = db.query(ComplaintModel).filter(ComplaintModel.id == complaint_id).first()
    
    if not complaint:
        raise HTTPException(status_code=404, detail="الشكوى غير موجودة")
    
    if current_user.role != "doctor" and complaint.patient_id != current_user.id:
        raise HTTPException(status_code=403, detail="غير مصرح لك بالوصول إلى هذه الشكوى")
    
    replies = db.query(ComplaintReplyModel).filter(
        ComplaintReplyModel.complaint_id == complaint_id
    ).order_by(ComplaintReplyModel.created_at.asc()).all()
    
    patient = db.query(UserModel).filter(UserModel.id == complaint.patient_id).first()
    
    return {
        "id": complaint.id,
        "patient_id": complaint.patient_id,
        "patient_name": patient.username if patient else complaint.patient_name,
        "title": complaint.title,
        "content": complaint.content,
        "status": complaint.status,
        "created_at": complaint.created_at,
        "replied_at": complaint.replied_at,
        "replies": [
            {
                "id": r.id,
                "doctor_id": r.doctor_id,
                "doctor_name": r.doctor_name,
                "message": r.message,
                "action": r.action,
                "action_details": r.action_details,
                "created_at": r.created_at
            } for r in replies
        ]
    }


# ========== 7. الرد على شكوى (مع حفظ الرد في جدول الردود) ==========
@router.post("/{complaint_id}/reply")
def reply_to_complaint(
    complaint_id: int,
    reply_data: ComplaintReply,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_doctor)
):
    complaint = db.query(ComplaintModel).filter(ComplaintModel.id == complaint_id).first()
    
    if not complaint:
        raise HTTPException(status_code=404, detail="الشكوى غير موجودة")
    
    # إنشاء رد جديد
    new_reply = ComplaintReplyModel(
        complaint_id=complaint_id,
        doctor_id=reply_data.doctor_id,
        doctor_name=reply_data.doctor_name,
        message=reply_data.message,
        action=reply_data.action,
        action_details=reply_data.action_details,
        created_at=datetime.utcnow()
    )
    
    db.add(new_reply)
    
    # تحديث حالة الشكوى
    complaint.status = "replied"
    complaint.replied_at = datetime.utcnow()
    
    db.commit()
    db.refresh(new_reply)
    
    return {
        "success": True,
        "message": "تم إرسال الرد وحفظه بنجاح",
        "complaint_id": complaint_id,
        "reply": {
            "id": new_reply.id,
            "doctor_id": new_reply.doctor_id,
            "doctor_name": new_reply.doctor_name,
            "message": new_reply.message,
            "action": new_reply.action,
            "action_details": new_reply.action_details,
            "created_at": new_reply.created_at
        }
    }
