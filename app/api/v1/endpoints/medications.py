from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.core.security import get_current_user, check_admin
from app.infrastructure.database.session import get_db
from app.infrastructure.models.medication_model import MedicationModel
from pydantic import BaseModel

router = APIRouter(prefix="/medications", tags=["Medications"])

class MedicationCreate(BaseModel):
    name: str
    category: str
    sub_category: str = None
    price: float
    quantity: int
    unit: str = "قرص"
    description: str = ""
    requires_prescription: bool = True

class MedicationUpdate(BaseModel):
    name: str = None
    category: str = None
    sub_category: str = None
    price: float = None
    quantity: int = None
    unit: str = None
    description: str = None

@router.get("/")
def get_all_medications(
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    medications = db.query(MedicationModel).all()
    return [{"id": m.id, "name": m.name, "category": m.category, "sub_category": m.sub_category, "price": m.price, "quantity": m.quantity, "unit": m.unit, "requires_prescription": m.requires_prescription} for m in medications]

@router.get("/by-category/{category}")
def get_medications_by_category(
    category: str,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    medications = db.query(MedicationModel).filter(MedicationModel.category == category).all()
    return [{"id": m.id, "name": m.name, "price": m.price, "quantity": m.quantity, "unit": m.unit} for m in medications]

@router.get("/categories")
def get_categories(
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    categories = db.query(MedicationModel.category).distinct().all()
    return [cat[0] for cat in categories if cat[0]]

@router.post("/")
def create_medication(
    data: MedicationCreate,
    db: Session = Depends(get_db),
    current_user = Depends(check_admin)
):
    medication = MedicationModel(**data.dict())
    db.add(medication)
    db.commit()
    db.refresh(medication)
    return {"message": "Medication added", "id": medication.id}

@router.put("/{medication_id}")
def update_medication(
    medication_id: int,
    data: MedicationUpdate,
    db: Session = Depends(get_db),
    current_user = Depends(check_admin)
):
    medication = db.query(MedicationModel).filter(MedicationModel.id == medication_id).first()
    if not medication:
        raise HTTPException(status_code=404, detail="Medication not found")
    
    for key, value in data.dict(exclude_unset=True).items():
        setattr(medication, key, value)
    
    db.commit()
    return {"message": "Medication updated"}

@router.delete("/{medication_id}")
def delete_medication(
    medication_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(check_admin)
):
    medication = db.query(MedicationModel).filter(MedicationModel.id == medication_id).first()
    if not medication:
        raise HTTPException(status_code=404, detail="Medication not found")
    
    db.delete(medication)
    db.commit()
    return {"message": "Medication deleted"}
