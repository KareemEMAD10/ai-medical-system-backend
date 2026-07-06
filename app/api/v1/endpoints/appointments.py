from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from app.core.security import get_current_user, check_patient, check_doctor, check_admin
from app.infrastructure.database.session import get_db
from app.infrastructure.models.user_model import UserModel
from app.infrastructure.models.appointment_model import AppointmentModel
from app.infrastructure.models.notification_model import NotificationModel
from app.infrastructure.models.medical_record_model import MedicalRecordModel
from pydantic import BaseModel
from sqlalchemy import desc

router = APIRouter(prefix="/appointments", tags=["Appointments"])

# ===== Schemas =====
class AppointmentCreate(BaseModel):
    doctor_id: int
    complaint: str
    scheduled_date: str

class AppointmentUpdate(BaseModel):
    complaint: Optional[str] = None
    scheduled_date: Optional[str] = None
    notes: Optional[str] = None

class PaymentRequest(BaseModel):
    fee: float
    payment_method: str = "cash"

# ============================================================
# ===== حجز موعد =====
# ============================================================
@router.post("/book")
def book_appointment(
    data: AppointmentCreate,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_patient)
):
    try:
        doctor = db.query(UserModel).filter(
            UserModel.id == data.doctor_id,
            UserModel.role == "doctor"
        ).first()
        
        if not doctor:
            raise HTTPException(status_code=404, detail="Doctor not found")
        
        appointment = AppointmentModel(
            patient_id=current_user.id,
            doctor_id=data.doctor_id,
            complaint=data.complaint,
            scheduled_date=datetime.fromisoformat(data.scheduled_date),
            status="pending"
        )
        
        db.add(appointment)
        db.commit()
        db.refresh(appointment)
        
        # ===== إشعار للدكتور =====
        doctor_notification = NotificationModel(
            user_id=data.doctor_id,
            title="📅 موعد جديد",
            message=f"المريض {current_user.username} حجز موعد في {datetime.fromisoformat(data.scheduled_date).strftime('%Y-%m-%d %H:%M')}",
            type="info"
        )
        db.add(doctor_notification)
        
        # ===== إشعار للمريض =====
        patient_notification = NotificationModel(
            user_id=current_user.id,
            title="✅ تم حجز موعدك",
            message=f"تم حجز موعدك مع د.{doctor.username} في {datetime.fromisoformat(data.scheduled_date).strftime('%Y-%m-%d %H:%M')}، في انتظار موافقة الدكتور",
            type="success"
        )
        db.add(patient_notification)
        db.commit()
        
        return {"message": "Appointment booked successfully", "id": appointment.id}
    except Exception as e:
        print(f"Error booking appointment: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ============================================================
# ===== جلب مواعيدي =====
# ============================================================
@router.get("/my")
def get_my_appointments(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    try:
        if current_user.role == "patient":
            appointments = db.query(AppointmentModel).filter(
                AppointmentModel.patient_id == current_user.id
            ).order_by(desc(AppointmentModel.scheduled_date)).all()
        elif current_user.role == "doctor":
            appointments = db.query(AppointmentModel).filter(
                AppointmentModel.doctor_id == current_user.id
            ).order_by(desc(AppointmentModel.scheduled_date)).all()
        else:
            appointments = db.query(AppointmentModel).order_by(desc(AppointmentModel.scheduled_date)).all()
        
        result = []
        for apt in appointments:
            doctor = db.query(UserModel).filter(UserModel.id == apt.doctor_id).first()
            patient = db.query(UserModel).filter(UserModel.id == apt.patient_id).first()
            
            result.append({
                "id": apt.id,
                "patient_id": apt.patient_id,
                "doctor_id": apt.doctor_id,
                "doctor_name": doctor.username if doctor else None,
                "patient_name": patient.username if patient else None,
                "complaint": apt.complaint,
                "scheduled_date": apt.scheduled_date.isoformat() if apt.scheduled_date else None,
                "status": apt.status,
                "created_at": apt.created_at.isoformat() if apt.created_at else None,
                "fee": apt.fee,
                "is_paid": apt.is_paid,
                "payment_status": apt.payment_status,
                "payment_method": apt.payment_method,
                "payment_date": apt.payment_date.isoformat() if apt.payment_date else None,
                "notes": apt.notes,
                "reject_reason": apt.reject_reason
            })
        
        return result
    except Exception as e:
        print(f"Error getting appointments: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ============================================================
# ===== جلب جميع المواعيد (للاAdmin) =====
# ============================================================
@router.get("/all")
def get_all_appointments(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    """جلب جميع المواعيد (للاAdmin فقط)"""
    appointments = db.query(AppointmentModel).order_by(desc(AppointmentModel.scheduled_date)).all()
    
    result = []
    for apt in appointments:
        doctor = db.query(UserModel).filter(UserModel.id == apt.doctor_id).first()
        patient = db.query(UserModel).filter(UserModel.id == apt.patient_id).first()
        
        result.append({
            "id": apt.id,
            "doctor_id": apt.doctor_id,
            "doctor_name": doctor.username if doctor else None,
            "patient_id": apt.patient_id,
            "patient_name": patient.username if patient else None,
            "complaint": apt.complaint,
            "scheduled_date": apt.scheduled_date.isoformat() if apt.scheduled_date else None,
            "status": apt.status,
            "created_at": apt.created_at,
            "fee": apt.fee,
            "is_paid": apt.is_paid
        })
    
    return result

# ============================================================
# ===== الموافقة على موعد =====
# ============================================================
@router.put("/{appointment_id}/approve")
def approve_appointment(
    appointment_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_doctor)
):
    try:
        appointment = db.query(AppointmentModel).filter(
            AppointmentModel.id == appointment_id,
            AppointmentModel.doctor_id == current_user.id
        ).first()
        
        if not appointment:
            raise HTTPException(status_code=404, detail="Appointment not found")
        
        if appointment.status != "pending":
            raise HTTPException(status_code=400, detail="تم معالجة هذا الموعد بالفعل")
        
        appointment.status = "approved"
        appointment.approved_at = datetime.utcnow()
        db.commit()
        db.refresh(appointment)
        
        # ===== إشعار للمريض =====
        patient = db.query(UserModel).filter(UserModel.id == appointment.patient_id).first()
        patient_notification = NotificationModel(
            user_id=appointment.patient_id,
            title="✅ تمت الموافقة على موعدك",
            message=f"تمت الموافقة على موعدك مع د.{current_user.username} في {appointment.scheduled_date.strftime('%Y-%m-%d %H:%M')}، يرجى دفع رسوم الكشف",
            type="success"
        )
        db.add(patient_notification)
        db.commit()
        
        return {"message": "Appointment approved successfully", "appointment_id": appointment_id}
    except Exception as e:
        print(f"Error approving appointment: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ============================================================
# ===== رفض موعد =====
# ============================================================
@router.put("/{appointment_id}/reject")
def reject_appointment(
    appointment_id: int,
    data: dict,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_doctor)
):
    appointment = db.query(AppointmentModel).filter(
        AppointmentModel.id == appointment_id,
        AppointmentModel.doctor_id == current_user.id
    ).first()
    
    if not appointment:
        raise HTTPException(status_code=404, detail="Appointment not found")
    
    if appointment.status != "pending":
        raise HTTPException(status_code=400, detail="تم معالجة هذا الموعد بالفعل")
    
    appointment.status = "rejected"
    appointment.reject_reason = data.get("reason", "")
    db.commit()
    db.refresh(appointment)
    
    # ===== إشعار للمريض =====
    patient = db.query(UserModel).filter(UserModel.id == appointment.patient_id).first()
    patient_notification = NotificationModel(
        user_id=appointment.patient_id,
        title="❌ تم رفض موعدك",
        message=f"تم رفض موعدك مع د.{current_user.username}" + (f" - السبب: {data.get('reason', '')}" if data.get("reason") else ""),
        type="error"
    )
    db.add(patient_notification)
    db.commit()
    
    return {"message": "Appointment rejected successfully"}

# ============================================================
# ===== تعديل موعد =====
# ============================================================
@router.put("/{appointment_id}/reschedule")
def reschedule_appointment(
    appointment_id: int,
    data: dict,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_doctor)
):
    appointment = db.query(AppointmentModel).filter(AppointmentModel.id == appointment_id).first()
    if not appointment:
        raise HTTPException(status_code=404, detail="Appointment not found")
    
    if appointment.status in ["completed", "cancelled", "in_progress"]:
        raise HTTPException(status_code=400, detail="لا يمكن تعديل هذا الموعد")
    
    old_date = appointment.scheduled_date
    appointment.scheduled_date = datetime.fromisoformat(data['new_date'])
    appointment.status = "rescheduled"
    db.commit()
    db.refresh(appointment)
    
    # ===== إشعار للمريض =====
    patient = db.query(UserModel).filter(UserModel.id == appointment.patient_id).first()
    patient_notification = NotificationModel(
        user_id=appointment.patient_id,
        title="📅 تم تعديل موعدك",
        message=f"تم تعديل موعدك من {old_date.strftime('%Y-%m-%d %H:%M')} إلى {appointment.scheduled_date.strftime('%Y-%m-%d %H:%M')}، في انتظار تأكيدك",
        type="info"
    )
    db.add(patient_notification)
    db.commit()
    
    return {"message": "Appointment rescheduled successfully"}

# ============================================================
# ===== إلغاء موعد (للمريض) =====
# ============================================================
@router.put("/{appointment_id}/cancel")
def cancel_appointment(
    appointment_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_patient)
):
    appointment = db.query(AppointmentModel).filter(
        AppointmentModel.id == appointment_id,
        AppointmentModel.patient_id == current_user.id
    ).first()
    
    if not appointment:
        raise HTTPException(status_code=404, detail="الموعد غير موجود")
    
    if appointment.status in ["completed", "cancelled", "in_progress"]:
        raise HTTPException(status_code=400, detail="لا يمكن إلغاء هذا الموعد")
    
    appointment.status = "cancelled"
    db.commit()
    db.refresh(appointment)
    
    # ===== إشعار للدكتور =====
    doctor_notification = NotificationModel(
        user_id=appointment.doctor_id,
        title="❌ تم إلغاء موعد",
        message=f"المريض {current_user.username} ألغى الموعد في {appointment.scheduled_date.strftime('%Y-%m-%d %H:%M')}",
        type="error"
    )
    db.add(doctor_notification)
    db.commit()
    
    return {"message": "تم إلغاء الموعد", "appointment_id": appointment_id}

# ============================================================
# ===== دفع الكشف =====
# ============================================================
@router.post("/{appointment_id}/pay")
def pay_appointment(
    appointment_id: int,
    payment_data: PaymentRequest,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_patient)
):
    """دفع رسوم الكشف"""
    appointment = db.query(AppointmentModel).filter(
        AppointmentModel.id == appointment_id,
        AppointmentModel.patient_id == current_user.id
    ).first()
    
    if not appointment:
        raise HTTPException(status_code=404, detail="الموعد غير موجود")
    
    if appointment.status != "approved":
        raise HTTPException(status_code=400, detail="لا يمكن الدفع إلا بعد موافقة الدكتور")
    
    if appointment.is_paid:
        raise HTTPException(status_code=400, detail="تم دفع هذا الكشف بالفعل")
    
    # تحديث بيانات الدفع
    appointment.fee = payment_data.fee
    appointment.payment_method = payment_data.payment_method
    appointment.is_paid = True
    appointment.payment_status = "paid"
    appointment.payment_date = datetime.utcnow()
    appointment.status = "paid"
    
    db.commit()
    db.refresh(appointment)
    
    # ===== إشعار للدكتور =====
    doctor_notification = NotificationModel(
        user_id=appointment.doctor_id,
        title="💰 تم دفع الكشف",
        message=f"المريض {current_user.username} دفع رسوم الكشف ({payment_data.fee} ج.م) - في انتظار الدخول",
        type="payment"
    )
    db.add(doctor_notification)
    
    # ===== إشعار للمريض =====
    patient_notification = NotificationModel(
        user_id=current_user.id,
        title="✅ تم دفع الكشف بنجاح",
        message=f"تم دفع {payment_data.fee} ج.م بنجاح، يمكنك الدخول إلى عيادة الدكتور",
        type="success"
    )
    db.add(patient_notification)
    db.commit()
    
    return {
        "message": "تم دفع الكشف بنجاح",
        "appointment_id": appointment.id,
        "fee": appointment.fee,
        "payment_method": appointment.payment_method,
        "payment_date": appointment.payment_date,
        "status": appointment.status
    }

