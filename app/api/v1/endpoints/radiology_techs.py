from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel
from app.core.security import get_current_user, check_doctor, check_patient, check_radiology_tech
from app.infrastructure.database.session import get_db
from app.infrastructure.models.user_model import UserModel
from app.infrastructure.models.price_model import RadiologyRequestModel
from app.infrastructure.models.financial_model import FinancialTransactionModel
import os
import shutil

router = APIRouter(prefix="/radiology", tags=["Radiology"])

# ========== Schemas ==========
class RadiologyRequestCreate(BaseModel):
    patient_id: int
    radiology_tech_id: Optional[int] = None
    scan_type: str
    body_part: str
    description: Optional[str] = None
    total_amount: float = 0

class RadiologyRequestResponse(BaseModel):
    id: int
    patient_id: int
    patient_name: Optional[str] = None
    doctor_id: int
    doctor_name: Optional[str] = None
    radiology_tech_id: Optional[int] = None
    radiology_tech_name: Optional[str] = None
    scan_type: str
    body_part: str
    description: Optional[str] = None
    status: str
    total_amount: float
    result: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None

class PaymentRequest(BaseModel):
    scan_id: int
    amount: float
    payment_method: str
    patient_id: int

# ============================================================
# ========== جلب جميع طلبات الأشعة ==========
# ============================================================
@router.get("/requests", response_model=List[RadiologyRequestResponse])
def get_radiology_requests(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    if current_user.role == "doctor":
        requests = db.query(RadiologyRequestModel).filter(
            RadiologyRequestModel.doctor_id == current_user.id
        ).order_by(RadiologyRequestModel.requested_at.desc()).all()
    elif current_user.role == "patient":
        requests = db.query(RadiologyRequestModel).filter(
            RadiologyRequestModel.patient_id == current_user.id
        ).order_by(RadiologyRequestModel.requested_at.desc()).all()
    elif current_user.role == "radiology_tech":
        requests = db.query(RadiologyRequestModel).order_by(RadiologyRequestModel.requested_at.desc()).all()
    else:
        requests = db.query(RadiologyRequestModel).order_by(RadiologyRequestModel.requested_at.desc()).all()
    
    result = []
    for r in requests:
        patient = db.query(UserModel).filter(UserModel.id == r.patient_id).first()
        doctor = db.query(UserModel).filter(UserModel.id == r.doctor_id).first()
        radiology_tech = db.query(UserModel).filter(UserModel.id == r.radiology_tech_id).first()
        result.append({
            "id": r.id,
            "patient_id": r.patient_id,
            "patient_name": patient.username if patient else None,
            "doctor_id": r.doctor_id,
            "doctor_name": doctor.username if doctor else None,
            "radiology_tech_id": r.radiology_tech_id,
            "radiology_tech_name": radiology_tech.username if radiology_tech else None,
            "scan_type": r.scan_type,
            "body_part": r.body_part,
            "description": r.description,
            "status": r.status,
            "total_amount": r.total_amount,
            "result": r.result,
            "created_at": r.requested_at,
            "completed_at": r.completed_at
        })
    return result

# ============================================================
# ========== جلب نتائج الأشعة للمريض ==========
# ============================================================
@router.get("/my-results")
def get_my_radiology_results(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_patient)
):
    results = db.query(RadiologyRequestModel).filter(
        RadiologyRequestModel.patient_id == current_user.id
    ).order_by(RadiologyRequestModel.requested_at.desc()).all()
    return [{
        "id": r.id,
        "scan_type": r.scan_type,
        "body_part": r.body_part,
        "result": r.result,
        "status": r.status,
        "created_at": r.requested_at
    } for r in results]

# ============================================================
# ========== إنشاء طلب أشعة جديد (للدكتور) ==========
# ============================================================
@router.post("/requests", response_model=RadiologyRequestResponse)
def create_radiology_request(
    request_data: RadiologyRequestCreate,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_doctor)
):
    patient = db.query(UserModel).filter(
        UserModel.id == request_data.patient_id,
        UserModel.role == "patient"
    ).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    
    new_request = RadiologyRequestModel(
        patient_id=request_data.patient_id,
        doctor_id=current_user.id,
        radiology_tech_id=request_data.radiology_tech_id,
        scan_type=request_data.scan_type,
        body_part=request_data.body_part,
        description=request_data.description,
        total_amount=request_data.total_amount,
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
        "radiology_tech_id": new_request.radiology_tech_id,
        "radiology_tech_name": None,
        "scan_type": new_request.scan_type,
        "body_part": new_request.body_part,
        "description": new_request.description,
        "status": new_request.status,
        "total_amount": new_request.total_amount,
        "result": new_request.result,
        "created_at": new_request.requested_at,
        "completed_at": new_request.completed_at
    }

