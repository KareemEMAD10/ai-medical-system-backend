from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from app.core.security import get_current_user, check_patient, check_doctor
from app.infrastructure.database.session import get_db
from app.infrastructure.models.user_model import UserModel
from app.infrastructure.models.medical_record_model import MedicalRecordModel
from app.infrastructure.models.price_model import LabRequestModel, RadiologyRequestModel, PrescriptionModel
from app.infrastructure.models.ai_models import AIReviewRequestModel
from app.infrastructure.ai.gemini_client import GeminiClient

router = APIRouter(prefix="/ai", tags=["AI"])

# ========== Schemas ==========
class ComplaintAnalysisRequest(BaseModel):
    complaint: str
    complaint_title: Optional[str] = None
    patient_info: Optional[dict] = None

class AIReviewRequestCreate(BaseModel):
    source_type: str
    source_id: int
    request_reason: str
    priority: str = "normal"

class AIReviewRequestResponse(BaseModel):
    id: int
    patient_id: int
    patient_name: Optional[str] = None
    doctor_id: int
    doctor_name: Optional[str] = None
    source_type: str
    source_id: int
    source_title: Optional[str] = None
    request_reason: str
    status: str
    priority: str = "normal"
    ai_response: Optional[str] = None
    doctor_notes: Optional[str] = None
    rejection_reason: Optional[str] = None
    created_at: datetime
    approved_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    rejected_at: Optional[datetime] = None

class AIReviewApprove(BaseModel):
    approve: bool
    doctor_notes: Optional[str] = None
    rejection_reason: Optional[str] = None


# ========== مساعد: جلب تفاصيل المصدر ==========
def get_source_details(db: Session, source_type: str, source_id: int):
    """جلب تفاصيل المصدر (كشف، تحليل، أشعة، روشتة)"""
    if source_type == "medical_record":
        record = db.query(MedicalRecordModel).filter(MedicalRecordModel.id == source_id).first()
        if record:
            return {
                "title": record.diagnosis,
                "doctor_id": record.doctor_id,
                "details": {
                    "diagnosis": record.diagnosis,
                    "chief_complaint": record.chief_complaint,
                    "treatment_plan": record.treatment_plan,
                    "symptoms": record.symptoms
                }
            }
    elif source_type == "lab":
        lab = db.query(LabRequestModel).filter(LabRequestModel.id == source_id).first()
        if lab:
            return {
                "title": lab.test_name,
                "doctor_id": lab.doctor_id,
                "details": {
                    "test_name": lab.test_name,
                    "test_type": lab.test_type,
                    "result": lab.result,
                    "description": lab.description
                }
            }
    elif source_type == "radiology":
        rad = db.query(RadiologyRequestModel).filter(RadiologyRequestModel.id == source_id).first()
        if rad:
            return {
                "title": rad.scan_type,
                "doctor_id": rad.doctor_id,
                "details": {
                    "scan_type": rad.scan_type,
                    "body_part": rad.body_part,
                    "result": rad.result,
                    "description": rad.description
                }
            }
    elif source_type == "prescription":
        prescription = db.query(PrescriptionModel).filter(PrescriptionModel.id == source_id).first()
        if prescription:
            return {
                "title": "روشتة طبية",
                "doctor_id": prescription.doctor_id,
                "details": {
                    "medications": prescription.medications,
                    "instructions": prescription.instructions,
                    "total_amount": prescription.total_amount
                }
            }
    return None


