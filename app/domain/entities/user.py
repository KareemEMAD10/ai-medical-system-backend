from dataclasses import dataclass
from datetime import datetime
from typing import Optional

@dataclass
class User:
    id: int
    username: str
    email: str
    hashed_password: str
    role: str
    specialty: Optional[str] = None
    gender: Optional[str] = None
    facility_name: Optional[str] = None
    license_number: Optional[str] = None
    is_verified: bool = False
    created_at: datetime = None
    updated_at: datetime = None
