from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class ServicePriceCreate(BaseModel):
    role: str
    service_type: str
    base_price: float
    admin_commission_percent: float
    professional_commission_percent: float

class ServicePriceResponse(BaseModel):
    id: int
    role: str
    service_type: str
    base_price: float
    admin_commission_percent: float
    professional_commission_percent: float
    is_active: bool
    updated_at: datetime
    
    class Config:
        from_attributes = True

class PriceUpdate(BaseModel):
    base_price: Optional[float] = None
    admin_commission_percent: Optional[float] = None
    professional_commission_percent: Optional[float] = None
