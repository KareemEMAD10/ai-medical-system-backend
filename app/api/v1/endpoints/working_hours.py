from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel
from app.core.security import check_admin, get_current_user
from app.infrastructure.database.session import get_db
from app.infrastructure.models.user_model import UserModel
from app.infrastructure.models.attendance_model import WorkingHoursModel

router = APIRouter(prefix="/working-hours", tags=["Working Hours"])

class WorkingHoursCreate(BaseModel):
    role: str
    day_of_week: int
    start_time: str
    end_time: str

class WorkingHoursResponse(BaseModel):
    id: int
    role: str
    day_of_week: int
    start_time: str
    end_time: str
    is_active: bool
    
    class Config:
        from_attributes = True

class WorkingHoursUpdate(BaseModel):
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    is_active: Optional[bool] = None

@router.post("/", response_model=WorkingHoursResponse)
def create_working_hours(
    data: WorkingHoursCreate,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    existing = db.query(WorkingHoursModel).filter(
        WorkingHoursModel.role == data.role,
        WorkingHoursModel.day_of_week == data.day_of_week,
        WorkingHoursModel.is_active == True
    ).first()
    
    if existing:
        raise HTTPException(status_code=400, detail="Working hours already exist")
    
    new_hours = WorkingHoursModel(
        role=data.role,
        day_of_week=data.day_of_week,
        start_time=data.start_time,
        end_time=data.end_time,
        updated_by=current_user.id
    )
    
    db.add(new_hours)
    db.commit()
    db.refresh(new_hours)
    return new_hours

@router.get("/", response_model=List[WorkingHoursResponse])
def get_all_working_hours(
    role: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    query = db.query(WorkingHoursModel).filter(WorkingHoursModel.is_active == True)
    if role:
        query = query.filter(WorkingHoursModel.role == role)
    return query.all()

@router.get("/by-role/{role}", response_model=List[WorkingHoursResponse])
def get_working_hours_by_role(
    role: str,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    return db.query(WorkingHoursModel).filter(
        WorkingHoursModel.role == role,
        WorkingHoursModel.is_active == True
    ).order_by(WorkingHoursModel.day_of_week).all()

@router.put("/{hours_id}", response_model=WorkingHoursResponse)
def update_working_hours(
    hours_id: int,
    data: WorkingHoursUpdate,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    hours = db.query(WorkingHoursModel).filter(WorkingHoursModel.id == hours_id).first()
    if not hours:
        raise HTTPException(status_code=404, detail="Working hours not found")
    
    if data.start_time is not None:
        hours.start_time = data.start_time
    if data.end_time is not None:
        hours.end_time = data.end_time
    if data.is_active is not None:
        hours.is_active = data.is_active
    
    hours.updated_by = current_user.id
    db.commit()
    db.refresh(hours)
    return hours

@router.delete("/{hours_id}")
def delete_working_hours(
    hours_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    hours = db.query(WorkingHoursModel).filter(WorkingHoursModel.id == hours_id).first()
    if not hours:
        raise HTTPException(status_code=404, detail="Working hours not found")
    
    hours.is_active = False
    hours.updated_by = current_user.id
    db.commit()
    return {"message": "Working hours deleted"}
