from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime
from app.core.security import check_admin
from app.infrastructure.database.session import get_db
from app.infrastructure.models.user_model import UserModel
from app.infrastructure.models.price_model import ServicePriceModel
from app.api.v1.schemas.price_schemas import ServicePriceCreate, ServicePriceResponse, PriceUpdate

router = APIRouter(prefix="/prices", tags=["Price Management"])

@router.post("/", response_model=ServicePriceResponse)
def create_price(
    price: ServicePriceCreate,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    existing = db.query(ServicePriceModel).filter(
        ServicePriceModel.role == price.role,
        ServicePriceModel.service_type == price.service_type
    ).first()
    
    if existing:
        raise HTTPException(status_code=400, detail="Price already exists for this service")
    
    new_price = ServicePriceModel(
        role=price.role,
        service_type=price.service_type,
        base_price=price.base_price,
        admin_commission_percent=price.admin_commission_percent,
        professional_commission_percent=price.professional_commission_percent,
        updated_by=current_user.id
    )
    db.add(new_price)
    db.commit()
    db.refresh(new_price)
    return new_price

@router.get("/", response_model=List[ServicePriceResponse])
def get_all_prices(db: Session = Depends(get_db)):
    prices = db.query(ServicePriceModel).filter(ServicePriceModel.is_active == True).all()
    return prices

@router.get("/{role}/{service_type}", response_model=ServicePriceResponse)
def get_price(role: str, service_type: str, db: Session = Depends(get_db)):
    price = db.query(ServicePriceModel).filter(
        ServicePriceModel.role == role,
        ServicePriceModel.service_type == service_type,
        ServicePriceModel.is_active == True
    ).first()
    if not price:
        raise HTTPException(status_code=404, detail="Price not found")
    return price

@router.put("/{price_id}", response_model=ServicePriceResponse)
def update_price(
    price_id: int,
    update_data: PriceUpdate,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    price = db.query(ServicePriceModel).filter(ServicePriceModel.id == price_id).first()
    if not price:
        raise HTTPException(status_code=404, detail="Price not found")
    
    if update_data.base_price is not None:
        price.base_price = update_data.base_price
    if update_data.admin_commission_percent is not None:
        price.admin_commission_percent = update_data.admin_commission_percent
    if update_data.professional_commission_percent is not None:
        price.professional_commission_percent = update_data.professional_commission_percent
    
    price.updated_by = current_user.id
    db.commit()
    db.refresh(price)
    return price

@router.delete("/{price_id}")
def delete_price(price_id: int, db: Session = Depends(get_db), current_user: UserModel = Depends(check_admin)):
    price = db.query(ServicePriceModel).filter(ServicePriceModel.id == price_id).first()
    if not price:
        raise HTTPException(status_code=404, detail="Price not found")
    
    price.is_active = False
    db.commit()
    return {"message": "Price deleted successfully"}