# ============================================================
# ===== تأكيد دخول المريض (للدكتور) =====
# ============================================================
@router.put("/{appointment_id}/confirm-entry")
def confirm_patient_entry(
    appointment_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_doctor)
):
    """تأكيد دخول المريض للكشف (للدكتور فقط)"""
    appointment = db.query(AppointmentModel).filter(
        AppointmentModel.id == appointment_id,
        AppointmentModel.doctor_id == current_user.id
    ).first()
    
    if not appointment:
        raise HTTPException(status_code=404, detail="الموعد غير موجود")
    
    if appointment.status != "paid":
        raise HTTPException(status_code=400, detail="لم يتم دفع الكشف بعد")
    
    if appointment.status == "in_progress":
        raise HTTPException(status_code=400, detail="المريض بالفعل في الكشف")
    
    # تحديث الحالة
    appointment.status = "in_progress"
    appointment.approved_at = datetime.utcnow()
    db.commit()
    db.refresh(appointment)
    
    # ===== إشعار للمريض =====
    patient = db.query(UserModel).filter(UserModel.id == appointment.patient_id).first()
    patient_notification = NotificationModel(
        user_id=appointment.patient_id,
        title="👨‍⚕️ تم دخولك للكشف",
        message=f"تم تأكيد دخولك إلى عيادة د.{current_user.username}، الدكتور في انتظارك",
        type="info"
    )
    db.add(patient_notification)
    
    # ===== إشعار للدكتور =====
    doctor_notification = NotificationModel(
        user_id=current_user.id,
        title="👨‍⚕️ دخل المريض",
        message=f"المريض {patient.username if patient else ''} دخل إلى الكشف",
        type="info"
    )
    db.add(doctor_notification)
    db.commit()
    
    return {
        "message": "تم تأكيد دخول المريض للكشف",
        "appointment_id": appointment.id,
        "status": appointment.status
    }

