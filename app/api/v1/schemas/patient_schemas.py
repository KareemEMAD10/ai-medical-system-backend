from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

class VitalSignsSchema(BaseModel):
    blood_pressure_systolic: Optional[int] = None
    blood_pressure_diastolic: Optional[int] = None
    heart_rate: Optional[int] = None
    temperature: Optional[float] = None
    respiratory_rate: Optional[int] = None
    oxygen_saturation: Optional[int] = None
    weight_kg: Optional[float] = None
    height_cm: Optional[float] = None

class MedicalRecordCreate(BaseModel):
    patient_id: int
    chief_complaint: str
    symptoms: List[str]
    vital_signs: VitalSignsSchema
    differential_diagnosis: List[str]
    diagnosis: str
    treatment_plan: str
    notes: Optional[str] = None
    is_chronic: bool = False

class MedicalRecordResponse(BaseModel):
    id: int
    patient_id: int
    patient_name: Optional[str] = None
    doctor_id: int
    doctor_name: Optional[str] = None
    chief_complaint: str
    symptoms: List[str]
    vital_signs: VitalSignsSchema
    differential_diagnosis: List[str]
    diagnosis: str
    treatment_plan: str
    notes: Optional[str]
    is_chronic: bool
    created_at: datetime
    
    class Config:
        from_attributes = True

class ChronicDiseaseResponse(BaseModel):
    id: int
    disease_name: str
    diagnosed_date: datetime
    is_active: bool
    notes: Optional[str]
    
    class Config:
        from_attributes = True
