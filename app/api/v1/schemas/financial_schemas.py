from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from enum import Enum

class AccountType(str, Enum):
    PHARMACY = "pharmacy"
    LAB = "lab"
    RADIOLOGY = "radiology"
    DOCTOR = "doctor"

class TransactionResponse(BaseModel):
    id: int
    account_type: str
    user_id: int
    transaction_type: str
    amount: float
    description: str
    status: str
    created_at: datetime
    
    class Config:
        from_attributes = True

class EarningResponse(BaseModel):
    id: int
    professional_id: int
    professional_role: str
    service_type: str
    amount: float
    net_earning: float
    is_withdrawn: bool
    created_at: datetime
    
    class Config:
        from_attributes = True