# ============================================================
# ========== تحديد سعر الأشعة (لفني الأشعة) ==========
# ============================================================
@router.put("/requests/{request_id}/set-price")
def set_radiology_price(
    request_id: int,
    data: dict,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_radiology_tech)
):
    request = db.query(RadiologyRequestModel).filter(RadiologyRequestModel.id == request_id).first()
    if not request:
        raise HTTPException(status_code=404, detail="Request not found")
    request.total_amount = data.get('total_amount', 0)
    request.status = "price_set"
    db.commit()
    return {"message": "Price set successfully"}

# ============================================================
# ========== إضافة تقرير الأشعة وإكمال الطلب ==========
# ============================================================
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
    
    # ===== إضافة المعاملة المالية =====
    if request.total_amount > 0:
        transaction = FinancialTransactionModel(
            account_type="radiology",
            user_id=request.patient_id,
            transaction_type="credit",
            amount=request.total_amount,
            description=f"أشعة: {request.scan_type}",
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
    
    return {"message": "Scan completed successfully", "result": request.result}

# ============================================================
# ========== معالجة الدفع (للمريض) ==========
# ============================================================
@router.post("/payments")
def process_payment(
    payment: PaymentRequest,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_patient)
):
    scan = db.query(RadiologyRequestModel).filter(RadiologyRequestModel.id == payment.scan_id).first()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")
    
    if scan.patient_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    scan.status = "paid"
    db.commit()
    
    return {"success": True, "message": "Payment successful", "status": "paid"}

# ============================================================
# ========== جلب أنواع الأشعة ==========
# ============================================================
@router.get("/scan-types")
def get_scan_types(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    return [
        "أشعة سينية (X-Ray)",
        "أشعة مقطعية (CT Scan)",
        "رنين مغناطيسي (MRI)",
        "موجات فوق صوتية (Ultrasound)",
        "أشعة تلفزيونية (Fluoroscopy)",
        "الماموجرام (Mammogram)",
        "قياس كثافة العظام (DEXA)"
    ]

# ============================================================
# ========== جلب أجزاء الجسم ==========
# ============================================================
@router.get("/body-parts")
def get_body_parts(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    return [
        {"id": 1, "name": "الرأس (Head)"},
        {"id": 2, "name": "الرقبة (Neck)"},
        {"id": 3, "name": "الصدر (Chest)"},
        {"id": 4, "name": "البطن (Abdomen)"},
        {"id": 5, "name": "الظهر (Back)"},
        {"id": 6, "name": "الحوض (Pelvis)"},
        {"id": 7, "name": "الكتف (Shoulder)"},
        {"id": 8, "name": "الكوع (Elbow)"},
        {"id": 9, "name": "المعصم (Wrist)"},
        {"id": 10, "name": "اليد (Hand)"},
        {"id": 11, "name": "الورك (Hip)"},
        {"id": 12, "name": "الركبة (Knee)"},
        {"id": 13, "name": "الكاحل (Ankle)"},
        {"id": 14, "name": "القدم (Foot)"},
        {"id": 15, "name": "العمود الفقري (Spine)"},
        {"id": 16, "name": "الفك (Jaw)"},
        {"id": 17, "name": "القلب (Heart)"},
        {"id": 18, "name": "الرئة (Lung)"},
        {"id": 19, "name": "الكبد (Liver)"},
        {"id": 20, "name": "الكلى (Kidney)"}
    ]

# ============================================================
# ========== 📊 إحصائيات الإيرادات (لفني الأشعة) ==========
# ============================================================
@router.get("/revenue")
def get_radiology_revenue(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_radiology_tech)
):
    """
    جلب إجمالي إيرادات الأشعة (من الطلبات المدفوعة والمكتملة)
    """
    # إيرادات الطلبات المدفوعة
    paid_revenue = db.query(func.sum(RadiologyRequestModel.total_amount)).filter(
        RadiologyRequestModel.status == "paid"
    ).scalar() or 0
    
    # إيرادات الطلبات المكتملة
    completed_revenue = db.query(func.sum(RadiologyRequestModel.total_amount)).filter(
        RadiologyRequestModel.status == "completed"
    ).scalar() or 0
    
    # إجمالي الإيرادات
    total_revenue = paid_revenue + completed_revenue
    
    return {
        "total_revenue": float(total_revenue),
        "paid_revenue": float(paid_revenue),
        "completed_revenue": float(completed_revenue)
    }

# ============================================================
# ========== رفع صور و PDF للأشعة ==========
# ============================================================
UPLOAD_DIR = "uploads/radiology"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/upload-images")
async def upload_radiology_images(
    files: List[UploadFile] = File(...),
    scan_id: int = Form(...),
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_radiology_tech)
):
    scan_folder = os.path.join(UPLOAD_DIR, str(scan_id))
    os.makedirs(scan_folder, exist_ok=True)
    
    uploaded_files = []
    for file in files:
        original_name = file.filename
        extension = original_name.split('.')[-1].lower() if '.' in original_name else ''
        safe_name = original_name.replace(' ', '_')
        timestamp = datetime.utcnow().timestamp()
        filename = f"{timestamp}_{safe_name}"
        file_path = os.path.join(scan_folder, filename)
        
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        uploaded_files.append({
            "filename": filename,
            "original_name": original_name,
            "path": file_path,
            "url": f"/files/radiology/{scan_id}/{filename}",
            "type": "pdf" if extension == "pdf" else "image",
            "scan_id": scan_id
        })
    
    return {"files": uploaded_files, "count": len(uploaded_files), "scan_id": scan_id}

