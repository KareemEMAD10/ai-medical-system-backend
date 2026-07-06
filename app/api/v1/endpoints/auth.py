from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import datetime
import os
import base64
import uuid
from app.core.security import hash_password, verify_password, create_access_token, get_current_user
from app.infrastructure.database.session import get_db
from app.infrastructure.models.user_model import UserModel
from app.api.v1.schemas.auth_schemas import UserCreate, UserResponse, Token

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/register", response_model=UserResponse)
def register(user: UserCreate, db: Session = Depends(get_db)):
    # ✅ التحقق من البريد الإلكتروني (فريد)
    if db.query(UserModel).filter(UserModel.email == user.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # ❌ إزالة التحقق من اسم المستخدم (مسموح بتكراره)
    # if db.query(UserModel).filter(UserModel.username == user.username).first():
    #     raise HTTPException(status_code=400, detail="Username already taken")
    
    # ✅ التحقق من الرقم القومي (فريد)
    if user.national_id:
        existing_national = db.query(UserModel).filter(
            UserModel.national_id == user.national_id
        ).first()
        if existing_national:
            raise HTTPException(status_code=400, detail="الرقم القومي مستخدم بالفعل")
    
    if user.role in ["pharmacist", "lab_tech", "radiology_tech"]:
        if not user.license_number:
            raise HTTPException(status_code=400, detail="License number required")
        if not user.facility_name:
            raise HTTPException(status_code=400, detail="Facility name required")
    
    # ====== حفظ الصورة الشخصية ======
    profile_picture_path = None
    if user.profile_picture:
        try:
            # التحقق من أن الصورة بصيغة Base64
            if user.profile_picture.startswith('data:image'):
                # استخراج الامتداد
                ext = user.profile_picture.split(';')[0].split('/')[1]
                # استخراج البيانات
                base64_data = user.profile_picture.split(',')[1]
                # فك التشفير
                image_data = base64.b64decode(base64_data)
                
                # إنشاء اسم فريد باستخدام timestamp بدلاً من username (عشان لو في تكرار)
                timestamp = int(datetime.utcnow().timestamp())
                filename = f"{uuid.uuid4().hex[:8]}_{timestamp}.{ext}"
                file_path = os.path.join("uploads", "avatars", filename)
                
                # إنشاء المجلد إذا لم يكن موجوداً
                os.makedirs("uploads/avatars", exist_ok=True)
                
                # حفظ الصورة
                with open(file_path, "wb") as f:
                    f.write(image_data)
                
                profile_picture_path = f"/uploads/avatars/{filename}"
        except Exception as e:
            print(f"⚠️ خطأ في حفظ الصورة: {e}")
            # نكمل بدون صورة
    # =================================
    
    new_user = UserModel(
        username=user.username,
        email=user.email,
        hashed_password=hash_password(user.password),
        role=user.role,
        specialty=user.specialty,
        gender=user.gender,
        facility_name=user.facility_name,
        license_number=user.license_number,
        # ====== الحقول الجديدة ======
        national_id=user.national_id,
        phone=user.phone,
        profile_picture=profile_picture_path,  # حفظ المسار
        # ===========================
        is_verified=(user.role in ["patient", "doctor", "admin", "finance_manager"])
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

@router.post("/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(UserModel).filter(UserModel.email == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    if user.role in ["pharmacist", "lab_tech", "radiology_tech"] and not user.is_verified:
        raise HTTPException(status_code=403, detail="Account pending verification")
    
    token = create_access_token(data={"sub": user.username, "role": user.role})
    return {"access_token": token, "token_type": "bearer", "role": user.role, "user_id": user.id}

@router.get("/me", response_model=UserResponse)
def get_me(current_user: UserModel = Depends(get_current_user)):
    return current_user