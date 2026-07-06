from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime
from app.core.security import get_current_user, check_doctor, check_pharmacist, check_admin
from app.infrastructure.database.session import get_db
from app.infrastructure.models.user_model import UserModel
from app.infrastructure.models.price_model import PrescriptionModel
from app.infrastructure.models.financial_model import FinancialTransactionModel
from pydantic import BaseModel
from typing import Optional

router = APIRouter(prefix="/pharmacy", tags=["Pharmacy"])

# ========== Schema للدفع ==========
class PaymentRequest(BaseModel):
    prescription_id: int
    amount: float
    payment_method: str
    patient_id: int


@router.get("/prescriptions")
def get_prescriptions(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    print(f"🔍 Current user role: {current_user.role}, id: {current_user.id}")
    
    if current_user.role == "doctor":
        prescriptions = db.query(PrescriptionModel).filter(
            PrescriptionModel.doctor_id == current_user.id
        ).order_by(PrescriptionModel.created_at.desc()).all()
    elif current_user.role == "patient":
        prescriptions = db.query(PrescriptionModel).filter(
            PrescriptionModel.patient_id == current_user.id
        ).order_by(PrescriptionModel.created_at.desc()).all()
        print(f"📝 عدد الروشتات للمريض {current_user.id}: {len(prescriptions)}")
    else:
        prescriptions = db.query(PrescriptionModel).order_by(PrescriptionModel.created_at.desc()).all()
    
    result = []
    for p in prescriptions:
        patient = db.query(UserModel).filter(UserModel.id == p.patient_id).first()
        doctor = db.query(UserModel).filter(UserModel.id == p.doctor_id).first()
        pharmacist = db.query(UserModel).filter(UserModel.id == p.pharmacist_id).first()
        result.append({
            "id": p.id,
            "patient_id": p.patient_id,
            "patient_name": patient.username if patient else None,
            "doctor_id": p.doctor_id,
            "doctor_name": doctor.username if doctor else None,
            "pharmacist_id": p.pharmacist_id,
            "pharmacist_name": pharmacist.username if pharmacist else None,
            "medications": p.medications,
            "instructions": p.instructions,
            "status": p.status,
            "total_amount": p.total_amount,
            "created_at": p.created_at,
            "dispensed_at": p.dispensed_at
        })
    
    print(f"✅ أول روشتة في النتيجة: {result[0] if result else 'None'}")
    print(f"✅ patient_id في أول روشتة: {result[0]['patient_id'] if result else 'None'}")
    return result


@router.post("/prescriptions")
def create_prescription(
    data: dict,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_doctor)
):
    new_prescription = PrescriptionModel(
        patient_id=data['patient_id'],
        doctor_id=current_user.id,
        medications=data['medications'],
        instructions=data.get('instructions', ''),
        status="pending",
        total_amount=data.get('total_amount', 0),
        created_at=datetime.utcnow()
    )
    db.add(new_prescription)
    db.commit()
    db.refresh(new_prescription)
    print(f"✅ تم إنشاء روشتة جديدة: ID={new_prescription.id}, Patient ID={new_prescription.patient_id}, Doctor ID={new_prescription.doctor_id}")
    return {"message": "Prescription created", "id": new_prescription.id}


@router.put("/prescriptions/{prescription_id}/dispense")
def dispense_prescription(
    prescription_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_pharmacist)
):
    prescription = db.query(PrescriptionModel).filter(PrescriptionModel.id == prescription_id).first()
    if not prescription:
        raise HTTPException(status_code=404, detail="Prescription not found")
    
    if prescription.status == "dispensed":
        raise HTTPException(status_code=400, detail="Already dispensed")
    
    if prescription.total_amount <= 0:
        raise HTTPException(status_code=400, detail="Price not set")
    
    prescription.status = "dispensed"
    prescription.dispensed_at = datetime.utcnow()
    prescription.pharmacist_id = current_user.id
    
    # ===== إضافة المعاملة المالية =====
    transaction = FinancialTransactionModel(
        account_type="pharmacy",
        user_id=prescription.patient_id,
        transaction_type="credit",
        amount=prescription.total_amount,
        description=f"صرف روشتة #{prescription.id}",
        patient_id=prescription.patient_id,
        reference_id=prescription.id,
        status="completed",
        payment_method="cash",
        created_at=datetime.utcnow()
    )
    db.add(transaction)
    # =================================
    
    db.commit()
    return {"message": "Prescription dispensed successfully"}


