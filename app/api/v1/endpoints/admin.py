from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime, timedelta
from sqlalchemy import func
from collections import defaultdict
from app.core.security import check_admin
from app.infrastructure.database.session import get_db
from app.infrastructure.models.user_model import UserModel
from app.infrastructure.models.price_model import ServicePriceModel, LabRequestModel, RadiologyRequestModel, PrescriptionModel
from app.infrastructure.models.medical_record_model import MedicalRecordModel
from app.infrastructure.models.financial_model import EarningRecordModel, FinancialTransactionModel
from app.infrastructure.models.salary_model import SalaryModel, PayrollModel
from app.infrastructure.models.stock_model import StockRequestModel
from app.infrastructure.ai.big_data_analyzer import BigDataAnalyzer
from app.infrastructure.ai.ml_predictor import ChronicDiseasePredictor

router = APIRouter(prefix="/admin", tags=["Admin"])
big_data = BigDataAnalyzer()
ml_predictor = ChronicDiseasePredictor()

# ==================== 📊 Existing Endpoints ====================

@router.get("/pending-verifications")
def get_pending_verifications(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    pending = db.query(UserModel).filter(
        UserModel.role.in_(["pharmacist", "lab_tech", "radiology_tech"]),
        UserModel.is_verified == False
    ).all()
    return pending

@router.post("/verify-user/{user_id}")
def verify_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    user = db.query(UserModel).filter(UserModel.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    user.is_verified = True
    db.commit()
    return {"message": f"User {user.username} verified successfully"}

# ============================================================
# ====== DASHBOARD STATS (نفس Finance Manager بالضبط) ======
# ============================================================
@router.get("/dashboard-stats")
def get_dashboard_stats(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    from app.infrastructure.models.financial_model import EarningRecordModel, FinancialTransactionModel
    from app.infrastructure.models.medical_record_model import MedicalRecordModel
    from app.infrastructure.models.appointment_model import AppointmentModel
    from app.infrastructure.models.complaint_model import ComplaintModel
    from app.infrastructure.models.ai_models import AIReviewRequestModel
    from app.infrastructure.models.price_model import LabRequestModel, RadiologyRequestModel, PrescriptionModel
    from app.infrastructure.models.salary_model import SalaryModel, PayrollModel
    from app.infrastructure.models.stock_model import StockRequestModel
    from sqlalchemy import func
    
    # ===== إحصائيات المستخدمين =====
    total_users = db.query(UserModel).count()
    total_doctors = db.query(UserModel).filter(UserModel.role == "doctor").count()
    total_patients = db.query(UserModel).filter(UserModel.role == "patient").count()
    total_pharmacists = db.query(UserModel).filter(UserModel.role == "pharmacist").count()
    total_lab_techs = db.query(UserModel).filter(UserModel.role == "lab_tech").count()
    total_radiology_techs = db.query(UserModel).filter(UserModel.role == "radiology_tech").count()
    
    # ===== الإحصائيات العامة =====
    total_medical_records = db.query(MedicalRecordModel).count()
    total_appointments = db.query(AppointmentModel).count()
    total_complaints = db.query(ComplaintModel).count()
    total_ai_requests = db.query(AIReviewRequestModel).count()
    
    # ============================================================
    # ===== الإيرادات (نفس Finance Manager بالضبط) =====
    # ============================================================
    
    # 1. الصيدلية
    pharmacy_revenue = db.query(func.sum(PrescriptionModel.total_amount)).filter(
        PrescriptionModel.status == "dispensed"
    ).scalar() or 0
    
    # 2. التحاليل - استخدم amount (نفس Finance Manager)
    lab_paid = db.query(func.sum(LabRequestModel.amount)).filter(
        LabRequestModel.status == "paid"
    ).scalar() or 0
    
    lab_completed = db.query(func.sum(LabRequestModel.amount)).filter(
        LabRequestModel.status == "completed"
    ).scalar() or 0
    
    lab_revenue = lab_paid + lab_completed
    
    # 3. الأشعة - استخدم total_amount (نفس Finance Manager)
    radiology_paid = db.query(func.sum(RadiologyRequestModel.total_amount)).filter(
        RadiologyRequestModel.status == "paid"
    ).scalar() or 0
    
    radiology_completed = db.query(func.sum(RadiologyRequestModel.total_amount)).filter(
        RadiologyRequestModel.status == "completed"
    ).scalar() or 0
    
    radiology_revenue = radiology_paid + radiology_completed
    
    # 4. الكشوفات
    records_revenue = db.query(func.sum(EarningRecordModel.amount)).filter(
        EarningRecordModel.is_withdrawn == False
    ).scalar() or 0
    
    # 5. إجمالي الإيرادات
    total_revenue = pharmacy_revenue + lab_revenue + radiology_revenue + records_revenue
    
    # ============================================================
    # ===== المصروفات (نفس Finance Manager) =====
    # ============================================================
    total_expenses = db.query(func.sum(PayrollModel.net_amount)).filter(
        PayrollModel.status == "paid"
    ).scalar() or 0
    
    # ===== صافي الربح =====
    net_profit = total_revenue - total_expenses
    
    # ===== المرتبات غير المدفوعة =====
    pending_payroll = db.query(func.sum(PayrollModel.net_amount)).filter(
        PayrollModel.status == "pending"
    ).scalar() or 0
    
    # ===== طلبات المخزون المعلقة =====
    pending_stock_requests = db.query(StockRequestModel).filter(
        StockRequestModel.status == "pending"
    ).count()
    
    return {
        # ===== المستخدمين =====
        "total_users": total_users,
        "total_doctors": total_doctors,
        "total_patients": total_patients,
        "total_pharmacists": total_pharmacists,
        "total_lab_techs": total_lab_techs,
        "total_radiology_techs": total_radiology_techs,
        
        # ===== الإحصائيات العامة =====
        "total_medical_records": total_medical_records,
        "total_appointments": total_appointments,
        "total_complaints": total_complaints,
        "total_ai_requests": total_ai_requests,
        
        # ===== الإحصائيات المالية (نفس Finance Manager) =====
        "total_revenue": float(total_revenue),
        "pharmacy_revenue": float(pharmacy_revenue),
        "lab_revenue": float(lab_revenue),
        "radiology_revenue": float(radiology_revenue),
        "records_revenue": float(records_revenue),
        "total_expenses": float(total_expenses),
        "net_profit": float(net_profit),
        "profit_margin": float((net_profit / total_revenue * 100) if total_revenue > 0 else 0),
        "pending_payroll": float(pending_payroll),
        "pending_stock_requests": pending_stock_requests
    }

# ============================================================
# ====== باقي الـ Endpoints (بدون تغيير) ======
# ============================================================

@router.get("/users")
def get_all_users(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    users = db.query(UserModel).all()
    return [{
        "id": u.id,
        "username": u.username,
        "email": u.email,
        "role": u.role,
        "is_verified": u.is_verified,
        "created_at": u.created_at
    } for u in users]

@router.post("/predict-chronic-risk")
def predict_chronic_risk(
    patient_data: dict,
    current_user: UserModel = Depends(check_admin)
):
    prediction = ml_predictor.predict_risk(patient_data)
    return prediction

@router.delete("/users/{user_id}")
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    """حذف مستخدم وجميع بياناته المرتبطة من قاعدة البيانات بالكامل"""
    from app.infrastructure.models.medical_record_model import MedicalRecordModel
    from app.infrastructure.models.price_model import PrescriptionModel, LabRequestModel, RadiologyRequestModel, ServicePriceModel
    from app.infrastructure.models.financial_model import EarningRecordModel, FinancialTransactionModel
    from app.infrastructure.models.ai_models import AIReviewRequestModel
    from app.infrastructure.models.appointment_model import AppointmentModel
    from app.infrastructure.models.attendance_model import AttendanceModel, WorkingHoursModel
    from app.infrastructure.models.salary_model import SalaryModel, PayrollModel
    
    # التحقق من وجود المستخدم
    user = db.query(UserModel).filter(UserModel.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="المستخدم غير موجود")
    
    # منع حذف المدير
    if user.role == "admin":
        raise HTTPException(status_code=403, detail="لا يمكن حذف حساب المدير")
    
    # منع حذف النفس
    if user.id == current_user.id:
        raise HTTPException(status_code=403, detail="لا يمكن حذف حسابك الخاص")
    
    try:
        # 1. حذف سجلات الحضور والانصراف
        db.query(AttendanceModel).filter(AttendanceModel.user_id == user_id).delete(synchronize_session=False)
        
        # 2. حذف المرتبات وكشوف المرتبات
        db.query(PayrollModel).filter(PayrollModel.user_id == user_id).delete(synchronize_session=False)
        db.query(SalaryModel).filter(SalaryModel.user_id == user_id).delete(synchronize_session=False)
        
        # 3. حذف السجلات الطبية (كطبيب أو مريض)
        db.query(MedicalRecordModel).filter(
            (MedicalRecordModel.doctor_id == user_id) | 
            (MedicalRecordModel.patient_id == user_id)
        ).delete(synchronize_session=False)
        
        # 4. حذف الروشتات
        db.query(PrescriptionModel).filter(
            (PrescriptionModel.doctor_id == user_id) | 
            (PrescriptionModel.patient_id == user_id) |
            (PrescriptionModel.pharmacist_id == user_id)
        ).delete(synchronize_session=False)
        
        # 5. حذف طلبات التحاليل
        db.query(LabRequestModel).filter(
            (LabRequestModel.doctor_id == user_id) | 
            (LabRequestModel.patient_id == user_id) |
            (LabRequestModel.lab_tech_id == user_id)
        ).delete(synchronize_session=False)
        
        # 6. حذف طلبات الأشعة
        db.query(RadiologyRequestModel).filter(
            (RadiologyRequestModel.doctor_id == user_id) | 
            (RadiologyRequestModel.patient_id == user_id) |
            (RadiologyRequestModel.radiology_tech_id == user_id)
        ).delete(synchronize_session=False)
        
        # 7. حذف طلبات شرح AI
        try:
            db.query(AIReviewRequestModel).filter(
                (AIReviewRequestModel.patient_id == user_id) | 
                (AIReviewRequestModel.doctor_id == user_id)
            ).delete(synchronize_session=False)
        except:
            pass
        
        # 8. حذف المواعيد
        try:
            db.query(AppointmentModel).filter(
                (AppointmentModel.patient_id == user_id) | 
                (AppointmentModel.doctor_id == user_id)
            ).delete(synchronize_session=False)
        except:
            pass
        
        # 9. حذف سجلات الأرباح المالية
        db.query(EarningRecordModel).filter(
            EarningRecordModel.professional_id == user_id
        ).delete(synchronize_session=False)
        
        # 10. حذف المعاملات المالية
        db.query(FinancialTransactionModel).filter(
            (FinancialTransactionModel.user_id == user_id) |
            (FinancialTransactionModel.patient_id == user_id)
        ).delete(synchronize_session=False)
        
        # 11. تحديث أسعار الخدمات (تعيين updated_by إلى NULL)
        db.query(ServicePriceModel).filter(
            ServicePriceModel.updated_by == user_id
        ).update({ServicePriceModel.updated_by: None}, synchronize_session=False)
        
        # 12. تحديث مواعيد العمل (تعيين updated_by إلى NULL)
        try:
            db.query(WorkingHoursModel).filter(
                WorkingHoursModel.updated_by == user_id
            ).update({WorkingHoursModel.updated_by: None}, synchronize_session=False)
        except:
            pass
        
        # 13. حذف المستخدم نفسه
        db.delete(user)
        db.commit()
        
        return {
            "message": f"تم حذف المستخدم {user.username} وجميع بياناته المرتبطة بنجاح",
            "user_id": user_id,
            "user_name": user.username,
            "user_role": user.role
        }
        
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"خطأ في الحذف: {str(e)}")
    
# ==================== 📊 Analytics Endpoints ====================

@router.get("/analytics/patients")
def get_patient_analytics(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    """إحصائيات المرضى (كلي، يومي، أسبوعي، شهري)"""
    now = datetime.utcnow()
    
    total_patients = db.query(UserModel).filter(UserModel.role == "patient").count()
    
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    today_patients = db.query(UserModel).filter(
        UserModel.role == "patient",
        UserModel.created_at >= today_start
    ).count()
    
    week_start = now - timedelta(days=now.weekday())
    week_patients = db.query(UserModel).filter(
        UserModel.role == "patient",
        UserModel.created_at >= week_start
    ).count()
    
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    month_patients = db.query(UserModel).filter(
        UserModel.role == "patient",
        UserModel.created_at >= month_start
    ).count()
    
    monthly_patients = []
    for i in range(5, -1, -1):
        month_date = now.replace(day=1) - timedelta(days=30*i)
        month_start_date = month_date.replace(day=1, hour=0, minute=0, second=0)
        if i == 0:
            month_end_date = now
        else:
            month_end_date = (month_date.replace(day=1) + timedelta(days=32)).replace(day=1)
        
        count = db.query(UserModel).filter(
            UserModel.role == "patient",
            UserModel.created_at >= month_start_date,
            UserModel.created_at < month_end_date
        ).count()
        
        monthly_patients.append({
            "month": month_start_date.strftime("%Y-%m"),
            "count": count
        })
    
    return {
        "total": total_patients,
        "today": today_patients,
        "this_week": week_patients,
        "this_month": month_patients,
        "monthly_trend": monthly_patients
    }


@router.get("/analytics/doctors")
def get_doctor_analytics(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    """إحصائيات الأطباء حسب التخصص"""
    doctors = db.query(UserModel).filter(UserModel.role == "doctor").all()
    
    specialty_stats = defaultdict(lambda: {"count": 0, "total_visits": 0})
    
    for doctor in doctors:
        specialty = getattr(doctor, "specialty", "عام")
        specialty_stats[specialty]["count"] += 1
        
        visits_count = db.query(MedicalRecordModel).filter(
            MedicalRecordModel.doctor_id == doctor.id
        ).count()
        specialty_stats[specialty]["total_visits"] += visits_count
    
    result = [{"specialty": k, **v} for k, v in specialty_stats.items()]
    
    return {
        "total_doctors": len(doctors),
        "by_specialty": result
    }


@router.get("/analytics/medical-records")
def get_medical_records_analytics(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    """إحصائيات الكشوفات الطبية"""
    now = datetime.utcnow()
    
    total_records = db.query(MedicalRecordModel).count()
    
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    today_records = db.query(MedicalRecordModel).filter(
        MedicalRecordModel.created_at >= today_start
    ).count()
    
    week_start = now - timedelta(days=now.weekday())
    week_records = db.query(MedicalRecordModel).filter(
        MedicalRecordModel.created_at >= week_start
    ).count()
    
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    month_records = db.query(MedicalRecordModel).filter(
        MedicalRecordModel.created_at >= month_start
    ).count()
    
    monthly_records = []
    for i in range(5, -1, -1):
        month_date = now.replace(day=1) - timedelta(days=30*i)
        month_start_date = month_date.replace(day=1, hour=0, minute=0, second=0)
        if i == 0:
            month_end_date = now
        else:
            month_end_date = (month_date.replace(day=1) + timedelta(days=32)).replace(day=1)
        
        count = db.query(MedicalRecordModel).filter(
            MedicalRecordModel.created_at >= month_start_date,
            MedicalRecordModel.created_at < month_end_date
        ).count()
        
        monthly_records.append({
            "month": month_start_date.strftime("%Y-%m"),
            "count": count
        })
    
    daily_records = []
    for i in range(6, -1, -1):
        day_date = now - timedelta(days=i)
        day_start = day_date.replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day_start + timedelta(days=1)
        
        count = db.query(MedicalRecordModel).filter(
            MedicalRecordModel.created_at >= day_start,
            MedicalRecordModel.created_at < day_end
        ).count()
        
        daily_records.append({
            "date": day_start.strftime("%Y-%m-%d"),
            "count": count
        })
    
    return {
        "total": total_records,
        "today": today_records,
        "this_week": week_records,
        "this_month": month_records,
        "monthly_trend": monthly_records,
        "daily_trend": daily_records
    }


@router.get("/analytics/lab-radiology")
def get_lab_radiology_analytics(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    """إحصائيات التحاليل والأشعة"""
    total_lab = db.query(LabRequestModel).count()
    completed_lab = db.query(LabRequestModel).filter(LabRequestModel.status == "completed").count()
    pending_lab = db.query(LabRequestModel).filter(LabRequestModel.status == "pending").count()
    
    total_radiology = db.query(RadiologyRequestModel).count()
    completed_radiology = db.query(RadiologyRequestModel).filter(RadiologyRequestModel.status == "completed").count()
    pending_radiology = db.query(RadiologyRequestModel).filter(RadiologyRequestModel.status == "pending").count()
    
    lab_revenue = db.query(func.sum(LabRequestModel.total_amount)).scalar() or 0
    radiology_revenue = db.query(func.sum(RadiologyRequestModel.total_amount)).scalar() or 0
    
    return {
        "lab": {
            "total": total_lab,
            "completed": completed_lab,
            "pending": pending_lab,
            "revenue": float(lab_revenue)
        },
        "radiology": {
            "total": total_radiology,
            "completed": completed_radiology,
            "pending": pending_radiology,
            "revenue": float(radiology_revenue)
        }
    }


@router.get("/analytics/prescriptions")
def get_prescriptions_analytics(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    """إحصائيات روشتات الصيدلية"""
    total = db.query(PrescriptionModel).count()
    dispensed = db.query(PrescriptionModel).filter(PrescriptionModel.status == "dispensed").count()
    pending = db.query(PrescriptionModel).filter(PrescriptionModel.status == "pending").count()
    
    total_revenue = db.query(func.sum(PrescriptionModel.total_amount)).scalar() or 0
    
    return {
        "total": total,
        "dispensed": dispensed,
        "pending": pending,
        "revenue": float(total_revenue)
    }


# ==================== 💰 Financial Analytics ====================

@router.get("/finance/revenue")
def get_total_revenue(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    """إجمالي الإيرادات"""
    lab_revenue = db.query(func.sum(LabRequestModel.total_amount)).scalar() or 0
    radiology_revenue = db.query(func.sum(RadiologyRequestModel.total_amount)).scalar() or 0
    pharmacy_revenue = db.query(func.sum(PrescriptionModel.total_amount)).scalar() or 0
    records_commission = db.query(func.sum(EarningRecordModel.amount)).scalar() or 0
    
    total = lab_revenue + radiology_revenue + pharmacy_revenue + records_commission
    
    now = datetime.utcnow()
    monthly_revenue = []
    for i in range(5, -1, -1):
        month_date = now.replace(day=1) - timedelta(days=30*i)
        month_start = month_date.replace(day=1, hour=0, minute=0, second=0)
        if i == 0:
            month_end = now
        else:
            month_end = (month_date.replace(day=1) + timedelta(days=32)).replace(day=1)
        
        # استخدام requested_at بدلاً من created_at لـ LabRequestModel
        lab_month = db.query(func.sum(LabRequestModel.total_amount)).filter(
            LabRequestModel.requested_at >= month_start,
            LabRequestModel.requested_at < month_end
        ).scalar() or 0
        
        # استخدام requested_at بدلاً من created_at لـ RadiologyRequestModel
        rad_month = db.query(func.sum(RadiologyRequestModel.total_amount)).filter(
            RadiologyRequestModel.requested_at >= month_start,
            RadiologyRequestModel.requested_at < month_end
        ).scalar() or 0
        
        pharm_month = db.query(func.sum(PrescriptionModel.total_amount)).filter(
            PrescriptionModel.created_at >= month_start,
            PrescriptionModel.created_at < month_end
        ).scalar() or 0
        
        monthly_revenue.append({
            "month": month_start.strftime("%Y-%m"),
            "lab": float(lab_month),
            "radiology": float(rad_month),
            "pharmacy": float(pharm_month),
            "total": float(lab_month + rad_month + pharm_month)
        })
    
    return {
        "total_revenue": float(total),
        "breakdown": {
            "lab": float(lab_revenue),
            "radiology": float(radiology_revenue),
            "pharmacy": float(pharmacy_revenue),
            "records_commission": float(records_commission)
        },
        "monthly_trend": monthly_revenue
    }


@router.get("/finance/expenses")
def get_total_expenses(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    """إجمالي المصروفات"""
    total_earnings = db.query(func.sum(EarningRecordModel.net_earning)).scalar() or 0
    
    return {
        "total_expenses": float(total_earnings),
        "breakdown": {
            "professional_earnings": float(total_earnings)
        }
    }


@router.get("/finance/profit")
def get_net_profit(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    """صافي الربح"""
    lab_revenue = db.query(func.sum(LabRequestModel.total_amount)).scalar() or 0
    radiology_revenue = db.query(func.sum(RadiologyRequestModel.total_amount)).scalar() or 0
    pharmacy_revenue = db.query(func.sum(PrescriptionModel.total_amount)).scalar() or 0
    total_revenue = lab_revenue + radiology_revenue + pharmacy_revenue
    
    total_expenses = db.query(func.sum(EarningRecordModel.net_earning)).scalar() or 0
    
    net_profit = total_revenue - total_expenses
    
    now = datetime.utcnow()
    monthly_profit = []
    for i in range(5, -1, -1):
        month_date = now.replace(day=1) - timedelta(days=30*i)
        month_start = month_date.replace(day=1, hour=0, minute=0, second=0)
        if i == 0:
            month_end = now
        else:
            month_end = (month_date.replace(day=1) + timedelta(days=32)).replace(day=1)
        
        # استخدام requested_at بدلاً من created_at لـ LabRequestModel
        lab_month = db.query(func.sum(LabRequestModel.total_amount)).filter(
            LabRequestModel.requested_at >= month_start,
            LabRequestModel.requested_at < month_end
        ).scalar() or 0
        
        # استخدام requested_at بدلاً من created_at لـ RadiologyRequestModel
        rad_month = db.query(func.sum(RadiologyRequestModel.total_amount)).filter(
            RadiologyRequestModel.requested_at >= month_start,
            RadiologyRequestModel.requested_at < month_end
        ).scalar() or 0
        
        pharm_month = db.query(func.sum(PrescriptionModel.total_amount)).filter(
            PrescriptionModel.created_at >= month_start,
            PrescriptionModel.created_at < month_end
        ).scalar() or 0
        
        revenue_month = lab_month + rad_month + pharm_month
        
        expenses_month = db.query(func.sum(EarningRecordModel.net_earning)).filter(
            EarningRecordModel.created_at >= month_start,
            EarningRecordModel.created_at < month_end
        ).scalar() or 0
        
        monthly_profit.append({
            "month": month_start.strftime("%Y-%m"),
            "revenue": float(revenue_month),
            "expenses": float(expenses_month),
            "profit": float(revenue_month - expenses_month)
        })
    
    return {
        "total_revenue": float(total_revenue),
        "total_expenses": float(total_expenses),
        "net_profit": float(net_profit),
        "profit_margin": float((net_profit / total_revenue * 100) if total_revenue > 0 else 0),
        "monthly_trend": monthly_profit
    }


@router.get("/finance/salary-distribution")
def get_salary_distribution(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    """توزيع المرتبات حسب الدور الوظيفي"""
    earnings_by_role = db.query(
        EarningRecordModel.professional_role,
        func.sum(EarningRecordModel.net_earning).label("total")
    ).group_by(EarningRecordModel.professional_role).all()
    
    result = [{"role": row[0], "total_earnings": float(row[1])} for row in earnings_by_role]
    
    return {
        "distribution": result,
        "total_all": sum(r["total_earnings"] for r in result)
    }


# ==================== 👥 Salary Management Endpoints ====================

@router.get("/salaries")
def get_all_salaries(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    """عرض جميع المرتبات"""
    salaries = db.query(
        EarningRecordModel.professional_id,
        EarningRecordModel.professional_role,
        func.sum(EarningRecordModel.net_earning).label("total_earned")
    ).group_by(
        EarningRecordModel.professional_id,
        EarningRecordModel.professional_role
    ).all()
    
    result = []
    for s in salaries:
        user = db.query(UserModel).filter(UserModel.id == s[0]).first()
        result.append({
            "professional_id": s[0],
            "name": user.username if user else None,
            "role": s[1],
            "total_earned": float(s[2])
        })
    
    return result


@router.post("/salary/doctor/{doctor_id}")
def set_doctor_salary(
    doctor_id: int,
    salary_data: dict,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    """تحديد مرتب دكتور"""
    doctor = db.query(UserModel).filter(
        UserModel.id == doctor_id,
        UserModel.role == "doctor"
    ).first()
    
    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found")
    
    return {
        "message": f"Salary configuration for Dr. {doctor.username} updated",
        "doctor_id": doctor_id,
        "data": salary_data
    }


@router.post("/salary/staff/{staff_id}")
def set_staff_salary(
    staff_id: int,
    salary_data: dict,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    """تحديد مرتب للموظفين"""
    staff = db.query(UserModel).filter(
        UserModel.id == staff_id,
        UserModel.role.in_(["pharmacist", "lab_tech", "radiology_tech"])
    ).first()
    
    if not staff:
        raise HTTPException(status_code=404, detail="Staff member not found")
    
    return {
        "message": f"Salary configuration for {staff.username} updated",
        "staff_id": staff_id,
        "data": salary_data
    }


# ============================================================
# ========== إحصائيات الأقسام ==========
# ============================================================
@router.get("/department-stats")
def get_department_stats(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    """إحصائيات الأقسام"""
    departments = {
        "الطب": db.query(UserModel).filter(UserModel.role == "doctor").count(),
        "الصيدلة": db.query(UserModel).filter(UserModel.role == "pharmacist").count(),
        "التحاليل": db.query(UserModel).filter(UserModel.role == "lab_tech").count(),
        "الأشعة": db.query(UserModel).filter(UserModel.role == "radiology_tech").count(),
        "الإدارة": db.query(UserModel).filter(UserModel.role == "admin").count(),
    }
    return departments


# ============================================================
# ========== أفضل الأطباء ==========
# ============================================================
@router.get("/top-doctors")
def get_top_doctors(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    """جلب أفضل الأطباء حسب عدد المرضى والتقييمات"""
    from app.infrastructure.models.medical_record_model import MedicalRecordModel
    from app.infrastructure.models.rating_model import DoctorRatingModel
    from sqlalchemy import func
    
    doctors = db.query(UserModel).filter(UserModel.role == "doctor").all()
    
    result = []
    for doctor in doctors:
        patients_count = db.query(MedicalRecordModel).filter(
            MedicalRecordModel.doctor_id == doctor.id
        ).distinct(MedicalRecordModel.patient_id).count()
        
        avg_rating = db.query(func.avg(DoctorRatingModel.rating)).filter(
            DoctorRatingModel.doctor_id == doctor.id
        ).scalar() or 0
        
        result.append({
            "id": doctor.id,
            "name": doctor.username,
            "patients": patients_count,
            "rating": round(avg_rating, 1),
            "specialty": doctor.specialty or "طبيب عام"
        })
    
    # ترتيب حسب عدد المرضى (تنازلي)
    result.sort(key=lambda x: x["patients"], reverse=True)
    
    return result[:10]  # أفضل 10 أطباء


# ============================================================
# ========== حالة المواعيد ==========
# ============================================================
@router.get("/appointment-status")
def get_appointment_status(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    """توزيع المواعيد حسب الحالة"""
    from app.infrastructure.models.appointment_model import AppointmentModel
    
    appointments = db.query(AppointmentModel).all()
    
    status_count = {
        "pending": 0,
        "approved": 0,
        "completed": 0,
        "cancelled": 0,
        "rejected": 0
    }
    
    for app in appointments:
        if app.status in status_count:
            status_count[app.status] += 1
    
    result = [
        {"name": "معلق", "value": status_count["pending"]},
        {"name": "موافق", "value": status_count["approved"]},
        {"name": "مكتمل", "value": status_count["completed"]},
        {"name": "ملغي", "value": status_count["cancelled"] + status_count["rejected"]}
    ]
    
    return [r for r in result if r["value"] > 0]


# ============================================================
# ========== أحدث النشاطات ==========
# ============================================================
@router.get("/recent-activities")
def get_recent_activities(
    limit: int = 10,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    """جلب أحدث النشاطات في النظام"""
    from app.infrastructure.models.medical_record_model import MedicalRecordModel
    from app.infrastructure.models.appointment_model import AppointmentModel
    from app.infrastructure.models.price_model import LabRequestModel, RadiologyRequestModel, PrescriptionModel
    from app.infrastructure.models.complaint_model import ComplaintModel
    
    activities = []
    
    # الكشوفات الطبية
    records = db.query(MedicalRecordModel).order_by(
        MedicalRecordModel.created_at.desc()
    ).limit(5).all()
    
    for r in records:
        patient = db.query(UserModel).filter(UserModel.id == r.patient_id).first()
        doctor = db.query(UserModel).filter(UserModel.id == r.doctor_id).first()
        activities.append({
            "type": "record",
            "title": f"كشف طبي جديد",
            "description": f"المريض: {patient.username if patient else 'غير معروف'} - التشخيص: {r.diagnosis[:50] if r.diagnosis else 'غير محدد'}",
            "created_at": r.created_at
        })
    
    # المواعيد
    appointments = db.query(AppointmentModel).order_by(
        AppointmentModel.created_at.desc()
    ).limit(5).all()
    
    for a in appointments:
        patient = db.query(UserModel).filter(UserModel.id == a.patient_id).first()
        activities.append({
            "type": "appointment",
            "title": f"موعد جديد",
            "description": f"المريض: {patient.username if patient else 'غير معروف'} - الحالة: {a.status}",
            "created_at": a.created_at
        })
    
    # الشكاوى
    complaints = db.query(ComplaintModel).order_by(
        ComplaintModel.created_at.desc()
    ).limit(5).all()
    
    for c in complaints:
        patient = db.query(UserModel).filter(UserModel.id == c.patient_id).first()
        activities.append({
            "type": "complaint",
            "title": f"شكوى جديدة",
            "description": f"المريض: {patient.username if patient else 'غير معروف'} - {c.title or 'شكوى'}",
            "created_at": c.created_at
        })
    
    # ترتيب حسب التاريخ (أحدث أولاً)
    activities.sort(key=lambda x: x["created_at"], reverse=True)
    
    return activities[:limit]


# ============================================================
# ========== الإشعارات ==========
# ============================================================
@router.get("/notifications")
def get_notifications(
    limit: int = 10,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    """جلب الإشعارات للمشرف"""
    from datetime import datetime
    from app.infrastructure.models.appointment_model import AppointmentModel
    from app.infrastructure.models.complaint_model import ComplaintModel
    
    notifications = []
    
    # ====== 1. المستخدمين المعلقين ======
    pending_count = db.query(UserModel).filter(
        UserModel.role.in_(["pharmacist", "lab_tech", "radiology_tech"]),
        UserModel.is_verified == False
    ).count()
    
    if pending_count > 0:
        notifications.append({
            "id": 1,
            "title": "🔔 مستخدمون بحاجة للموافقة",
            "message": f"{pending_count} مستخدم في انتظار التوثيق",
            "created_at": datetime.utcnow().isoformat()
        })
    
    # ====== 2. المواعيد المعلقة ======
    pending_appointments = db.query(AppointmentModel).filter(
        AppointmentModel.status == "pending"
    ).count()
    
    if pending_appointments > 0:
        notifications.append({
            "id": 2,
            "title": "📅 مواعيد معلقة",
            "message": f"{pending_appointments} موعد في انتظار الموافقة",
            "created_at": datetime.utcnow().isoformat()
        })
    
    # ====== 3. الشكاوى الجديدة ======
    new_complaints = db.query(ComplaintModel).filter(
        ComplaintModel.status == "pending"
    ).count()
    
    if new_complaints > 0:
        notifications.append({
            "id": 3,
            "title": "💬 شكاوى جديدة",
            "message": f"{new_complaints} شكوى في انتظار الرد",
            "created_at": datetime.utcnow().isoformat()
        })
    
    # ====== 4. الكشوفات الجديدة (آخر 24 ساعة) ======
    from app.infrastructure.models.medical_record_model import MedicalRecordModel
    yesterday = datetime.utcnow() - timedelta(days=1)
    new_records = db.query(MedicalRecordModel).filter(
        MedicalRecordModel.created_at >= yesterday
    ).count()
    
    if new_records > 0:
        notifications.append({
            "id": 4,
            "title": "📋 كشوفات طبية جديدة",
            "message": f"{new_records} كشف طبي تم إضافته خلال 24 ساعة",
            "created_at": datetime.utcnow().isoformat()
        })
    
    # ====== 5. لو مفيش أي إشعارات ======
    if not notifications:
        notifications.append({
            "id": 0,
            "title": "✅ كل شيء على ما يرام",
            "message": "لا توجد إشعارات جديدة",
            "created_at": datetime.utcnow().isoformat()
        })
    
    # ترتيب حسب التاريخ (أحدث أولاً)
    notifications.sort(key=lambda x: x["created_at"], reverse=True)
    
    return notifications[:limit]


# ============================================================
# ========== تعديلات التحليلات المالية (نفس finance_manager) ==========
# ============================================================

@router.get("/finance/revenue-v2")
def get_total_revenue_v2(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    """إجمالي الإيرادات - نفس طريقة finance_manager"""
    
    # ===== نفس الكود بتاع finance_manager =====
    lab_revenue = db.query(func.sum(LabRequestModel.amount)).filter(
        LabRequestModel.status == "completed"
    ).scalar() or 0
    
    radiology_revenue = db.query(func.sum(RadiologyRequestModel.total_amount)).filter(
        RadiologyRequestModel.status == "completed"
    ).scalar() or 0
    
    pharmacy_revenue = db.query(func.sum(PrescriptionModel.total_amount)).filter(
        PrescriptionModel.status == "dispensed"
    ).scalar() or 0
    
    records_commission = db.query(func.sum(EarningRecordModel.amount)).filter(
        EarningRecordModel.is_withdrawn == False
    ).scalar() or 0
    
    total = lab_revenue + radiology_revenue + pharmacy_revenue + records_commission
    
    return {
        "total_revenue": float(total),
        "breakdown": {
            "lab": float(lab_revenue),
            "radiology": float(radiology_revenue),
            "pharmacy": float(pharmacy_revenue),
            "records_commission": float(records_commission)
        }
    }


@router.get("/analytics/lab-radiology-v2")
def get_lab_radiology_analytics_v2(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    """إحصائيات التحاليل والأشعة - نفس طريقة finance_manager"""
    
    total_lab = db.query(LabRequestModel).count()
    completed_lab = db.query(LabRequestModel).filter(LabRequestModel.status == "completed").count()
    pending_lab = db.query(LabRequestModel).filter(LabRequestModel.status == "pending").count()
    
    total_radiology = db.query(RadiologyRequestModel).count()
    completed_radiology = db.query(RadiologyRequestModel).filter(RadiologyRequestModel.status == "completed").count()
    pending_radiology = db.query(RadiologyRequestModel).filter(RadiologyRequestModel.status == "pending").count()
    
    # 🔥 استخدم amount زي finance_manager
    lab_revenue = db.query(func.sum(LabRequestModel.amount)).filter(
        LabRequestModel.status == "completed"
    ).scalar() or 0
    
    radiology_revenue = db.query(func.sum(RadiologyRequestModel.total_amount)).filter(
        RadiologyRequestModel.status == "completed"
    ).scalar() or 0
    
    return {
        "lab": {
            "total": total_lab,
            "completed": completed_lab,
            "pending": pending_lab,
            "revenue": float(lab_revenue)
        },
        "radiology": {
            "total": total_radiology,
            "completed": completed_radiology,
            "pending": pending_radiology,
            "revenue": float(radiology_revenue)
        }
    }


# ============================================================
# ========== تعديل الإيرادات الشهرية (نفس finance_manager) ==========
# ============================================================
@router.get("/finance/monthly-revenue")
def get_monthly_revenue(
    months: int = 6,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    """الإيرادات الشهرية - نفس طريقة finance_manager"""
    now = datetime.utcnow()
    trends = []
    
    for i in range(months - 1, -1, -1):
        month_date = now.replace(day=1) - timedelta(days=30 * i)
        month_start = month_date.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        
        if i == 0:
            month_end = now
        else:
            month_end = (month_date.replace(day=1) + timedelta(days=32)).replace(day=1)
        
        pharmacy = db.query(func.sum(PrescriptionModel.total_amount)).filter(
            PrescriptionModel.status == "dispensed",
            PrescriptionModel.created_at >= month_start,
            PrescriptionModel.created_at < month_end
        ).scalar() or 0
        
        lab = db.query(func.sum(LabRequestModel.amount)).filter(
            LabRequestModel.status == "completed",
            LabRequestModel.requested_at >= month_start,
            LabRequestModel.requested_at < month_end
        ).scalar() or 0
        
        radiology = db.query(func.sum(RadiologyRequestModel.total_amount)).filter(
            RadiologyRequestModel.status == "completed",
            RadiologyRequestModel.requested_at >= month_start,
            RadiologyRequestModel.requested_at < month_end
        ).scalar() or 0
        
        records = db.query(func.sum(EarningRecordModel.amount)).filter(
            EarningRecordModel.is_withdrawn == False,
            EarningRecordModel.created_at >= month_start,
            EarningRecordModel.created_at < month_end
        ).scalar() or 0
        
        total = pharmacy + lab + radiology + records
        
        trends.append({
            "month": month_start.strftime("%Y-%m"),
            "month_name": month_start.strftime("%B %Y"),
            "pharmacy": float(pharmacy),
            "lab": float(lab),
            "radiology": float(radiology),
            "records": float(records),
            "total": float(total)
        })
    
    return {
        "trend": trends,
        "months": months,
        "currency": "EGP"
    }


# ============================================================
# ========== تعديل توزيع الأرباح (نفس finance_manager) ==========
# ============================================================
@router.get("/finance/salary-distribution-v2")
def get_salary_distribution_v2(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    """توزيع المرتبات حسب الدور الوظيفي - نفس طريقة finance_manager"""
    earnings_by_role = db.query(
        EarningRecordModel.professional_role,
        func.sum(EarningRecordModel.net_earning).label("total")
    ).group_by(EarningRecordModel.professional_role).all()
    
    result = [{"role": row[0], "total_earnings": float(row[1])} for row in earnings_by_role]
    
    return {
        "distribution": result,
        "total_all": sum(r["total_earnings"] for r in result)
    }


# ============================================================
# ========== تعديل إحصائيات الروشتات (نفس finance_manager) ==========
# ============================================================
@router.get("/analytics/prescriptions-v2")
def get_prescriptions_analytics_v2(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    """إحصائيات روشتات الصيدلية - نفس طريقة finance_manager"""
    total = db.query(PrescriptionModel).count()
    dispensed = db.query(PrescriptionModel).filter(PrescriptionModel.status == "dispensed").count()
    pending = db.query(PrescriptionModel).filter(PrescriptionModel.status == "pending").count()
    
    total_revenue = db.query(func.sum(PrescriptionModel.total_amount)).filter(
        PrescriptionModel.status == "dispensed"
    ).scalar() or 0
    
    return {
        "total": total,
        "dispensed": dispensed,
        "pending": pending,
        "revenue": float(total_revenue)
    }


# ============================================================
# ========== تعديل صافي الربح (نفس finance_manager) ==========
# ============================================================
@router.get("/finance/profit-v2")
def get_net_profit_v2(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    """صافي الربح - نفس طريقة finance_manager"""
    lab_revenue = db.query(func.sum(LabRequestModel.amount)).filter(
        LabRequestModel.status == "completed"
    ).scalar() or 0
    
    radiology_revenue = db.query(func.sum(RadiologyRequestModel.total_amount)).filter(
        RadiologyRequestModel.status == "completed"
    ).scalar() or 0
    
    pharmacy_revenue = db.query(func.sum(PrescriptionModel.total_amount)).filter(
        PrescriptionModel.status == "dispensed"
    ).scalar() or 0
    
    total_revenue = lab_revenue + radiology_revenue + pharmacy_revenue
    
    total_expenses = db.query(func.sum(EarningRecordModel.net_earning)).scalar() or 0
    
    net_profit = total_revenue - total_expenses
    
    return {
        "total_revenue": float(total_revenue),
        "total_expenses": float(total_expenses),
        "net_profit": float(net_profit),
        "profit_margin": float((net_profit / total_revenue * 100) if total_revenue > 0 else 0)
    }


# ============================================================
# ========== Debug Endpoints ==========
# ============================================================
@router.get("/debug/payroll-data")
def debug_payroll_data(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    """التحقق من وجود بيانات في PayrollModel"""
    from app.infrastructure.models.salary_model import PayrollModel
    
    total_records = db.query(PayrollModel).count()
    total_paid = db.query(func.sum(PayrollModel.net_amount)).filter(
        PayrollModel.status == "paid"
    ).scalar() or 0
    
    total_pending = db.query(func.sum(PayrollModel.net_amount)).filter(
        PayrollModel.status == "pending"
    ).scalar() or 0
    
    samples = db.query(PayrollModel).limit(5).all()
    
    return {
        "total_records": total_records,
        "total_paid_amount": float(total_paid),
        "total_pending_amount": float(total_pending),
        "samples": [
            {
                "id": p.id,
                "user_id": p.user_id,
                "month": p.month,
                "year": p.year,
                "base_amount": p.base_amount,
                "bonus_amount": p.bonus_amount,
                "net_amount": p.net_amount,
                "status": p.status
            }
            for p in samples
        ]
    }