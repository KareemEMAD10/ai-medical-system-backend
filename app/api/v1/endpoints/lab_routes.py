from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from sqlalchemy import func  # 👈 أضف import ده
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel
from app.core.security import get_current_user, check_doctor, check_patient, check_lab_tech
from app.infrastructure.database.session import get_db
from app.infrastructure.models.user_model import UserModel
from app.infrastructure.models.price_model import LabRequestModel
from app.infrastructure.models.financial_model import FinancialTransactionModel
import os
import shutil

router = APIRouter(prefix="/lab", tags=["Lab"])


# ========== Schemas ==========
class LabRequestCreate(BaseModel):
    patient_id: int
    lab_tech_id: int
    test_type: str
    test_name: str
    description: Optional[str] = None
    amount: float = 0


class LabRequestResponse(BaseModel):
    id: int
    patient_id: int
    patient_name: Optional[str] = None
    doctor_id: int
    doctor_name: Optional[str] = None
    lab_tech_id: Optional[int] = None
    lab_tech_name: Optional[str] = None
    test_type: str
    test_name: str
    description: Optional[str] = None
    status: str
    amount: float
    result: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None


class PaymentRequest(BaseModel):
    test_id: int
    amount: float
    payment_method: str
    patient_id: int


# ========== جلب جميع طلبات التحاليل ==========
@router.get("/requests", response_model=List[LabRequestResponse])
def get_lab_requests(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    if current_user.role == "doctor":
        requests = db.query(LabRequestModel).filter(
            LabRequestModel.doctor_id == current_user.id
        ).order_by(LabRequestModel.requested_at.desc()).all()
    elif current_user.role == "patient":
        requests = db.query(LabRequestModel).filter(
            LabRequestModel.patient_id == current_user.id
        ).order_by(LabRequestModel.requested_at.desc()).all()
    elif current_user.role == "lab_tech":
        requests = db.query(LabRequestModel).order_by(LabRequestModel.requested_at.desc()).all()
    else:
        requests = db.query(LabRequestModel).order_by(LabRequestModel.requested_at.desc()).all()
    
    result = []
    for r in requests:
        patient = db.query(UserModel).filter(UserModel.id == r.patient_id).first()
        doctor = db.query(UserModel).filter(UserModel.id == r.doctor_id).first()
        lab_tech = db.query(UserModel).filter(UserModel.id == r.lab_tech_id).first()
        result.append({
            "id": r.id,
            "patient_id": r.patient_id,
            "patient_name": patient.username if patient else None,
            "doctor_id": r.doctor_id,
            "doctor_name": doctor.username if doctor else None,
            "lab_tech_id": r.lab_tech_id,
            "lab_tech_name": lab_tech.username if lab_tech else None,
            "test_type": r.test_type,
            "test_name": r.test_name,
            "description": r.description,
            "status": r.status,
            "amount": r.amount,
            "result": r.result,
            "created_at": r.requested_at,
            "completed_at": r.completed_at
        })
    return result


# ========== إنشاء طلب تحليل جديد (للدكتور) ==========
@router.post("/requests", response_model=LabRequestResponse)
def create_lab_request(
    request_data: LabRequestCreate,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_doctor)
):
    patient = db.query(UserModel).filter(
        UserModel.id == request_data.patient_id,
        UserModel.role == "patient"
    ).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    
    new_request = LabRequestModel(
        patient_id=request_data.patient_id,
        doctor_id=current_user.id,
        lab_tech_id=request_data.lab_tech_id,
        test_type=request_data.test_type,
        test_name=request_data.test_name,
        description=request_data.description,
        amount=request_data.amount,
        status="pending",
        requested_at=datetime.utcnow()
    )
    db.add(new_request)
    db.commit()
    db.refresh(new_request)
    
    return {
        "id": new_request.id,
        "patient_id": new_request.patient_id,
        "patient_name": patient.username,
        "doctor_id": new_request.doctor_id,
        "doctor_name": current_user.username,
        "test_type": new_request.test_type,
        "test_name": new_request.test_name,
        "description": new_request.description,
        "status": new_request.status,
        "amount": new_request.amount,
        "created_at": new_request.requested_at,
        "completed_at": new_request.completed_at
    }


