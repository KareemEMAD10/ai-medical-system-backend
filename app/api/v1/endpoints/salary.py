from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel
from app.core.security import check_admin, get_current_user
from app.infrastructure.database.session import get_db
from app.infrastructure.models.user_model import UserModel
from app.infrastructure.models.salary_model import SalaryModel

router = APIRouter(prefix="/salary", tags=["Salary Management"])

class SalaryCreate(BaseModel):
    user_id: int
    base_salary: float = 0.0
    bonus_percent: float = 0.0
    per_visit_rate: float = 0.0
    per_service_rate: float = 0.0
    effective_from: datetime
    effective_to: Optional[datetime] = None
    notes: Optional[str] = None

class SalaryResponse(BaseModel):
    id: int
    user_id: int
    user_name: Optional[str] = None
    role: str
    base_salary: float
    bonus_percent: float
    per_visit_rate: float
    per_service_rate: float
    is_active: bool
    effective_from: datetime
    effective_to: Optional[datetime]
    notes: Optional[str]
    
    class Config:
        from_attributes = True

@router.post("/", response_model=SalaryResponse)
def create_salary(
    data: SalaryCreate,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    user = db.query(UserModel).filter(UserModel.id == data.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    old_salaries = db.query(SalaryModel).filter(
        SalaryModel.user_id == data.user_id,
        SalaryModel.is_active == True
    ).all()
    
    for old in old_salaries:
        old.is_active = False
        old.effective_to = datetime.utcnow()
    
    new_salary = SalaryModel(
        user_id=data.user_id,
        role=user.role,
        base_salary=data.base_salary,
        bonus_percent=data.bonus_percent,
        per_visit_rate=data.per_visit_rate,
        per_service_rate=data.per_service_rate,
        effective_from=data.effective_from,
        effective_to=data.effective_to,
        updated_by=current_user.id,
        notes=data.notes
    )
    
    db.add(new_salary)
    db.commit()
    db.refresh(new_salary)
    
    return {
        "id": new_salary.id,
        "user_id": new_salary.user_id,
        "user_name": user.username,
        "role": new_salary.role,
        "base_salary": new_salary.base_salary,
        "bonus_percent": new_salary.bonus_percent,
        "per_visit_rate": new_salary.per_visit_rate,
        "per_service_rate": new_salary.per_service_rate,
        "is_active": new_salary.is_active,
        "effective_from": new_salary.effective_from,
        "effective_to": new_salary.effective_to,
        "notes": new_salary.notes
    }

@router.get("/", response_model=List[SalaryResponse])
def get_all_salaries(
    role: Optional[str] = None,
    active_only: bool = True,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    query = db.query(SalaryModel)
    if active_only:
        query = query.filter(SalaryModel.is_active == True)
    if role:
        query = query.filter(SalaryModel.role == role)
    
    salaries = query.all()
    result = []
    for s in salaries:
        user = db.query(UserModel).filter(UserModel.id == s.user_id).first()
        result.append({
            "id": s.id,
            "user_id": s.user_id,
            "user_name": user.username if user else None,
            "role": s.role,
            "base_salary": s.base_salary,
            "bonus_percent": s.bonus_percent,
            "per_visit_rate": s.per_visit_rate,
            "per_service_rate": s.per_service_rate,
            "is_active": s.is_active,
            "effective_from": s.effective_from,
            "effective_to": s.effective_to,
            "notes": s.notes
        })
    return result

@router.get("/user/{user_id}", response_model=SalaryResponse)
def get_user_salary(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    if current_user.role != "admin" and current_user.id != user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    salary = db.query(SalaryModel).filter(
        SalaryModel.user_id == user_id,
        SalaryModel.is_active == True
    ).first()
    
    if not salary:
        raise HTTPException(status_code=404, detail="Salary not found")
    
    user = db.query(UserModel).filter(UserModel.id == user_id).first()
    
    return {
        "id": salary.id,
        "user_id": salary.user_id,
        "user_name": user.username if user else None,
        "role": salary.role,
        "base_salary": salary.base_salary,
        "bonus_percent": salary.bonus_percent,
        "per_visit_rate": salary.per_visit_rate,
        "per_service_rate": salary.per_service_rate,
        "is_active": salary.is_active,
        "effective_from": salary.effective_from,
        "effective_to": salary.effective_to,
        "notes": salary.notes
    }
