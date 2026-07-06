from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta
from sqlalchemy import func
from app.core.security import check_finance_manager, get_current_user
from app.infrastructure.database.session import get_db
from app.infrastructure.models.user_model import UserModel
from app.infrastructure.models.salary_model import SalaryModel, PayrollModel
from app.infrastructure.models.financial_model import EarningRecordModel, FinancialTransactionModel
from app.infrastructure.models.stock_model import StockRequestModel, StockItemModel
from app.infrastructure.models.price_model import PrescriptionModel, LabRequestModel, RadiologyRequestModel
from app.infrastructure.models.medical_record_model import MedicalRecordModel

router = APIRouter(prefix="/finance-manager", tags=["Finance Manager"])

# ============================================================
# ==================== Salary Management ====================
# ============================================================

@router.get("/salaries")
def get_all_salaries(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_finance_manager)
):
    """عرض جميع الموظفين مع مرتباتهم (حتى اللي ملهومش مرتب)"""
    employees = db.query(UserModel).filter(
        UserModel.role.in_(["doctor", "pharmacist", "lab_tech", "radiology_tech"]),
        UserModel.is_active == True
    ).all()
    
    result = []
    for emp in employees:
        salary = db.query(SalaryModel).filter(
            SalaryModel.user_id == emp.id,
            SalaryModel.is_active == True
        ).first()
        
        result.append({
            "user_id": emp.id,
            "user_name": emp.username,
            "role": emp.role,
            "base_salary": salary.base_salary if salary else 0,
            "bonus_percent": salary.bonus_percent if salary else 0,
            "per_visit_rate": salary.per_visit_rate if salary else 0,
            "per_service_rate": salary.per_service_rate if salary else 0,
            "notes": salary.notes if salary else ""
        })
    
    return result


@router.post("/salary/update/{user_id}")
def update_salary(
    user_id: int,
    salary_data: dict,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_finance_manager)
):
    """تحديث مرتب مستخدم"""
    user = db.query(UserModel).filter(UserModel.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="المستخدم غير موجود")
    
    salary = db.query(SalaryModel).filter(
        SalaryModel.user_id == user_id,
        SalaryModel.is_active == True
    ).first()
    
    if not salary:
        new_salary = SalaryModel(
            user_id=user_id,
            role=user.role,
            base_salary=salary_data.get("base_salary", 0),
            bonus_percent=salary_data.get("bonus_percent", 0),
            per_visit_rate=salary_data.get("per_visit_rate", 0),
            per_service_rate=salary_data.get("per_service_rate", 0),
            effective_from=datetime.utcnow(),
            updated_by=current_user.id,
            notes=salary_data.get("notes")
        )
        db.add(new_salary)
    else:
        if "base_salary" in salary_data:
            salary.base_salary = salary_data["base_salary"]
        if "bonus_percent" in salary_data:
            salary.bonus_percent = salary_data["bonus_percent"]
        if "per_visit_rate" in salary_data:
            salary.per_visit_rate = salary_data["per_visit_rate"]
        if "per_service_rate" in salary_data:
            salary.per_service_rate = salary_data["per_service_rate"]
        if "notes" in salary_data:
            salary.notes = salary_data["notes"]
        salary.updated_by = current_user.id
        salary.updated_at = datetime.utcnow()
    
    db.commit()
    return {"message": f"تم تحديث مرتب {user.username} بنجاح"}


@router.post("/payroll/pay/{payroll_id}")
def mark_payroll_paid(
    payroll_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_finance_manager)
):
    """تأكيد دفع المرتب"""
    payroll = db.query(PayrollModel).filter(PayrollModel.id == payroll_id).first()
    if not payroll:
        raise HTTPException(status_code=404, detail="سجل المرتب غير موجود")
    
    payroll.status = "paid"
    payroll.paid_at = datetime.utcnow()
    
    # ===== إضافة المعاملة المالية (مصروف) =====
    transaction = FinancialTransactionModel(
        account_type="salary",
        user_id=payroll.user_id,
        transaction_type="debit",
        amount=payroll.net_amount,
        description=f"مرتب شهر {payroll.month}/{payroll.year}",
        patient_id=None,
        reference_id=payroll.id,
        status="completed",
        payment_method="bank",
        created_at=datetime.utcnow()
    )
    db.add(transaction)
    # =================================
    
    db.commit()
    return {"message": "تم تأكيد دفع المرتب بنجاح", "paid_at": payroll.paid_at}