# ============================================================
# ===== إنهاء الكشف وإنشاء سجل طبي (للدكتور) =====
# ============================================================
@router.put("/{appointment_id}/complete")
def complete_appointment(
    appointment_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_doctor)
):
    """إنهاء الكشف وإنشاء سجل طبي تلقائياً (للدكتور)"""
    appointment = db.query(AppointmentModel).filter(
        AppointmentModel.id == appointment_id,
        AppointmentModel.doctor_id == current_user.id
    ).first()
    
    if not appointment:
        raise HTTPException(status_code=404, detail="الموعد غير موجود")
    
    if appointment.status != "in_progress":
        raise HTTPException(status_code=400, detail="المريض لم يدخل الكشف بعد")
    
    # تحديث حالة الموعد
    appointment.status = "completed"
    appointment.completed_at = datetime.utcnow()
    db.commit()
    db.refresh(appointment)
    
    # ============================================================
    # ===== إنشاء سجل طبي تلقائياً =====
    # ============================================================
    try:
        # جلب المريض
        patient = db.query(UserModel).filter(UserModel.id == appointment.patient_id).first()
        
        medical_record = MedicalRecordModel(
            patient_id=appointment.patient_id,
            doctor_id=appointment.doctor_id,
            chief_complaint=appointment.complaint or "تم الكشف",
            symptoms=[],
            vital_signs={},
            differential_diagnosis=[],
            diagnosis="تم الكشف - يرجى إضافة التشخيص من قبل الدكتور",
            treatment_plan="",
            notes=f"كشف تم في {appointment.scheduled_date.strftime('%Y-%m-%d %H:%M')}",
            is_chronic=False,
            is_approved=True,
            created_at=datetime.utcnow()
        )
        db.add(medical_record)
        db.commit()
        db.refresh(medical_record)
        
        # ===== إشعار للمريض =====
        patient_notification = NotificationModel(
            user_id=appointment.patient_id,
            title="📋 تم إضافة كشف طبي جديد",
            message=f"تم إضافة كشفك الطبي مع د.{current_user.username} إلى سجلاتك",
            type="success"
        )
        db.add(patient_notification)
        db.commit()
        
        return {
            "message": "تم إنهاء الكشف وإضافة السجل الطبي بنجاح",
            "appointment_id": appointment.id,
            "medical_record_id": medical_record.id,
            "status": appointment.status
        }
        
    except Exception as e:
        print(f"Error creating medical record: {e}")
        return {
            "message": "تم إنهاء الكشف ولكن حدث خطأ في إنشاء السجل الطبي",
            "appointment_id": appointment.id,
            "status": appointment.status,
            "error": str(e)
        }

