from datetime import datetime, timedelta, timezone
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from app.core.config import settings
from app.infrastructure.database.session import get_db
from app.infrastructure.models.user_model import UserModel

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict, expires_delta: timedelta = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt

def decode_access_token(token: str):
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        return payload
    except JWTError:
        return None

async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
):
    payload = decode_access_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )
    user = db.query(UserModel).filter(
        UserModel.username == payload.get("sub")
    ).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user

def check_admin(user: UserModel = Depends(get_current_user)):
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return user

def check_doctor(user: UserModel = Depends(get_current_user)):
    if user.role != "doctor":
        raise HTTPException(status_code=403, detail="Doctor access required")
    return user

def check_patient(user: UserModel = Depends(get_current_user)):
    if user.role != "patient":
        raise HTTPException(status_code=403, detail="Patient access required")
    return user

def check_pharmacist(user: UserModel = Depends(get_current_user)):
    if user.role != "pharmacist":
        raise HTTPException(status_code=403, detail="Pharmacist access required")
    return user

def check_lab_tech(user: UserModel = Depends(get_current_user)):
    if user.role != "lab_tech":
        raise HTTPException(status_code=403, detail="Lab technician access required")
    return user

def check_radiology_tech(user: UserModel = Depends(get_current_user)):
    if user.role != "radiology_tech":
        raise HTTPException(status_code=403, detail="Radiology technician access required")
    return user

# ====== الإضافة الجديدة ======
def check_finance_manager(user: UserModel = Depends(get_current_user)):
    if user.role != "finance_manager":
        raise HTTPException(status_code=403, detail="Financial manager access required")
    return user