@router.post("/payroll/calculate")
def calculate_monthly_payroll(
    month: int,
    year: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_finance_manager)
):
    """حساب المرتبات الشهرية (مع منع تكرار المدفوع)"""
    import traceback
    
    try:
        start_date = datetime(year, month, 1)
        if month == 12:
            end_date = datetime(year + 1, 1, 1)
        else:
            end_date = datetime(year, month + 1, 1)
        
        # جيب الموظفين
        employees = db.query(UserModel).filter(
            UserModel.role.in_(["doctor", "pharmacist", "lab_tech", "radiology_tech"])
        ).all()
        
        payrolls = []
        for emp in employees:
            # جيب المرتب النشط للموظف
            salary = db.query(SalaryModel).filter(
                SalaryModel.user_id == emp.id,
                SalaryModel.is_active == True
            ).first()
            
            if not salary or salary.base_salary == 0:
                continue
            
            # ✅ التحقق: هل المرتب دفع قبل كدا لنفس الشهر؟
            existing_payroll = db.query(PayrollModel).filter(
                PayrollModel.user_id == emp.id,
                PayrollModel.month == month,
                PayrollModel.year == year
            ).first()
            
            # لو المرتب دفع قبل كدا، نتخطى
            if existing_payroll and existing_payroll.status == "paid":
                continue
            
            # لو المرتب موجود ومش مدفوع، نحذفه ونحسب من جديد
            if existing_payroll and existing_payroll.status == "pending":
                db.delete(existing_payroll)
                db.commit()
            
            # حساب الإيرادات
            earnings = db.query(func.sum(EarningRecordModel.net_earning)).filter(
                EarningRecordModel.professional_id == emp.id,
                EarningRecordModel.created_at >= start_date,
                EarningRecordModel.created_at < end_date
            ).scalar() or 0
            
            # عدد الكشوفات للأطباء
            visits_count = 0
            if emp.role == "doctor":
                visits_count = db.query(MedicalRecordModel).filter(
                    MedicalRecordModel.doctor_id == emp.id,
                    MedicalRecordModel.created_at >= start_date,
                    MedicalRecordModel.created_at < end_date
                ).count()
            
            # حساب المكافأة
            bonus = (earnings * salary.bonus_percent / 100) if salary.bonus_percent > 0 else 0
            service_bonus = (visits_count * salary.per_visit_rate) if salary.per_visit_rate > 0 else 0
            
            net_amount = salary.base_salary + bonus + service_bonus
            
            payroll = PayrollModel(
                user_id=emp.id,
                month=month,
                year=year,
                base_amount=salary.base_salary,
                bonus_amount=bonus + service_bonus,
                deductions=0,
                net_amount=net_amount,
                status="pending"
            )
            db.add(payroll)
            
            payrolls.append({
                "user_id": emp.id,
                "user_name": emp.username,
                "role": emp.role,
                "base_salary": salary.base_salary,
                "bonus": bonus + service_bonus,
                "net_amount": net_amount
            })
        
        db.commit()
        return {
            "message": f"تم حساب المرتبات لـ {len(payrolls)} موظف",
            "month": month,
            "year": year,
            "payrolls": payrolls,
            "already_calculated": False
        }
    except Exception as e:
        db.rollback()
        print("="*50)
        print("ERROR in calculate_monthly_payroll:")
        print(traceback.format_exc())
        print("="*50)
        raise HTTPException(status_code=500, detail=f"خطأ في حساب المرتبات: {str(e)}")