# ============================================================
# ===== التحقق من حالة الدفع =====
# ============================================================
@router.get("/{appointment_id}/payment-status")
def get_payment_status(
    appointment_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """التحقق من حالة الدفع"""
    appointment = db.query(AppointmentModel).filter(
        AppointmentModel.id == appointment_id,
        (AppointmentModel.patient_id == current_user.id) | (AppointmentModel.doctor_id == current_user.id)
    ).first()
    
    if not appointment:
        raise HTTPException(status_code=404, detail="الموعد غير موجود")
    
    return {
        "appointment_id": appointment.id,
        "is_paid": appointment.is_paid,
        "payment_status": appointment.payment_status,
        "fee": appointment.fee,
        "payment_method": appointment.payment_method,
        "payment_date": appointment.payment_date.isoformat() if appointment.payment_date else None
    }

# ============================================================
# ===== جلب مواعيد اليوم للدكتور =====
# ============================================================
@router.get("/today")
def get_today_appointments(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_doctor)
):
    """جلب مواعيد اليوم للدكتور"""
    today = datetime.utcnow().date()
    start_of_day = datetime(today.year, today.month, today.day, 0, 0, 0)
    end_of_day = datetime(today.year, today.month, today.day, 23, 59, 59)
    
    appointments = db.query(AppointmentModel).filter(
        AppointmentModel.doctor_id == current_user.id,
        AppointmentModel.scheduled_date >= start_of_day,
        AppointmentModel.scheduled_date <= end_of_day
    ).order_by(AppointmentModel.scheduled_date).all()
    
    result = []
    for apt in appointments:
        patient = db.query(UserModel).filter(UserModel.id == apt.patient_id).first()
        result.append({
            "id": apt.id,
            "patient_id": apt.patient_id,
            "patient_name": patient.username if patient else None,
            "complaint": apt.complaint,
            "scheduled_date": apt.scheduled_date.isoformat(),
            "status": apt.status,
            "is_paid": apt.is_paid,
            "fee": apt.fee
        })
    
    return result