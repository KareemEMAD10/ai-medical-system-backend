from sqlalchemy.orm import Session
from typing import Optional, Dict, Any
from app.infrastructure.models.user_model import UserModel

class UserRepository:
    def __init__(self, db: Session):
        self.db = db
    
    def get_by_id(self, user_id: int) -> Optional[UserModel]:
        return self.db.query(UserModel).filter(UserModel.id == user_id).first()
    
    def get_by_email(self, email: str) -> Optional[UserModel]:
        return self.db.query(UserModel).filter(UserModel.email == email).first()
    
    def get_by_username(self, username: str) -> Optional[UserModel]:
        return self.db.query(UserModel).filter(UserModel.username == username).first()
    
    def create(self, user_data: Dict[str, Any]) -> UserModel:
        user = UserModel(**user_data)
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user
    
    def update(self, user_id: int, update_data: Dict[str, Any]) -> Optional[UserModel]:
        user = self.get_by_id(user_id)
        if user:
            for key, value in update_data.items():
                setattr(user, key, value)
            self.db.commit()
            self.db.refresh(user)
        return user
    
    def get_all_doctors(self) -> list:
        return self.db.query(UserModel).filter(UserModel.role == "doctor").all()
    
    def get_all_patients(self) -> list:
        return self.db.query(UserModel).filter(UserModel.role == "patient").all()
    
    def get_pending_verifications(self) -> list:
        return self.db.query(UserModel).filter(
            UserModel.role.in_(["pharmacist", "lab_tech", "radiology_tech"]),
            UserModel.is_verified == False
        ).all()
