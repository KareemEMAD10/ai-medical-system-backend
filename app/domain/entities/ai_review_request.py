from dataclasses import dataclass
from datetime import datetime
from typing import Optional
from enum import Enum

class AIReviewStatus(str, Enum):
    PENDING_DOCTOR = "pending_doctor"
    APPROVED = "approved"
    REJECTED = "rejected"
    COMPLETED = "completed"

@dataclass
class AIReviewRequest:
    id: int
    patient_id: int
    doctor_id: int
    medical_record_id: int
    request_reason: str
    status: AIReviewStatus
    ai_response: Optional[str] = None
    ai_analysis_details: Optional[str] = None
    created_at: datetime = None
    approved_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
