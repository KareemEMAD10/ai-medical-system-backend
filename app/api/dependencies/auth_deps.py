from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from jose import JWTError, jwt
from app.core.config import settings
from app.infrastructure.database.session import get_db
from app.infrastructure.models.user_model import UserModel

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login", auto_error=False)

async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
):
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated"
        )
    
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        username = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=401, detail="Invalid token")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    user = db.query(UserModel).filter(UserModel.username == username).first()
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    
    return user

async def get_current_active_user(
    current_user: UserModel = Depends(get_current_user),
):
    if not current_user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user

def check_admin(current_user: UserModel = Depends(get_current_user)):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return current_user

def check_doctor(current_user: UserModel = Depends(get_current_user)):
    if current_user.role != "doctor":
        raise HTTPException(status_code=403, detail="Doctor access required")
    return current_user

def check_patient(current_user: UserModel = Depends(get_current_user)):
    if current_user.role != "patient":
        raise HTTPException(status_code=403, detail="Patient access required")
    return current_user

def check_pharmacist(current_user: UserModel = Depends(get_current_user)):
    if current_user.role != "pharmacist":
        raise HTTPException(status_code=403, detail="Pharmacist access required")
    return current_user

def check_lab_tech(current_user: UserModel = Depends(get_current_user)):
    if current_user.role != "lab_tech":
        raise HTTPException(status_code=403, detail="Lab technician access required")
    return current_user

def check_radiology_tech(current_user: UserModel = Depends(get_current_user)):
    if current_user.role != "radiology_tech":
        raise HTTPException(status_code=403, detail="Radiology technician access required")
    return current_user
