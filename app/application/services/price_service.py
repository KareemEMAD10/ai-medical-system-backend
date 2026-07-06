from sqlalchemy.orm import Session
from app.infrastructure.models.price_model import ServicePriceModel

class PriceService:
    def __init__(self, db: Session):
        self.db = db
    
    def create_price(self, price_data: dict, admin_id: int) -> ServicePriceModel:
        existing = self.db.query(ServicePriceModel).filter(
            ServicePriceModel.role == price_data['role'],
            ServicePriceModel.service_type == price_data['service_type']
        ).first()
        
        if existing:
            raise ValueError("Price already exists for this service")
        
        new_price = ServicePriceModel(
            role=price_data['role'],
            service_type=price_data['service_type'],
            base_price=price_data['base_price'],
            admin_commission_percent=price_data['admin_commission_percent'],
            professional_commission_percent=price_data['professional_commission_percent'],
            updated_by=admin_id
        )
        
        self.db.add(new_price)
        self.db.commit()
        self.db.refresh(new_price)
        return new_price
    
    def get_price(self, role: str, service_type: str) -> ServicePriceModel:
        price = self.db.query(ServicePriceModel).filter(
            ServicePriceModel.role == role,
            ServicePriceModel.service_type == service_type,
            ServicePriceModel.is_active == True
        ).first()
        
        if not price:
            raise ValueError("Price not found")
        return price
    
    def update_price(self, price_id: int, update_data: dict, admin_id: int) -> ServicePriceModel:
        price = self.db.query(ServicePriceModel).filter(
            ServicePriceModel.id == price_id
        ).first()
        
        if not price:
            raise ValueError("Price not found")
        
        if 'base_price' in update_data:
            price.base_price = update_data['base_price']
        if 'admin_commission_percent' in update_data:
            price.admin_commission_percent = update_data['admin_commission_percent']
        if 'professional_commission_percent' in update_data:
            price.professional_commission_percent = update_data['professional_commission_percent']
        
        price.updated_by = admin_id
        self.db.commit()
        self.db.refresh(price)
        return price