# ========== جلب أنواع التحاليل ==========
@router.get("/test-types")
def get_test_types(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    return [
        "صورة دم كاملة (CBC)",
        "وظائف كبد (Liver Function)",
        "وظائف كلى (Kidney Function)",
        "دهون (Lipid Profile)",
        "هرمونات الغدة الدرقية (Thyroid)",
        "فيتامين د (Vitamin D)",
        "حديد (Iron Studies)",
        "بول كامل (Urinalysis)",
        "براز (Stool Analysis)",
        "سكر تراكمي (HbA1c)",
        "بروتين سي التفاعلي (CRP)",
        "تخثر الدم (Coagulation Profile)",
        "هرمونات (Hormones)",
        "علامات الأورام (Tumor Markers)"
    ]


# ========== تحديد سعر التحليل (لفني التحاليل) ==========
@router.put("/requests/{request_id}/set-price")
def set_lab_price(
    request_id: int,
    data: dict,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_lab_tech)
):
    request = db.query(LabRequestModel).filter(LabRequestModel.id == request_id).first()
    if not request:
        raise HTTPException(status_code=404, detail="Request not found")
    
    request.amount = data.get('amount', 0)
    request.status = "price_set"
    db.commit()
    db.refresh(request)
    
    return {"message": "Price set successfully", "amount": request.amount, "status": request.status}


# ========== إضافة نتيجة التحليل (لفني التحاليل) ==========
@router.put("/requests/{request_id}/complete")
def complete_lab_request(
    request_id: int,
    data: dict,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_lab_tech)
):
    request = db.query(LabRequestModel).filter(LabRequestModel.id == request_id).first()
    if not request:
        raise HTTPException(status_code=404, detail="Request not found")
    
    request.status = "completed"
    request.result = data.get('result', '')
    request.completed_at = datetime.utcnow()
    request.lab_tech_id = current_user.id
    
    # ===== إضافة المعاملة المالية =====
    if request.amount > 0:
        transaction = FinancialTransactionModel(
            account_type="lab",
            user_id=request.patient_id,
            transaction_type="credit",
            amount=request.amount,
            description=f"تحليل: {request.test_name}",
            patient_id=request.patient_id,
            reference_id=request.id,
            status="completed",
            payment_method="cash",
            created_at=datetime.utcnow()
        )
        db.add(transaction)
    # =================================
    
    db.commit()
    db.refresh(request)
    
    return {"message": "Result added successfully", "result": request.result}


# ========== معالجة الدفع (للمريض) ==========
@router.post("/payments")
def process_payment(
    payment: PaymentRequest,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_patient)
):
    test = db.query(LabRequestModel).filter(LabRequestModel.id == payment.test_id).first()
    if not test:
        raise HTTPException(status_code=404, detail="Test not found")
    
    if test.patient_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    test.status = "paid"
    db.commit()
    db.refresh(test)
    
    return {"success": True, "message": "Payment successful", "status": "paid", "amount": payment.amount}


# ========== جلب نتائج المريض ==========
@router.get("/my-results")
def get_my_lab_results(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_patient)
):
    results = db.query(LabRequestModel).filter(
        LabRequestModel.patient_id == current_user.id,
        LabRequestModel.status == "completed"
    ).order_by(LabRequestModel.completed_at.desc()).all()
    
    return [
        {
            "id": r.id,
            "test_name": r.test_name,
            "test_type": r.test_type,
            "result": r.result,
            "status": r.status,
            "completed_at": r.completed_at
        }
        for r in results
    ]


# ========== رفع ملفات التحليل (صور و PDF) ==========
UPLOAD_DIR = "uploads/lab"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/upload-files")
async def upload_lab_files(
    files: List[UploadFile] = File(...),
    test_id: int = Form(...),
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_lab_tech)
):
    test_folder = os.path.join(UPLOAD_DIR, str(test_id))
    os.makedirs(test_folder, exist_ok=True)
    
    uploaded_files = []
    for file in files:
        original_name = file.filename
        extension = original_name.split('.')[-1].lower() if '.' in original_name else ''
        safe_name = original_name.replace(' ', '_')
        timestamp = datetime.utcnow().timestamp()
        filename = f"{timestamp}_{safe_name}"
        file_path = os.path.join(test_folder, filename)
        
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        uploaded_files.append({
            "filename": filename,
            "original_name": original_name,
            "url": f"/uploads/lab/{test_id}/{filename}",
            "type": "pdf" if extension == "pdf" else "image",
            "test_id": test_id
        })
    
    return {"files": uploaded_files, "count": len(uploaded_files), "test_id": test_id}