# ========== 1. جلب المصادر المتاحة للمريض ==========
@router.get("/available-sources")
def get_available_sources(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_patient)
):
    """جلب جميع المصادر المتاحة للمريض لطلب شرح AI"""
    
    medical_records = db.query(MedicalRecordModel).filter(
        MedicalRecordModel.patient_id == current_user.id
    ).all()
    
    lab_results = db.query(LabRequestModel).filter(
        LabRequestModel.patient_id == current_user.id
    ).all()
    
    radiology_results = db.query(RadiologyRequestModel).filter(
        RadiologyRequestModel.patient_id == current_user.id
    ).all()
    
    prescriptions = db.query(PrescriptionModel).filter(
        PrescriptionModel.patient_id == current_user.id
    ).all()
    
    result = {
        "medical_records": [],
        "lab_results": [],
        "radiology_results": [],
        "prescriptions": []
    }
    
    for r in medical_records:
        doctor = db.query(UserModel).filter(UserModel.id == r.doctor_id).first()
        existing = db.query(AIReviewRequestModel).filter(
            AIReviewRequestModel.source_type == "medical_record",
            AIReviewRequestModel.source_id == r.id,
            AIReviewRequestModel.status.in_(["pending_doctor", "approved"])
        ).first()
        
        result["medical_records"].append({
            "id": r.id,
            "title": r.diagnosis,
            "subtitle": f"د. {doctor.username if doctor else 'غير محدد'}",
            "has_pending_request": existing is not None,
            "pending_status": existing.status if existing else None
        })
    
    for lab in lab_results:
        doctor = db.query(UserModel).filter(UserModel.id == lab.doctor_id).first()
        existing = db.query(AIReviewRequestModel).filter(
            AIReviewRequestModel.source_type == "lab",
            AIReviewRequestModel.source_id == lab.id,
            AIReviewRequestModel.status.in_(["pending_doctor", "approved"])
        ).first()
        
        result["lab_results"].append({
            "id": lab.id,
            "title": lab.test_name,
            "subtitle": f"د. {doctor.username if doctor else 'غير محدد'}",
            "has_pending_request": existing is not None,
            "pending_status": existing.status if existing else None
        })
    
    for rad in radiology_results:
        doctor = db.query(UserModel).filter(UserModel.id == rad.doctor_id).first()
        existing = db.query(AIReviewRequestModel).filter(
            AIReviewRequestModel.source_type == "radiology",
            AIReviewRequestModel.source_id == rad.id,
            AIReviewRequestModel.status.in_(["pending_doctor", "approved"])
        ).first()
        
        result["radiology_results"].append({
            "id": rad.id,
            "title": rad.scan_type,
            "subtitle": f"د. {doctor.username if doctor else 'غير محدد'}",
            "has_pending_request": existing is not None,
            "pending_status": existing.status if existing else None
        })
    
    for p in prescriptions:
        doctor = db.query(UserModel).filter(UserModel.id == p.doctor_id).first()
        existing = db.query(AIReviewRequestModel).filter(
            AIReviewRequestModel.source_type == "prescription",
            AIReviewRequestModel.source_id == p.id,
            AIReviewRequestModel.status.in_(["pending_doctor", "approved"])
        ).first()
        
        result["prescriptions"].append({
            "id": p.id,
            "title": "روشتة طبية",
            "subtitle": f"د. {doctor.username if doctor else 'غير محدد'}",
            "has_pending_request": existing is not None,
            "pending_status": existing.status if existing else None
        })
    
    return result


# ========== 2. المريض: طلب مراجعة AI جديد ==========
@router.post("/reviews/request", response_model=AIReviewRequestResponse)
def request_ai_review(
    request_data: AIReviewRequestCreate,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_patient)
):
    """إرسال طلب شرح AI جديد من أي مصدر"""
    
    source = get_source_details(db, request_data.source_type, request_data.source_id)
    if not source:
        raise HTTPException(status_code=404, detail="المصدر غير موجود")
    
    existing = db.query(AIReviewRequestModel).filter(
        AIReviewRequestModel.source_type == request_data.source_type,
        AIReviewRequestModel.source_id == request_data.source_id,
        AIReviewRequestModel.status.in_(["pending_doctor", "approved"])
    ).first()
    
    if existing:
        raise HTTPException(status_code=400, detail="يوجد طلب سابق لهذا المصدر قيد المراجعة")
    
    review_request = AIReviewRequestModel(
        patient_id=current_user.id,
        doctor_id=source["doctor_id"],
        source_type=request_data.source_type,
        source_id=request_data.source_id,
        request_reason=request_data.request_reason,
        priority=request_data.priority,
        status="pending_doctor"
    )
    db.add(review_request)
    db.commit()
    db.refresh(review_request)
    
    doctor = db.query(UserModel).filter(UserModel.id == review_request.doctor_id).first()
    
    return {
        "id": review_request.id,
        "patient_id": review_request.patient_id,
        "patient_name": current_user.username,
        "doctor_id": review_request.doctor_id,
        "doctor_name": doctor.username if doctor else None,
        "source_type": review_request.source_type,
        "source_id": review_request.source_id,
        "source_title": source["title"],
        "request_reason": review_request.request_reason,
        "status": review_request.status,
        "priority": review_request.priority,
        "ai_response": review_request.ai_response,
        "doctor_notes": review_request.doctor_notes,
        "rejection_reason": review_request.rejection_reason,
        "created_at": review_request.created_at,
        "approved_at": review_request.approved_at,
        "completed_at": review_request.completed_at,
        "rejected_at": review_request.rejected_at
    }


