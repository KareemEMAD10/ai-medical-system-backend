from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from datetime import datetime
import os
import uuid
from app.core.security import get_current_user, hash_password, verify_password
from app.infrastructure.database.session import get_db
from app.infrastructure.models.user_model import UserModel
from app.api.v1.schemas.auth_schemas import UserResponse

router = APIRouter(prefix="/users", tags=["Users"])

# ============================================================
# ========== الـ Endpoint الموجود ==========
# ============================================================

@router.get("/by-role/{role}")
def get_users_by_role(
    role: str,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    users = db.query(UserModel).filter(
        UserModel.role == role,
        UserModel.is_verified == True
    ).all()
    return [{"id": u.id, "username": u.username, "email": u.email, "specialty": getattr(u, 'specialty', None)} for u in users]


# ============================================================
# ========== جلب بيانات المستخدم الحالي ==========
# ============================================================

@router.get("/me", response_model=UserResponse)
def get_me(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """
    جلب بيانات المستخدم الحالي
    """
    return current_user


# ============================================================
# ========== تحديث الملف الشخصي ==========
# ============================================================

@router.put("/profile", response_model=UserResponse)
async def update_profile(
    username: str = Form(...),
    email: str = Form(...),
    gender: str = Form(None),
    specialty: str = Form(None),
    facility_name: str = Form(None),
    license_number: str = Form(None),
    national_id: str = Form(None),
    phone: str = Form(None),
    profile_picture: UploadFile = File(None),
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """
    تحديث الملف الشخصي للمستخدم
    """
    # ✅ التحقق من البريد الإلكتروني (فريد)
    if email != current_user.email:
        existing_email = db.query(UserModel).filter(
            UserModel.email == email,
            UserModel.id != current_user.id
        ).first()
        if existing_email:
            raise HTTPException(status_code=400, detail="البريد الإلكتروني مستخدم بالفعل")
    
    # ❌ إزالة التحقق من اسم المستخدم (مسموح بتكراره)
    # if username != current_user.username:
    #     existing_username = db.query(UserModel).filter(
    #         UserModel.username == username,
    #         UserModel.id != current_user.id
    #     ).first()
    #     if existing_username:
    #         raise HTTPException(status_code=400, detail="اسم المستخدم مستخدم بالفعل")
    
    # ✅ التحقق من الرقم القومي (فريد)
    if national_id:
        existing_national = db.query(UserModel).filter(
            UserModel.national_id == national_id,
            UserModel.id != current_user.id
        ).first()
        if existing_national:
            raise HTTPException(status_code=400, detail="الرقم القومي مستخدم بالفعل")
    
    # تحديث البيانات
    current_user.username = username
    current_user.email = email
    current_user.gender = gender
    current_user.specialty = specialty
    current_user.facility_name = facility_name
    current_user.license_number = license_number
    current_user.national_id = national_id
    current_user.phone = phone
    current_user.updated_at = datetime.utcnow()
    
    # ====== تحديث الصورة الشخصية ======
    if profile_picture:
        try:
            # إنشاء مجلد الصور
            os.makedirs("uploads/avatars", exist_ok=True)
            
            # قراءة محتوى الصورة
            contents = await profile_picture.read()
            
            # تحديد الامتداد
            ext = profile_picture.filename.split('.')[-1].lower()
            if ext not in ['jpg', 'jpeg', 'png', 'gif', 'webp']:
                raise HTTPException(status_code=400, detail="صيغة الصورة غير مدعومة")
            
            # إنشاء اسم فريد
            filename = f"{current_user.id}_{uuid.uuid4().hex[:8]}.{ext}"
            file_path = os.path.join("uploads", "avatars", filename)
            
            # حفظ الصورة
            with open(file_path, "wb") as f:
                f.write(contents)
            
            # حذف الصورة القديمة لو موجودة
            if current_user.profile_picture and current_user.profile_picture.startswith('/uploads/avatars/'):
                old_path = os.path.join("uploads", "avatars", os.path.basename(current_user.profile_picture))
                if os.path.exists(old_path):
                    try:
                        os.remove(old_path)
                    except Exception as e:
                        print(f"⚠️ Error deleting old profile picture: {e}")
            
            # تحديث مسار الصورة
            current_user.profile_picture = f"/uploads/avatars/{filename}"
            
        except HTTPException:
            raise
        except Exception as e:
            print(f"⚠️ Error saving profile picture: {e}")
            # نكمل بدون صورة
    
    db.commit()
    db.refresh(current_user)
    
    return current_user


# ============================================================
# ========== حذف الصورة الشخصية ==========
# ============================================================

@router.delete("/profile-picture")
def delete_profile_picture(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """
    حذف الصورة الشخصية للمستخدم
    """
    if not current_user.profile_picture:
        raise HTTPException(status_code=404, detail="لا توجد صورة شخصية للحذف")
    
    # حذف الملف من النظام
    if current_user.profile_picture.startswith('/uploads/avatars/'):
        old_path = os.path.join("uploads", "avatars", os.path.basename(current_user.profile_picture))
        if os.path.exists(old_path):
            try:
                os.remove(old_path)
            except Exception as e:
                print(f"⚠️ Error deleting old profile picture: {e}")
    
    # حذف المسار من قاعدة البيانات
    current_user.profile_picture = None
    current_user.updated_at = datetime.utcnow()
    db.commit()
    
    return {"message": "تم حذف الصورة الشخصية بنجاح"}


# ============================================================
# ========== تغيير كلمة المرور ==========
# ============================================================

@router.put("/change-password")
def change_password(
    data: dict,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """
    تغيير كلمة المرور
    """
    current_password = data.get('current_password')
    new_password = data.get('new_password')
    
    if not current_password or not new_password:
        raise HTTPException(status_code=400, detail="يجب إدخال كلمة المرور الحالية والجديدة")
    
    # التحقق من كلمة المرور الحالية
    if not verify_password(current_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="كلمة المرور الحالية غير صحيحة")
    
    # التحقق من طول كلمة المرور الجديدة
    if len(new_password) < 6:
        raise HTTPException(status_code=400, detail="كلمة المرور الجديدة يجب أن تكون 6 أحرف على الأقل")
    
    # تحديث كلمة المرور
    current_user.hashed_password = hash_password(new_password)
    current_user.updated_at = datetime.utcnow()
    db.commit()
    
    return {"message": "تم تغيير كلمة المرور بنجاح"}


# ============================================================
# ========== جلب جميع المستخدمين (للمسؤول) ==========
# ============================================================

@router.get("/all")
def get_all_users(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """
    جلب جميع المستخدمين (للمسؤول فقط)
    """
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="غير مصرح لك بهذه العملية")
    
    users = db.query(UserModel).order_by(UserModel.id).all()
    
    return [{
        "id": u.id,
        "username": u.username,
        "email": u.email,
        "role": u.role,
        "specialty": u.specialty,
        "facility_name": u.facility_name,
        "license_number": u.license_number,
        "national_id": u.national_id,
        "phone": u.phone,
        "profile_picture": u.profile_picture,
        "is_verified": u.is_verified,
        "is_active": u.is_active,
        "created_at": u.created_at
    } for u in users]


# ============================================================
# ========== جلب مستخدم معين (للمسؤول) ==========
# ============================================================

@router.get("/{user_id}")
def get_user_by_id(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """
    جلب بيانات مستخدم معين (للمسؤول فقط)
    """
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="غير مصرح لك بهذه العملية")
    
    user = db.query(UserModel).filter(UserModel.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="المستخدم غير موجود")
    
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "role": user.role,
        "specialty": user.specialty,
        "facility_name": user.facility_name,
        "license_number": user.license_number,
        "national_id": user.national_id,
        "phone": user.phone,
        "profile_picture": user.profile_picture,
        "is_verified": user.is_verified,
        "is_active": user.is_active,
        "created_at": user.created_at
    }


# ============================================================
# ========== تحديث حالة المستخدم (للمسؤول) ==========
# ============================================================

@router.put("/{user_id}/verify")
def verify_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """
    توثيق مستخدم (للمسؤول فقط)
    """
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="غير مصرح لك بهذه العملية")
    
    user = db.query(UserModel).filter(UserModel.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="المستخدم غير موجود")
    
    user.is_verified = True
    user.updated_at = datetime.utcnow()
    db.commit()
    
    return {"message": f"تم توثيق المستخدم {user.username} بنجاح"}


# ============================================================
# ========== حذف مستخدم (للمسؤول) ==========
# ============================================================

@router.delete("/{user_id}")
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """
    حذف مستخدم (للمسؤول فقط)
    """
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="غير مصرح لك بهذه العملية")
    
    user = db.query(UserModel).filter(UserModel.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="المستخدم غير موجود")
    
    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="لا يمكنك حذف حسابك بنفسك")
    
    # حذف الصورة الشخصية لو موجودة
    if user.profile_picture and user.profile_picture.startswith('/uploads/avatars/'):
        old_path = os.path.join("uploads", "avatars", os.path.basename(user.profile_picture))
        if os.path.exists(old_path):
            try:
                os.remove(old_path)
            except Exception as e:
                print(f"⚠️ Error deleting profile picture for user {user.id}: {e}")
    
    db.delete(user)
    db.commit()
    
    return {"message": f"تم حذف المستخدم {user.username} بنجاح"}