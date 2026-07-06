from dataclasses import dataclass
from datetime import datetime
from typing import Optional, List
from enum import Enum

class AccountType(str, Enum):
    PHARMACY = "pharmacy"
    LAB = "lab"
    RADIOLOGY = "radiology"
    DOCTOR = "doctor"

class TransactionType(str, Enum):
    CREDIT = "credit"
    DEBIT = "debit"

class TransactionStatus(str, Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    REFUNDED = "refunded"

@dataclass
class FinancialTransaction:
    id: int
    account_type: AccountType
    user_id: int
    transaction_type: TransactionType
    amount: float
    description: str
    patient_id: Optional[int]
    reference_id: Optional[int]
    status: TransactionStatus = TransactionStatus.PENDING
    payment_method: Optional[str] = None
    created_at: datetime = None

@dataclass
class DoctorEarning:
    id: int
    doctor_id: int
    consultation_id: int
    base_amount: float
    commission_amount: float
    net_amount: float
    is_paid: bool = False
    paid_at: Optional[datetime] = None
