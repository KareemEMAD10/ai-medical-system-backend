from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime

class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str
    role: str
    specialty: Optional[str] = None
    gender: Optional[str] = None
    facility_name: Optional[str] = None
    license_number: Optional[str] = None
    # ====== الحقول الجديدة ======
    national_id: Optional[str] = None
    phone: Optional[str] = None
    profile_picture: Optional[str] = None
    # ===========================

class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    role: str
    specialty: Optional[str] = None
    gender: Optional[str] = None
    facility_name: Optional[str] = None
    is_verified: bool = False
    # ====== الحقول الجديدة ======
    national_id: Optional[str] = None
    phone: Optional[str] = None
    profile_picture: Optional[str] = None
    # ===========================
    
    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str
    role: str
    user_id: int

class LoginRequest(BaseModel):
    email: str
    password: str