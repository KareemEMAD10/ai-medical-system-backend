from sqlalchemy.orm import Session
from datetime import datetime
from app.infrastructure.models.ai_models import AIReviewRequestModel
from app.infrastructure.models.medical_record_model import MedicalRecordModel
from app.infrastructure.ai.gemini_client import GeminiClient

class AIReviewService:
    def __init__(self, db: Session):
        self.db = db
        self.gemini_client = GeminiClient()
    
    def create_review_request(self, patient_id: int, medical_record_id: int, reason: str) -> AIReviewRequestModel:
        record = self.db.query(MedicalRecordModel).filter(
            MedicalRecordModel.id == medical_record_id,
            MedicalRecordModel.patient_id == patient_id
        ).first()
        
        if not record:
            raise ValueError("Medical record not found")
        
        existing = self.db.query(AIReviewRequestModel).filter(
            AIReviewRequestModel.source_type == "medical_record",
            AIReviewRequestModel.source_id == medical_record_id,
            AIReviewRequestModel.status.in_(["pending_doctor", "approved"])
        ).first()
        
        if existing:
            raise ValueError("AI review already requested")
        
        review_request = AIReviewRequestModel(
            patient_id=patient_id,
            doctor_id=record.doctor_id,
            source_type="medical_record",
            source_id=medical_record_id,
            request_reason=reason,
            status="pending_doctor"
        )
        
        self.db.add(review_request)
        self.db.commit()
        self.db.refresh(review_request)
        return review_request
    
    def approve_review(self, review_id: int, doctor_id: int, approve: bool) -> AIReviewRequestModel:
        review = self.db.query(AIReviewRequestModel).filter(
            AIReviewRequestModel.id == review_id,
            AIReviewRequestModel.doctor_id == doctor_id
        ).first()
        
        if not review:
            raise ValueError("Review request not found")
        
        if not approve:
            review.status = "rejected"
            self.db.commit()
            return review
        
        review.status = "approved"
        review.approved_at = datetime.utcnow()
        self.db.commit()
        
        record = self.db.query(MedicalRecordModel).filter(
            MedicalRecordModel.id == review.source_id
        ).first()
        
        instruction = f"""Analyze this medical diagnosis:
        Diagnosis: {record.diagnosis}
        Symptoms: {record.symptoms}
        Treatment: {record.treatment_plan}
        
        Provide detailed analysis including:
        1. Diagnosis accuracy
        2. Improvement suggestions
        3. Additional patient information
        """
        
        ai_response = self.gemini_client.get_response(record.diagnosis, instruction)
        
        review.ai_response = ai_response
        review.status = "completed"
        review.completed_at = datetime.utcnow()
        self.db.commit()
        
        return review
