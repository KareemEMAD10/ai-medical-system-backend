from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any

class UserRepositoryInterface(ABC):
    @abstractmethod
    def get_by_id(self, user_id: int):
        pass
    
    @abstractmethod
    def get_by_email(self, email: str):
        pass
    
    @abstractmethod
    def get_by_username(self, username: str):
        pass
    
    @abstractmethod
    def create(self, user_data: Dict[str, Any]):
        pass
    
    @abstractmethod
    def update(self, user_id: int, update_data: Dict[str, Any]):
        pass

class MedicalRecordRepositoryInterface(ABC):
    @abstractmethod
    def get_by_patient(self, patient_id: int):
        pass
    
    @abstractmethod
    def get_by_doctor(self, doctor_id: int):
        pass
    
    @abstractmethod
    def create(self, record_data: Dict[str, Any]):
        pass
    
    @abstractmethod
    def update(self, record_id: int, update_data: Dict[str, Any]):
        pass

class FinancialRepositoryInterface(ABC):
    @abstractmethod
    def get_earnings_by_professional(self, professional_id: int):
        pass
    
    @abstractmethod
    def create_earning(self, earning_data: Dict[str, Any]):
        pass
    
    @abstractmethod
    def get_total_earnings(self, professional_id: int):
        pass