# ========== جلب ملفات التحليل ==========
@router.get("/requests/{test_id}/files")
def get_test_files(
    test_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    test_folder = os.path.join(UPLOAD_DIR, str(test_id))
    files = []
    
    if os.path.exists(test_folder):
        for file in os.listdir(test_folder):
            extension = file.split('.')[-1].lower() if '.' in file else ''
            files.append({
                "id": file,
                "filename": file,
                "url": f"/uploads/lab/{test_id}/{file}",
                "type": "pdf" if extension == "pdf" else "image"
            })
    
    return files


# ========== حذف ملف التحليل ==========
@router.delete("/files/{test_id}/{file_id}")
def delete_test_file(
    test_id: int,
    file_id: str,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_lab_tech)
):
    file_path = os.path.join(UPLOAD_DIR, str(test_id), file_id)
    if os.path.exists(file_path):
        os.remove(file_path)
        return {"message": "File deleted successfully"}
    raise HTTPException(status_code=404, detail="File not found")


# ============================================================
# ========== 📊 إحصائيات الإيرادات (لفني التحاليل) ==========
# ============================================================
@router.get("/revenue")
def get_lab_revenue(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_lab_tech)
):
    """
    جلب إجمالي إيرادات التحاليل (من الطلبات المدفوعة والمكتملة)
    """
    # إيرادات الطلبات المدفوعة
    paid_revenue = db.query(func.sum(LabRequestModel.amount)).filter(
        LabRequestModel.status == "paid"
    ).scalar() or 0
    
    # إيرادات الطلبات المكتملة
    completed_revenue = db.query(func.sum(LabRequestModel.amount)).filter(
        LabRequestModel.status == "completed"
    ).scalar() or 0
    
    # إجمالي الإيرادات
    total_revenue = paid_revenue + completed_revenue
    
    return {
        "total_revenue": float(total_revenue),
        "paid_revenue": float(paid_revenue),
        "completed_revenue": float(completed_revenue)
    }

# ============================================================
# ========== جلب تفاصيل طلب تحليل معين ==========
# ============================================================
@router.get("/requests/{request_id}")
def get_lab_request_by_id(
    request_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """جلب تفاصيل طلب تحليل معين"""
    request = db.query(LabRequestModel).filter(LabRequestModel.id == request_id).first()
    if not request:
        raise HTTPException(status_code=404, detail="طلب التحليل غير موجود")
    
    # التحقق من الصلاحية
    if current_user.role == "patient" and request.patient_id != current_user.id:
        raise HTTPException(status_code=403, detail="غير مصرح لك بالوصول إلى هذا الطلب")
    if current_user.role == "doctor" and request.doctor_id != current_user.id:
        raise HTTPException(status_code=403, detail="غير مصرح لك بالوصول إلى هذا الطلب")
    
    patient = db.query(UserModel).filter(UserModel.id == request.patient_id).first()
    doctor = db.query(UserModel).filter(UserModel.id == request.doctor_id).first()
    lab_tech = db.query(UserModel).filter(UserModel.id == request.lab_tech_id).first()
    
    return {
        "id": request.id,
        "patient_id": request.patient_id,
        "patient_name": patient.username if patient else None,
        "doctor_id": request.doctor_id,
        "doctor_name": doctor.username if doctor else None,
        "lab_tech_id": request.lab_tech_id,
        "lab_tech_name": lab_tech.username if lab_tech else None,
        "test_type": request.test_type,
        "test_name": request.test_name,
        "description": request.description,
        "status": request.status,
        "amount": request.amount,
        "result": request.result,
        "requested_at": request.requested_at,
        "completed_at": request.completed_at
    }