from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List

@dataclass
class VitalSigns:
    blood_pressure_systolic: Optional[int] = None
    blood_pressure_diastolic: Optional[int] = None
    heart_rate: Optional[int] = None
    temperature: Optional[float] = None
    respiratory_rate: Optional[int] = None
    oxygen_saturation: Optional[int] = None
    weight_kg: Optional[float] = None
    height_cm: Optional[float] = None
    
    @property
    def bmi(self) -> Optional[float]:
        if self.weight_kg and self.height_cm:
            return self.weight_kg / ((self.height_cm / 100) ** 2)
        return None

@dataclass
class MedicalRecord:
    id: int
    patient_id: int
    doctor_id: int
    chief_complaint: str
    symptoms: List[str]
    vital_signs: VitalSigns
    differential_diagnosis: List[str]
    diagnosis: str
    treatment_plan: str
    notes: Optional[str] = None
    is_chronic: bool = False
    is_approved: bool = False
    created_at: datetime = None
    updated_at: datetime = None

@dataclass
class ChronicDisease:
    id: int
    patient_id: int
    disease_name: str
    diagnosed_date: datetime
    is_active: bool = True
    notes: Optional[str] = None