@router.get("/payroll")
def get_payroll(
    month: Optional[int] = None,
    year: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_finance_manager)
):
    """جلب سجلات المرتبات"""
    query = db.query(PayrollModel)
    if month:
        query = query.filter(PayrollModel.month == month)
    if year:
        query = query.filter(PayrollModel.year == year)
    
    payrolls = query.order_by(PayrollModel.year.desc(), PayrollModel.month.desc()).all()
    
    result = []
    for p in payrolls:
        user = db.query(UserModel).filter(UserModel.id == p.user_id).first()
        result.append({
            "id": p.id,
            "user_id": p.user_id,
            "user_name": user.username if user else None,
            "role": user.role if user else None,
            "month": p.month,
            "year": p.year,
            "base_amount": p.base_amount,
            "bonus_amount": p.bonus_amount,
            "deductions": p.deductions,
            "net_amount": p.net_amount,
            "status": p.status,
            "paid_at": p.paid_at,
            "created_at": p.created_at,
            "notes": p.notes
        })
    return result


# ============================================================
# ==================== Stock Requests Management ====================
# ============================================================

@router.get("/stock-requests")
def get_stock_requests(
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_finance_manager)
):
    """جلب طلبات المخزون"""
    query = db.query(StockRequestModel)
    if status:
        query = query.filter(StockRequestModel.status == status)
    
    requests = query.order_by(StockRequestModel.requested_at.desc()).all()
    
    result = []
    for req in requests:
        pharmacy = db.query(UserModel).filter(UserModel.id == req.pharmacy_id).first()
        item = db.query(StockItemModel).filter(StockItemModel.id == req.stock_item_id).first()
        result.append({
            "id": req.id,
            "pharmacy_id": req.pharmacy_id,
            "pharmacy_name": pharmacy.username if pharmacy else None,
            "item_id": req.stock_item_id,
            "item_name": item.name if item else None,
            "requested_quantity": req.requested_quantity,
            "status": req.status,
            "notes": req.notes,
            "requested_at": req.requested_at,
            "processed_at": req.processed_at,
            "delivered_at": req.delivered_at
        })
    return result


@router.post("/stock-requests/{request_id}/approve")
def approve_stock_request(
    request_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_finance_manager)
):
    """الموافقة على طلب مخزون"""
    stock_request = db.query(StockRequestModel).filter(StockRequestModel.id == request_id).first()
    if not stock_request:
        raise HTTPException(status_code=404, detail="طلب المخزون غير موجود")
    
    if stock_request.status != "pending":
        raise HTTPException(status_code=400, detail="تم معالجة هذا الطلب بالفعل")
    
    stock_request.status = "approved"
    stock_request.finance_manager_id = current_user.id
    stock_request.processed_at = datetime.utcnow()
    
    item = db.query(StockItemModel).filter(StockItemModel.id == stock_request.stock_item_id).first()
    if item:
        item.quantity += stock_request.requested_quantity
        item.updated_at = datetime.utcnow()
    
    db.commit()
    return {"message": "تم الموافقة على طلب المخزون", "request_id": request_id}


@router.post("/stock-requests/{request_id}/reject")
def reject_stock_request(
    request_id: int,
    reason: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_finance_manager)
):
    """رفض طلب مخزون"""
    stock_request = db.query(StockRequestModel).filter(StockRequestModel.id == request_id).first()
    if not stock_request:
        raise HTTPException(status_code=404, detail="طلب المخزون غير موجود")
    
    if stock_request.status != "pending":
        raise HTTPException(status_code=400, detail="تم معالجة هذا الطلب بالفعل")
    
    stock_request.status = "rejected"
    stock_request.finance_manager_id = current_user.id
    stock_request.processed_at = datetime.utcnow()
    if reason:
        stock_request.notes = (stock_request.notes or "") + f" | سبب الرفض: {reason}"
    
    db.commit()
    return {"message": "تم رفض طلب المخزون", "request_id": request_id}


