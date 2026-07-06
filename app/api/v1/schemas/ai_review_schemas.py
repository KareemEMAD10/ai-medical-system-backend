from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class AIReviewRequestCreate(BaseModel):
    source_type: str
    source_id: int
    request_reason: str

class AIReviewRequestResponse(BaseModel):
    id: int
    patient_id: int
    patient_name: Optional[str]
    doctor_id: int
    doctor_name: Optional[str]
    source_type: str
    source_id: int
    request_reason: str
    status: str
    ai_response: Optional[str]
    created_at: datetime
    approved_at: Optional[datetime]
    completed_at: Optional[datetime]
    
    class Config:
        from_attributes = True

class AIReviewApprove(BaseModel):
    approve: bool
    doctor_notes: Optional[str] = None