# ============================================================
# ========== جلب ملفات الأشعة ==========
# ============================================================
@router.get("/requests/{scan_id}/images")
def get_scan_images(
    scan_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    scan_folder = os.path.join(UPLOAD_DIR, str(scan_id))
    images = []
    
    if os.path.exists(scan_folder):
        for file in os.listdir(scan_folder):
            extension = file.split('.')[-1].lower() if '.' in file else ''
            images.append({
                "id": file,
                "filename": file,
                "url": f"/files/radiology/{scan_id}/{file}",
                "type": "pdf" if extension == "pdf" else "image"
            })
    
    return images

# ============================================================
# ========== حذف ملفات الأشعة ==========
# ============================================================
@router.delete("/images/{scan_id}/{image_id}")
def delete_scan_image(
    scan_id: int,
    image_id: str,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_radiology_tech)
):
    file_path = os.path.join(UPLOAD_DIR, str(scan_id), image_id)
    if os.path.exists(file_path):
        os.remove(file_path)
        return {"message": "File deleted successfully"}
    raise HTTPException(status_code=404, detail="File not found")


# ============================================================
# ========== جلب تفاصيل طلب أشعة معين ==========
# ============================================================
@router.get("/requests/{request_id}")
def get_radiology_request_by_id(
    request_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """جلب تفاصيل طلب أشعة معين"""
    request = db.query(RadiologyRequestModel).filter(RadiologyRequestModel.id == request_id).first()
    if not request:
        raise HTTPException(status_code=404, detail="طلب الأشعة غير موجود")
    
    # التحقق من الصلاحية
    if current_user.role == "patient" and request.patient_id != current_user.id:
        raise HTTPException(status_code=403, detail="غير مصرح لك بالوصول إلى هذا الطلب")
    if current_user.role == "doctor" and request.doctor_id != current_user.id:
        raise HTTPException(status_code=403, detail="غير مصرح لك بالوصول إلى هذا الطلب")
    
    patient = db.query(UserModel).filter(UserModel.id == request.patient_id).first()
    doctor = db.query(UserModel).filter(UserModel.id == request.doctor_id).first()
    radiology_tech = db.query(UserModel).filter(UserModel.id == request.radiology_tech_id).first()
    
    return {
        "id": request.id,
        "patient_id": request.patient_id,
        "patient_name": patient.username if patient else None,
        "doctor_id": request.doctor_id,
        "doctor_name": doctor.username if doctor else None,
        "radiology_tech_id": request.radiology_tech_id,
        "radiology_tech_name": radiology_tech.username if radiology_tech else None,
        "scan_type": request.scan_type,
        "body_part": request.body_part,
        "description": request.description,
        "status": request.status,
        "total_amount": request.total_amount,
        "result": request.result,
        "requested_at": request.requested_at,
        "completed_at": request.completed_at
    }