# ============================================================
# ==================== Financial Summary (المعدل) ====================
# ============================================================
@router.get("/financial-summary")
def get_financial_summary(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_finance_manager)
):
    """ملخص مالي شامل"""
    
    from sqlalchemy import func
    from app.infrastructure.models.price_model import PrescriptionModel, LabRequestModel, RadiologyRequestModel
    from app.infrastructure.models.financial_model import EarningRecordModel
    from app.infrastructure.models.salary_model import PayrollModel
    from app.infrastructure.models.stock_model import StockRequestModel
    
    # ===== 1. الصيدلية =====
    pharmacy_revenue = db.query(func.sum(PrescriptionModel.total_amount)).filter(
        PrescriptionModel.status == "dispensed"
    ).scalar() or 0
    
    # ===== 2. التحاليل (نفس طريقة Dashboard فني التحاليل) =====
    # زودنا paid + completed زي ما في /lab/revenue بالضبط
    lab_paid = db.query(func.sum(LabRequestModel.amount)).filter(
        LabRequestModel.status == "paid"
    ).scalar() or 0
    
    lab_completed = db.query(func.sum(LabRequestModel.amount)).filter(
        LabRequestModel.status == "completed"
    ).scalar() or 0
    
    lab_revenue = lab_paid + lab_completed
    
    # ===== 3. الأشعة (نفس طريقة Dashboard فني الأشعة) =====
    radiology_paid = db.query(func.sum(RadiologyRequestModel.total_amount)).filter(
        RadiologyRequestModel.status == "paid"
    ).scalar() or 0
    
    radiology_completed = db.query(func.sum(RadiologyRequestModel.total_amount)).filter(
        RadiologyRequestModel.status == "completed"
    ).scalar() or 0
    
    radiology_revenue = radiology_paid + radiology_completed
    
    # ===== 4. الكشوفات =====
    records_revenue = db.query(func.sum(EarningRecordModel.amount)).filter(
        EarningRecordModel.is_withdrawn == False
    ).scalar() or 0
    
    # ===== 5. إجمالي الإيرادات =====
    total_revenue = pharmacy_revenue + lab_revenue + radiology_revenue + records_revenue
    
    # ===== 6. المصروفات =====
    total_expenses = db.query(func.sum(PayrollModel.net_amount)).filter(
        PayrollModel.status == "paid"
    ).scalar() or 0
    
    # ===== 7. المرتبات غير المدفوعة =====
    pending_payroll = db.query(func.sum(PayrollModel.net_amount)).filter(
        PayrollModel.status == "pending"
    ).scalar() or 0
    
    # ===== 8. طلبات المخزون المعلقة =====
    pending_stock_requests = db.query(StockRequestModel).filter(
        StockRequestModel.status == "pending"
    ).count()
    
    return {
        "total_revenue": float(total_revenue),
        "pharmacy_revenue": float(pharmacy_revenue),
        "lab_revenue": float(lab_revenue),
        "radiology_revenue": float(radiology_revenue),
        "records_revenue": float(records_revenue),
        "total_expenses": float(total_expenses),
        "net_profit": float(total_revenue - total_expenses),
        "pending_payroll": float(pending_payroll),
        "pending_stock_requests": pending_stock_requests,
        "currency": "EGP"
    }
# ============================================================
# ==================== Revenue by Source ====================
# ============================================================

@router.get("/revenue/sources")
def get_revenue_by_source(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_finance_manager)
):
    """
    جلب الإيرادات مقسمة حسب المصدر
    """
    pharmacy = db.query(func.sum(PrescriptionModel.total_amount)).filter(
        PrescriptionModel.status == "dispensed"
    ).scalar() or 0
    
    lab = db.query(func.sum(LabRequestModel.amount)).filter(
        LabRequestModel.status == "completed"
    ).scalar() or 0
    
    radiology = db.query(func.sum(RadiologyRequestModel.total_amount)).filter(
        RadiologyRequestModel.status == "completed"
    ).scalar() or 0
    
    records = db.query(func.sum(EarningRecordModel.amount)).filter(
        EarningRecordModel.is_withdrawn == False
    ).scalar() or 0
    
    return {
        "sources": [
            {"name": "الصيدلية", "value": float(pharmacy), "icon": "💊"},
            {"name": "التحاليل", "value": float(lab), "icon": "🔬"},
            {"name": "الأشعة", "value": float(radiology), "icon": "📷"},
            {"name": "الكشوفات", "value": float(records), "icon": "🏥"}
        ],
        "total": float(pharmacy + lab + radiology + records)
    }


# ============================================================
# ==================== Monthly Revenue Trend ====================
# ============================================================

@router.get("/revenue/trend")
def get_revenue_trend(
    months: int = 6,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_finance_manager)
):
    """
    جلب اتجاه الإيرادات الشهرية
    """
    now = datetime.utcnow()
    trends = []
    
    for i in range(months - 1, -1, -1):
        month_date = now.replace(day=1) - timedelta(days=30 * i)
        month_start = month_date.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        
        if i == 0:
            month_end = now
        else:
            month_end = (month_date.replace(day=1) + timedelta(days=32)).replace(day=1)
        
        # إيرادات الشهر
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
# ==================== Salary Analytics ====================
# ============================================================