# ========== 3. الدكتور: جلب الطلبات المعلقة ==========
@router.get("/reviews/pending", response_model=List[AIReviewRequestResponse])
def get_pending_reviews(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_doctor)
):
    """جلب الطلبات المعلقة التي تنتظر موافقة الدكتور"""
    
    pending = db.query(AIReviewRequestModel).filter(
        AIReviewRequestModel.doctor_id == current_user.id,
        AIReviewRequestModel.status == "pending_doctor"
    ).order_by(
        AIReviewRequestModel.priority.desc(),
        AIReviewRequestModel.created_at.asc()
    ).all()
    
    result = []
    for r in pending:
        patient = db.query(UserModel).filter(UserModel.id == r.patient_id).first()
        source = get_source_details(db, r.source_type, r.source_id)
        
        result.append({
            "id": r.id,
            "patient_id": r.patient_id,
            "patient_name": patient.username if patient else "غير معروف",
            "doctor_id": r.doctor_id,
            "doctor_name": current_user.username,
            "source_type": r.source_type,
            "source_id": r.source_id,
            "source_title": source["title"] if source else None,
            "request_reason": r.request_reason,
            "status": r.status,
            "priority": r.priority,
            "ai_response": r.ai_response,
            "doctor_notes": r.doctor_notes,
            "rejection_reason": r.rejection_reason,
            "created_at": r.created_at,
            "approved_at": r.approved_at,
            "completed_at": r.completed_at,
            "rejected_at": r.rejected_at
        })
    
    return result


# ========== 4. جلب التحليل المقترح من AI ==========
@router.get("/reviews/{review_id}/suggested-analysis")
def get_suggested_analysis(
    review_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_doctor)
):
    """جلب تحليل AI المقترح للطلب قبل الموافقة"""
    
    review = db.query(AIReviewRequestModel).filter(
        AIReviewRequestModel.id == review_id,
        AIReviewRequestModel.doctor_id == current_user.id
    ).first()
    
    if not review:
        raise HTTPException(status_code=404, detail="الطلب غير موجود")
    
    source = get_source_details(db, review.source_type, review.source_id)
    
    if not source:
        raise HTTPException(status_code=404, detail="المصدر غير موجود")
    
    if review.source_type == "medical_record":
        details = source["details"]
        prompt = f"""
        أنت طبيب متخصص. قم بتحليل الحالة الطبية التالية وتقديم شرح مقترح للمريض:
        
        التشخيص: {details.get('diagnosis')}
        الشكوى الرئيسية: {details.get('chief_complaint')}
        الخطة العلاجية: {details.get('treatment_plan')}
        
        قدم شرحاً واضحاً ومبسطاً للمريض باللغة العربية.
        """
        user_input = details.get('diagnosis')
    else:
        prompt = "قم بتحليل البيانات الطبية التالية وتقديم شرح مبسط للمريض."
        user_input = str(source.get('details', {}))
    
    try:
        gemini = GeminiClient()
        suggested_response = gemini.get_response(user_input, prompt)
        
        return {
            "suggested_response": suggested_response,
            "source": source
        }
    except Exception as e:
        return {
            "suggested_response": f"عذراً، حدث خطأ في تحليل الذكاء الاصطناعي: {str(e)}",
            "source": source
        }


# ========== 5. الدكتور: الموافقة أو الرفض ==========
@router.post("/reviews/{review_id}/approve")
def approve_ai_review(
    review_id: int,
    approval: AIReviewApprove,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_doctor)
):
    """موافقة أو رفض طلب شرح AI"""
    
    review = db.query(AIReviewRequestModel).filter(
        AIReviewRequestModel.id == review_id,
        AIReviewRequestModel.doctor_id == current_user.id
    ).first()
    
    if not review:
        raise HTTPException(status_code=404, detail="الطلب غير موجود")
    
    if review.status != "pending_doctor":
        raise HTTPException(status_code=400, detail=f"لا يمكن معالجة طلب بحالة: {review.status}")
    
    if not approval.approve:
        review.status = "rejected"
        review.rejected_at = datetime.utcnow()
        review.rejection_reason = approval.rejection_reason
        review.doctor_notes = approval.doctor_notes
        db.commit()
        return {
            "status": "rejected",
            "message": "تم رفض الطلب، ولن يظهر للمريض",
            "review_id": review.id
        }
    
    review.status = "approved"
    review.approved_at = datetime.utcnow()
    review.doctor_notes = approval.doctor_notes
    db.commit()
    
    source = get_source_details(db, review.source_type, review.source_id)
    
    gemini = GeminiClient()
    prompt = f"""قم بتحليل البيانات الطبية التالية وتقديم شرح مفصل للمريض باللغة العربية.
    البيانات: {source.get('details', {})}
    """
    try:
        ai_response = gemini.get_response(str(source.get('details', {})), prompt)
    except:
        ai_response = "تمت الموافقة على طلبك، ولكن حدث خطأ في إنشاء الشرح التفصيلي. يرجى التواصل مع الدكتور للحصول على شرح مفصل."
    
    review.ai_response = ai_response
    review.status = "completed"
    review.completed_at = datetime.utcnow()
    db.commit()
    
    return {
        "status": "completed",
        "message": "تمت الموافقة على الطلب وتم إنشاء شرح AI، وهو الآن ظاهر للمريض",
        "review_id": review.id,
        "ai_response": ai_response
    }