@router.post("/payments")
def process_payment(
    payment: PaymentRequest,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """
    معالجة دفع روشتة من قبل المريض
    """
    prescription = db.query(PrescriptionModel).filter(
        PrescriptionModel.id == payment.prescription_id
    ).first()
    
    if not prescription:
        raise HTTPException(status_code=404, detail="Prescription not found")
    
    if current_user.role == "patient" and prescription.patient_id != current_user.id:
        raise HTTPException(status_code=403, detail="غير مصرح لك بالدفع لهذه الروشتة")
    
    print(f"✅ تم استلام دفع بقيمة {payment.amount} ج.م للروشتة {payment.prescription_id} عبر {payment.payment_method}")
    
    return {
        "success": True,
        "message": f"تم الدفع بنجاح بقيمة {payment.amount} ج.م",
        "prescription_id": payment.prescription_id,
        "amount": payment.amount,
        "payment_method": payment.payment_method,
        "paid_at": datetime.utcnow().isoformat()
    }


@router.get("/medications")
def get_medications(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    return [
        {"id": 1, "name": "بانادول (Paracetamol) 500mg", "category": "مسكنات", "sub_category": "مسكنات ألم", "price": 8.50, "quantity": 500, "unit": "قرص"},
        {"id": 2, "name": "إيبوبروفين (Brufen) 400mg", "category": "مسكنات", "sub_category": "مضادات التهاب", "price": 12.00, "quantity": 300, "unit": "قرص"},
        {"id": 3, "name": "ديكلوفيناك (Voltaren) 50mg", "category": "مسكنات", "sub_category": "مضادات التهاب", "price": 15.00, "quantity": 250, "unit": "قرص"},
        {"id": 4, "name": "أموكسيسيلين (Amoxicillin) 500mg", "category": "مضادات حيوية", "sub_category": "بنسلينات", "price": 22.00, "quantity": 400, "unit": "كبسولة"},
        {"id": 5, "name": "أزيثروميسين (Azithromycin) 500mg", "category": "مضادات حيوية", "sub_category": "ماكروليدات", "price": 35.00, "quantity": 200, "unit": "قرص"},
        {"id": 6, "name": "أملوديبين (Amlodipine) 5mg", "category": "قلب وضغط", "sub_category": "مضادات الكالسيوم", "price": 18.00, "quantity": 200, "unit": "قرص"},
        {"id": 7, "name": "لوسارتان (Losartan) 50mg", "category": "قلب وضغط", "sub_category": "مضادات الأنجيوتنسين", "price": 22.00, "quantity": 180, "unit": "قرص"},
        {"id": 8, "name": "ميتفورمين (Metformin) 500mg", "category": "سكري", "sub_category": "بيجوانيدات", "price": 15.00, "quantity": 300, "unit": "قرص"},
        {"id": 9, "name": "أوميبرازول (Omeprazole) 20mg", "category": "جهاز هضمي", "sub_category": "مثبطات مضخة البروتون", "price": 14.00, "quantity": 250, "unit": "كبسولة"},
        {"id": 10, "name": "جلوكوزامين (Glucosamine) 500mg", "category": "عظام ومفاصل", "sub_category": "مكملات", "price": 40.00, "quantity": 120, "unit": "قرص"},
        {"id": 11, "name": "سالبوتامول (Ventolin) 100mcg", "category": "جهاز تنفسي", "sub_category": "موسعات قصبات", "price": 28.00, "quantity": 120, "unit": "بخاخة"},
        {"id": 12, "name": "سيتريزين (Cetirizine) 10mg", "category": "جهاز تنفسي", "sub_category": "مضادات حساسية", "price": 10.00, "quantity": 300, "unit": "قرص"},
    ]


@router.get("/medications/categories")
def get_medication_categories(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    return ["مسكنات", "مضادات حيوية", "قلب وضغط", "سكري", "جهاز هضمي", "عظام ومفاصل", "جهاز تنفسי"]


@router.put("/prescriptions/{prescription_id}/set-price")
def set_prescription_price(
    prescription_id: int,
    data: dict,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_pharmacist)
):
    prescription = db.query(PrescriptionModel).filter(PrescriptionModel.id == prescription_id).first()
    if not prescription:
        raise HTTPException(status_code=404, detail="Prescription not found")
    prescription.total_amount = data.get('total_amount', 0)
    prescription.status = "price_set"
    db.commit()
    return {"message": "Price set successfully"}



# ============================================================
# ========== جلب تفاصيل روشتة معينة ==========
# ============================================================
@router.get("/prescriptions/{prescription_id}")
def get_prescription_by_id(
    prescription_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """جلب تفاصيل روشتة معينة"""
    prescription = db.query(PrescriptionModel).filter(PrescriptionModel.id == prescription_id).first()
    if not prescription:
        raise HTTPException(status_code=404, detail="الروشتة غير موجودة")
    
    # التحقق من الصلاحية
    if current_user.role == "patient" and prescription.patient_id != current_user.id:
        raise HTTPException(status_code=403, detail="غير مصرح لك بالوصول إلى هذه الروشتة")
    if current_user.role == "doctor" and prescription.doctor_id != current_user.id:
        raise HTTPException(status_code=403, detail="غير مصرح لك بالوصول إلى هذه الروشتة")
    
    patient = db.query(UserModel).filter(UserModel.id == prescription.patient_id).first()
    doctor = db.query(UserModel).filter(UserModel.id == prescription.doctor_id).first()
    pharmacist = db.query(UserModel).filter(UserModel.id == prescription.pharmacist_id).first()
    
    return {
        "id": prescription.id,
        "patient_id": prescription.patient_id,
        "patient_name": patient.username if patient else None,
        "doctor_id": prescription.doctor_id,
        "doctor_name": doctor.username if doctor else None,
        "pharmacist_id": prescription.pharmacist_id,
        "pharmacist_name": pharmacist.username if pharmacist else None,
        "medications": prescription.medications,
        "instructions": prescription.instructions,
        "status": prescription.status,
        "total_amount": prescription.total_amount,
        "created_at": prescription.created_at,
        "dispensed_at": prescription.dispensed_at
    }