from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, date
from pydantic import BaseModel
from app.core.security import get_current_user, check_admin
from app.infrastructure.database.session import get_db
from app.infrastructure.models.user_model import UserModel
from app.infrastructure.models.attendance_model import AttendanceModel, WorkingHoursModel

router = APIRouter(prefix="/attendance", tags=["Attendance"])

class CheckInRequest(BaseModel):
    notes: Optional[str] = None

class CheckOutRequest(BaseModel):
    notes: Optional[str] = None

class AttendanceResponse(BaseModel):
    id: int
    user_id: int
    user_name: Optional[str] = None
    date: datetime
    check_in: datetime
    check_out: Optional[datetime] = None
    status: str
    notes: Optional[str]
    
    class Config:
        from_attributes = True

@router.post("/check-in")
def check_in(
    data: CheckInRequest,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    existing = db.query(AttendanceModel).filter(
        AttendanceModel.user_id == current_user.id,
        AttendanceModel.date >= today_start
    ).first()
    
    if existing:
        raise HTTPException(status_code=400, detail="Already checked in today")
    
    now = datetime.utcnow()
    day_of_week = now.weekday()
    working_hours = db.query(WorkingHoursModel).filter(
        WorkingHoursModel.role == current_user.role,
        WorkingHoursModel.day_of_week == day_of_week,
        WorkingHoursModel.is_active == True
    ).first()
    
    status = "present"
    if working_hours:
        expected_start = datetime.strptime(working_hours.start_time, "%H:%M").time()
        if now.time() > expected_start:
            expected_dt = now.replace(hour=expected_start.hour, minute=expected_start.minute)
            if (now - expected_dt).total_seconds() > 900:
                status = "late"
    
    attendance = AttendanceModel(
        user_id=current_user.id,
        date=now,
        check_in=now,
        status=status,
        notes=data.notes
    )
    
    db.add(attendance)
    db.commit()
    db.refresh(attendance)
    return {"message": "Check-in recorded", "status": status, "time": now}

@router.post("/check-out")
def check_out(
    data: CheckOutRequest,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    attendance = db.query(AttendanceModel).filter(
        AttendanceModel.user_id == current_user.id,
        AttendanceModel.date >= today_start,
        AttendanceModel.check_out == None
    ).first()
    
    if not attendance:
        raise HTTPException(status_code=404, detail="No check-in found")
    
    now = datetime.utcnow()
    attendance.check_out = now
    if data.notes:
        attendance.notes = (attendance.notes or "") + " | Check-out: " + data.notes
    
    db.commit()
    return {"message": "Check-out recorded", "time": now}

@router.get("/my-attendance", response_model=List[AttendanceResponse])
def get_my_attendance(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    query = db.query(AttendanceModel).filter(AttendanceModel.user_id == current_user.id)
    
    if start_date:
        start_datetime = datetime.combine(start_date, datetime.min.time())
        query = query.filter(AttendanceModel.date >= start_datetime)
    if end_date:
        end_datetime = datetime.combine(end_date, datetime.max.time())
        query = query.filter(AttendanceModel.date <= end_datetime)
    
    attendances = query.order_by(AttendanceModel.date.desc()).all()
    
    result = []
    for a in attendances:
        result.append({
            "id": a.id,
            "user_id": a.user_id,
            "user_name": current_user.username,
            "date": a.date,
            "check_in": a.check_in,
            "check_out": a.check_out,
            "status": a.status,
            "notes": a.notes
        })
    return result
