from sqlalchemy.orm import Session
from datetime import datetime
from app.infrastructure.models.user_model import UserModel
from app.core.security import hash_password, verify_password, create_access_token

class AuthService:
    def __init__(self, db: Session):
        self.db = db
    
    def register_user(self, user_data: dict) -> UserModel:
        existing_user = self.db.query(UserModel).filter(
            (UserModel.email == user_data['email']) | 
            (UserModel.username == user_data['username'])
        ).first()
        
        if existing_user:
            raise ValueError("User already exists")
        
        new_user = UserModel(
            username=user_data['username'],
            email=user_data['email'],
            hashed_password=hash_password(user_data['password']),
            role=user_data['role'],
            specialty=user_data.get('specialty'),
            gender=user_data.get('gender'),
            facility_name=user_data.get('facility_name'),
            license_number=user_data.get('license_number'),
            is_verified=(user_data['role'] in ["patient", "doctor", "admin"])
        )
        
        self.db.add(new_user)
        self.db.commit()
        self.db.refresh(new_user)
        return new_user
    
    def login_user(self, email: str, password: str) -> dict:
        user = self.db.query(UserModel).filter(UserModel.email == email).first()
        
        if not user or not verify_password(password, user.hashed_password):
            raise ValueError("Invalid credentials")
        
        if user.role in ["pharmacist", "lab_tech", "radiology_tech"] and not user.is_verified:
            raise ValueError("Account pending verification")
        
        token = create_access_token(data={"sub": user.username, "role": user.role})
        
        return {
            "access_token": token,
            "token_type": "bearer",
            "role": user.role,
            "user_id": user.id
        }
    
    def get_user_by_id(self, user_id: int) -> UserModel:
        user = self.db.query(UserModel).filter(UserModel.id == user_id).first()
        if not user:
            raise ValueError("User not found")
        return user