# ========== 6. جلب طلباتي ==========
@router.get("/reviews/my-requests", response_model=List[AIReviewRequestResponse])
def get_my_ai_requests(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """جلب جميع طلبات شرح AI الخاصة بي"""
    
    if current_user.role == "patient":
        my_requests = db.query(AIReviewRequestModel).filter(
            AIReviewRequestModel.patient_id == current_user.id
        ).order_by(AIReviewRequestModel.created_at.desc()).all()
    elif current_user.role == "doctor":
        my_requests = db.query(AIReviewRequestModel).filter(
            AIReviewRequestModel.doctor_id == current_user.id,
            AIReviewRequestModel.status.in_(["approved", "completed", "rejected"])
        ).order_by(AIReviewRequestModel.created_at.desc()).all()
    else:
        my_requests = []
    
    result = []
    for r in my_requests:
        doctor = db.query(UserModel).filter(UserModel.id == r.doctor_id).first()
        patient = db.query(UserModel).filter(UserModel.id == r.patient_id).first()
        source = get_source_details(db, r.source_type, r.source_id)
        
        result.append({
            "id": r.id,
            "patient_id": r.patient_id,
            "patient_name": patient.username if patient else "غير معروف",
            "doctor_id": r.doctor_id,
            "doctor_name": doctor.username if doctor else "غير معروف",
            "source_type": r.source_type,
            "source_id": r.source_id,
            "source_title": source["title"] if source else None,
            "request_reason": r.request_reason,
            "status": r.status,
            "priority": r.priority,
            "ai_response": r.ai_response if r.status == "completed" else None,
            "doctor_notes": r.doctor_notes,
            "rejection_reason": r.rejection_reason,
            "created_at": r.created_at,
            "approved_at": r.approved_at,
            "completed_at": r.completed_at,
            "rejected_at": r.rejected_at
        })
    
    return result


# ========== 7. جلب تفاصيل طلب معين ==========
@router.get("/reviews/{review_id}")
def get_ai_review_details(
    review_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """جلب تفاصيل طلب شرح AI معين"""
    
    review = db.query(AIReviewRequestModel).filter(
        AIReviewRequestModel.id == review_id
    ).first()
    
    if not review:
        raise HTTPException(status_code=404, detail="الطلب غير موجود")
    
    if current_user.role == "patient" and review.patient_id != current_user.id:
        raise HTTPException(status_code=403, detail="غير مصرح لك بالوصول إلى هذا الطلب")
    if current_user.role == "doctor" and review.doctor_id != current_user.id:
        raise HTTPException(status_code=403, detail="غير مصرح لك بالوصول إلى هذا الطلب")
    
    doctor = db.query(UserModel).filter(UserModel.id == review.doctor_id).first()
    patient = db.query(UserModel).filter(UserModel.id == review.patient_id).first()
    source = get_source_details(db, review.source_type, review.source_id)
    
    return {
        "id": review.id,
        "patient": {
            "id": patient.id,
            "name": patient.username,
            "email": patient.email
        } if patient else None,
        "doctor": {
            "id": doctor.id,
            "name": doctor.username,
            "specialty": doctor.specialty
        } if doctor else None,
        "source": {
            "type": review.source_type,
            "id": review.source_id,
            "title": source["title"] if source else None,
            "details": source["details"] if source else None
        },
        "request_reason": review.request_reason,
        "status": review.status,
        "priority": review.priority,
        "ai_response": review.ai_response,
        "doctor_notes": review.doctor_notes,
        "rejection_reason": review.rejection_reason,
        "created_at": review.created_at,
        "approved_at": review.approved_at,
        "completed_at": review.completed_at,
        "rejected_at": review.rejected_at
    }


# ========== 8. تحليل الشكوى ==========
@router.post("/analyze-complaint")
def analyze_complaint(
    data: ComplaintAnalysisRequest,
    current_user: UserModel = Depends(get_current_user)
):
    """تحليل شكوى المريض باستخدام الذكاء الاصطناعي"""
    
    gemini = GeminiClient()
    instruction = f"""
    حلل شكوى المريض التالية وقدم:
    1. التشخيص المحتمل (1-2 سطر)
    2. الفحوصات الموصى بها
    3. نصيحة عاجلة
    الشكوى: {data.complaint}
    """
    response = gemini.get_response(data.complaint, instruction)
    return {"analysis": response, "status": "success"}


# ========== 9. تحليل الأشعة ==========
@router.post("/analyze-radiology")
def analyze_radiology(
    data: dict,
    current_user: UserModel = Depends(get_current_user)
):
    """تحليل نتائج الأشعة باستخدام الذكاء الاصطناعي"""
    try:
        gemini = GeminiClient()
        
        scan_type = data.get("scan_type", "غير محدد")
        body_part = data.get("body_part", "غير محدد")
        result_text = data.get("result", "")
        
        if result_text:
            prompt = f"""
            أنت طبيب أشعة خبير. قم بتحليل تقرير الأشعة التالي:
            
            نوع الأشعة: {scan_type}
            الجزء المصور: {body_part}
            التقرير: {result_text}
            
            قدم شرحاً مبسطاً للمريض باللغة العربية يتضمن:
            1. ملخص النتائج
            2. أي مشاكل ملحوظة
            3. توصيات طبية
            """
            response = gemini.get_response(result_text, prompt)
        else:
            prompt = f"""
            قدم معلومات عامة عن أشعة {scan_type} للجزء {body_part} باللغة العربية.
            """
            response = gemini.get_response(f"أشعة {scan_type}", prompt)
        
        return {"analysis": response, "success": True}
        
    except Exception as e:
        print(f"AI Radiology Error: {str(e)}")
        return {"analysis": f"حدث خطأ: {str(e)}", "success": False}


# ========== 10. تحليل التحاليل ==========
@router.post("/analyze-lab")
def analyze_lab(
    data: dict,
    current_user: UserModel = Depends(get_current_user)
):
    """تحليل نتائج التحاليل الطبية باستخدام الذكاء الاصطناعي"""
    try:
        gemini = GeminiClient()
        
        test_name = data.get("test_name", "غير محدد")
        result_text = data.get("result", "")
        
        if result_text:
            prompt = f"""
            أنت طبيب تحاليل طبية. حلل نتيجة تحليل {test_name} التالية:
            
            النتيجة: {result_text}
            
            قدم شرحاً مبسطاً للمريض باللغة العربية يتضمن:
            1. معنى النتيجة
            2. إذا كانت طبيعية أم لا
            3. توصيات طبية
            """
            response = gemini.get_response(result_text, prompt)
        else:
            response = f"تحليل {test_name} - يرجى إدخال النتيجة للتحليل"
        
        return {"analysis": response, "success": True}
        
    except Exception as e:
        print(f"AI Lab Error: {str(e)}")
        return {"analysis": f"حدث خطأ: {str(e)}", "success": False}

# ... باقي الكود ...

# ========== 11. تحليل الروشتة ==========
@router.post("/analyze-prescription")
def analyze_prescription(
    data: dict,
    current_user: UserModel = Depends(get_current_user)
):
    """تحليل الروشتة الطبية باستخدام الذكاء الاصطناعي"""
    try:
        gemini = GeminiClient()
        
        medications = data.get("medications", "")
        instructions = data.get("instructions", "")
        
        prompt = f"""
        أنت طبيب متخصص في الأدوية. اشرح الروشتة التالية للمريض:
        
        الأدوية: {medications}
        التعليمات: {instructions}
        
        قدم شرحاً بسيطاً باللغة العربية.
        """
        
        response = gemini.get_response(medications, prompt)
        return {"suggestion": response, "success": True}
        
    except Exception as e:
        print(f"AI Prescription Error: {str(e)}")
        return {"suggestion": f"حدث خطأ: {str(e)}", "success": False}