@router.get("/salary-analytics")
def get_salary_analytics(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_finance_manager)
):
    """
    تحليلات المرتبات:
    - توزيع المرتبات حسب الدور
    - إجمالي المرتبات
    - متوسط المرتبات
    """
    employees = db.query(UserModel).filter(
        UserModel.role.in_(["doctor", "pharmacist", "lab_tech", "radiology_tech"])
    ).all()
    
    salaries = []
    for emp in employees:
        salary = db.query(SalaryModel).filter(
            SalaryModel.user_id == emp.id,
            SalaryModel.is_active == True
        ).first()
        if salary and salary.base_salary > 0:
            salaries.append({
                "user_id": emp.id,
                "user_name": emp.username,
                "role": emp.role,
                "base_salary": salary.base_salary,
                "bonus_percent": salary.bonus_percent,
                "total": salary.base_salary
            })
    
    # توزيع حسب الدور
    role_distribution = {}
    for s in salaries:
        role = s["role"]
        if role not in role_distribution:
            role_distribution[role] = {
                "count": 0,
                "total_salary": 0,
                "avg_salary": 0
            }
        role_distribution[role]["count"] += 1
        role_distribution[role]["total_salary"] += s["total"]
    
    for role in role_distribution:
        role_distribution[role]["avg_salary"] = role_distribution[role]["total_salary"] / role_distribution[role]["count"]
    
    total_salary = sum(s["total"] for s in salaries)
    avg_salary = total_salary / len(salaries) if salaries else 0
    
    return {
        "total_employees": len(salaries),
        "total_salary": float(total_salary),
        "average_salary": float(avg_salary),
        "role_distribution": role_distribution,
        "salaries": salaries
    }


# ============================================================
# ==================== Department Stats ====================
# ============================================================

@router.get("/department-stats")
def get_department_stats(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_finance_manager)
):
    """
    إحصائيات الأقسام:
    - عدد الموظفين
    - إجمالي المرتبات
    - متوسط المرتبات
    """
    departments = ["doctor", "pharmacist", "lab_tech", "radiology_tech"]
    result = {}
    
    for dept in departments:
        employees = db.query(UserModel).filter(
            UserModel.role == dept,
            UserModel.is_active == True
        ).all()
        
        total_salary = 0
        for emp in employees:
            salary = db.query(SalaryModel).filter(
                SalaryModel.user_id == emp.id,
                SalaryModel.is_active == True
            ).first()
            if salary:
                total_salary += salary.base_salary
        
        dept_name = {
            "doctor": "الطب",
            "pharmacist": "الصيدلة",
            "lab_tech": "التحاليل",
            "radiology_tech": "الأشعة"
        }.get(dept, dept)
        
        result[dept_name] = {
            "count": len(employees),
            "total_salary": float(total_salary),
            "avg_salary": float(total_salary / len(employees)) if employees else 0
        }
    
    return result


# ============================================================
# ==================== Transaction History ====================
# ============================================================

@router.get("/transactions")
def get_transactions(
    limit: int = 50,
    offset: int = 0,
    transaction_type: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_finance_manager)
):
    """
    جلب تاريخ المعاملات المالية
    """
    query = db.query(FinancialTransactionModel)
    
    if transaction_type:
        query = query.filter(FinancialTransactionModel.transaction_type == transaction_type)
    
    transactions = query.order_by(
        FinancialTransactionModel.created_at.desc()
    ).offset(offset).limit(limit).all()
    
    result = []
    for t in transactions:
        user = db.query(UserModel).filter(UserModel.id == t.user_id).first()
        result.append({
            "id": t.id,
            "user_name": user.username if user else None,
            "account_type": t.account_type,
            "transaction_type": t.transaction_type,
            "amount": t.amount,
            "description": t.description,
            "status": t.status,
            "payment_method": t.payment_method,
            "created_at": t.created_at
        })
    
    return {
        "transactions": result,
        "count": len(result),
        "limit": limit,
        "offset": offset
    }