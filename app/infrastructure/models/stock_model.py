from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Float, Boolean, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from app.infrastructure.database.base import Base

class StockItemModel(Base):
    __tablename__ = "stock_items"
    __table_args__ = {'extend_existing': True}
    
    id = Column(Integer, primary_key=True)
    name = Column(String(200), nullable=False)
    category = Column(String(100), nullable=True)
    quantity = Column(Integer, default=0)
    unit = Column(String(20), default="قطعة")
    price_per_unit = Column(Float, default=0.0)
    min_quantity = Column(Integer, default=5)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # العلاقات
    requests = relationship("StockRequestModel", back_populates="item")


class StockRequestModel(Base):
    __tablename__ = "stock_requests"
    __table_args__ = {'extend_existing': True}
    
    id = Column(Integer, primary_key=True)
    pharmacy_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    stock_item_id = Column(Integer, ForeignKey("stock_items.id"), nullable=False)
    requested_quantity = Column(Integer, nullable=False)
    status = Column(String(50), default="pending")  # pending, approved, rejected, delivered
    finance_manager_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    notes = Column(Text, nullable=True)
    requested_at = Column(DateTime, default=datetime.utcnow)
    processed_at = Column(DateTime, nullable=True)
    delivered_at = Column(DateTime, nullable=True)
    
    # العلاقات
    pharmacy = relationship("UserModel", foreign_keys=[pharmacy_id], backref="stock_requests")
    finance_manager = relationship("UserModel", foreign_keys=[finance_manager_id])
    item = relationship("StockItemModel", back_populates="requests")