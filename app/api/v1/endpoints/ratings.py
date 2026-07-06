from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel
from app.core.security import get_current_user, check_patient, check_doctor
from app.infrastructure.database.session import get_db
from app.infrastructure.models.user_model import UserModel
from app.infrastructure.models.rating_model import DoctorRatingModel
from sqlalchemy import func

router = APIRouter(prefix="/ratings", tags=["Ratings"])

class RatingCreate(BaseModel):
    doctor_id: int
    rating: int
    review: Optional[str] = None

class RatingResponse(BaseModel):
    id: int
    patient_id: int
    patient_name: str
    doctor_id: int
    doctor_name: str
    rating: int
    review: Optional[str]
    created_at: datetime

class DoctorRatingSummary(BaseModel):
    doctor_id: int
    doctor_name: str
    average_rating: float
    total_ratings: int
    rating_distribution: dict

@router.post("/rate-doctor")
def rate_doctor(
    data: RatingCreate,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_patient)
):
    """تقييم طبيب من قبل مريض"""
    if data.rating < 1 or data.rating > 5:
        raise HTTPException(status_code=400, detail="التقييم يجب أن يكون بين 1 و 5")
    
    doctor = db.query(UserModel).filter(
        UserModel.id == data.doctor_id,
        UserModel.role == "doctor"
    ).first()
    
    if not doctor:
        raise HTTPException(status_code=404, detail="الطبيب غير موجود")
    
    existing = db.query(DoctorRatingModel).filter(
        DoctorRatingModel.patient_id == current_user.id,
        DoctorRatingModel.doctor_id == data.doctor_id
    ).first()
    
    if existing:
        existing.rating = data.rating
        existing.review = data.review
        existing.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(existing)
        return {
            "message": "تم تحديث التقييم بنجاح",
            "id": existing.id,
            "rating": existing.rating
        }
    else:
        new_rating = DoctorRatingModel(
            patient_id=current_user.id,
            doctor_id=data.doctor_id,
            rating=data.rating,
            review=data.review
        )
        db.add(new_rating)
        db.commit()
        db.refresh(new_rating)
        return {
            "message": "تم إضافة التقييم بنجاح",
            "id": new_rating.id,
            "rating": new_rating.rating
        }

@router.get("/doctor/{doctor_id}")
def get_doctor_ratings(
    doctor_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """جلب تقييمات طبيب معين"""
    ratings = db.query(DoctorRatingModel).filter(
        DoctorRatingModel.doctor_id == doctor_id
    ).order_by(DoctorRatingModel.created_at.desc()).all()
    
    result = []
    for r in ratings:
        patient = db.query(UserModel).filter(UserModel.id == r.patient_id).first()
        result.append({
            "id": r.id,
            "patient_id": r.patient_id,
            "patient_name": patient.username if patient else None,
            "doctor_id": r.doctor_id,
            "rating": r.rating,
            "review": r.review,
            "created_at": r.created_at
        })
    
    avg = db.query(func.avg(DoctorRatingModel.rating)).filter(
        DoctorRatingModel.doctor_id == doctor_id
    ).scalar() or 0
    
    return {
        "doctor_id": doctor_id,
        "average_rating": round(avg, 1),
        "total_ratings": len(ratings),
        "ratings": result
    }

@router.get("/my-rating/{doctor_id}")
def get_my_rating_for_doctor(
    doctor_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_patient)
):
    """جلب تقييم المريض الحالي لطبيب معين"""
    rating = db.query(DoctorRatingModel).filter(
        DoctorRatingModel.patient_id == current_user.id,
        DoctorRatingModel.doctor_id == doctor_id
    ).first()
    
    if rating:
        return {
            "rated": True,
            "rating": rating.rating,
            "review": rating.review,
            "id": rating.id
        }
    return {"rated": False, "rating": None}