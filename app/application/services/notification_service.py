from sqlalchemy.orm import Session
from datetime import datetime
from app.infrastructure.models.notification_model import NotificationModel

class NotificationService:
    def __init__(self, db: Session):
        self.db = db
    
    def send_notification(self, user_id: int, title: str, message: str, notification_type: str = "info") -> NotificationModel:
        """إرسال إشعار لمستخدم معين"""
        notification = NotificationModel(
            user_id=user_id,
            title=title,
            message=message,
            type=notification_type,
            is_read=False,
            created_at=datetime.utcnow()
        )
        self.db.add(notification)
        self.db.commit()
        self.db.refresh(notification)
        return notification
    
    def send_notification_to_patient(self, patient_id: int, title: str, message: str, notification_type: str = "info"):
        """إرسال إشعار للمريض"""
        return self.send_notification(patient_id, title, message, notification_type)
    
    def send_notification_to_doctor(self, doctor_id: int, title: str, message: str, notification_type: str = "info"):
        """إرسال إشعار للدكتور"""
        return self.send_notification(doctor_id, title, message, notification_type)
    
    def send_notification_to_pharmacist(self, pharmacist_id: int, title: str, message: str, notification_type: str = "info"):
        """إرسال إشعار للصيدلي"""
        return self.send_notification(pharmacist_id, title, message, notification_type)
    
    def send_notification_to_lab_tech(self, lab_tech_id: int, title: str, message: str, notification_type: str = "info"):
        """إرسال إشعار لفني التحاليل"""
        return self.send_notification(lab_tech_id, title, message, notification_type)
