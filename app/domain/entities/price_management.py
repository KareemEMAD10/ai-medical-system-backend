from dataclasses import dataclass
from datetime import datetime
from typing import Optional

@dataclass
class ServicePrice:
    id: int
    role: str
    service_type: str
    base_price: float
    admin_commission_percent: float
    professional_commission_percent: float
    is_active: bool = True
    updated_by: int = None
    updated_at: datetime = None

@dataclass
class ProfessionalEarning:
    id: int
    professional_id: int
    professional_role: str
    service_id: int
    patient_id: int
    amount: float
    commission_percent: float
    net_earning: float
    is_withdrawn: bool = False
    created_at: datetime = None
