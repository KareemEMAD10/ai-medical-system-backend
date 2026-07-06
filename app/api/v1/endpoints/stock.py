from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from app.core.security import check_pharmacist, check_finance_manager, get_current_user
from app.infrastructure.database.session import get_db
from app.infrastructure.models.user_model import UserModel
from app.infrastructure.models.stock_model import StockItemModel, StockRequestModel

router = APIRouter(prefix="/stock", tags=["Stock Management"])

@router.get("/items")
def get_stock_items(
    category: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """جلب جميع أصناف المخزون"""
    query = db.query(StockItemModel)
    if category:
        query = query.filter(StockItemModel.category == category)
    
    items = query.order_by(StockItemModel.name).all()
    
    return [{
        "id": item.id,
        "name": item.name,
        "category": item.category,
        "quantity": item.quantity,
        "unit": item.unit,
        "price_per_unit": item.price_per_unit,
        "min_quantity": item.min_quantity,
        "description": item.description,
        "created_at": item.created_at,
        "updated_at": item.updated_at
    } for item in items]

@router.post("/items")
def create_stock_item(
    item_data: dict,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_finance_manager)
):
    """إضافة صنف جديد للمخزون (للمسؤول المالي فقط)"""
    # التحقق من عدم وجود صنف بنفس الاسم
    existing = db.query(StockItemModel).filter(
        StockItemModel.name == item_data.get("name")
    ).first()
    
    if existing:
        raise HTTPException(status_code=400, detail="صنف بنفس الاسم موجود بالفعل")
    
    new_item = StockItemModel(
        name=item_data.get("name"),
        category=item_data.get("category"),
        quantity=item_data.get("quantity", 0),
        unit=item_data.get("unit", "قطعة"),
        price_per_unit=item_data.get("price_per_unit", 0),
        min_quantity=item_data.get("min_quantity", 5),
        description=item_data.get("description")
    )
    db.add(new_item)
    db.commit()
    db.refresh(new_item)
    
    return {
        "message": "تم إضافة الصنف بنجاح",
        "id": new_item.id,
        "name": new_item.name,
        "category": new_item.category,
        "quantity": new_item.quantity,
        "unit": new_item.unit,
        "price_per_unit": new_item.price_per_unit,
        "min_quantity": new_item.min_quantity,
        "description": new_item.description
    }

@router.put("/items/{item_id}")
def update_stock_item(
    item_id: int,
    item_data: dict,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_finance_manager)
):
    """تحديث صنف في المخزون (للمسؤول المالي فقط)"""
    item = db.query(StockItemModel).filter(StockItemModel.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="الصنف غير موجود")
    
    if "name" in item_data:
        item.name = item_data["name"]
    if "category" in item_data:
        item.category = item_data["category"]
    if "quantity" in item_data:
        item.quantity = item_data["quantity"]
    if "unit" in item_data:
        item.unit = item_data["unit"]
    if "price_per_unit" in item_data:
        item.price_per_unit = item_data["price_per_unit"]
    if "min_quantity" in item_data:
        item.min_quantity = item_data["min_quantity"]
    if "description" in item_data:
        item.description = item_data["description"]
    
    item.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(item)
    
    return {
        "message": "تم تحديث الصنف بنجاح",
        "id": item.id,
        "name": item.name,
        "category": item.category,
        "quantity": item.quantity,
        "unit": item.unit,
        "price_per_unit": item.price_per_unit,
        "min_quantity": item.min_quantity,
        "description": item.description
    }

@router.delete("/items/{item_id}")
def delete_stock_item(
    item_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_finance_manager)
):
    """حذف صنف من المخزون (للمسؤول المالي فقط)"""
    item = db.query(StockItemModel).filter(StockItemModel.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="الصنف غير موجود")
    
    # التحقق من وجود طلبات معلقة لهذا الصنف
    pending_requests = db.query(StockRequestModel).filter(
        StockRequestModel.stock_item_id == item_id,
        StockRequestModel.status == "pending"
    ).first()
    
    if pending_requests:
        raise HTTPException(status_code=400, detail="لا يمكن حذف الصنف لوجود طلبات معلقة")
    
    db.delete(item)
    db.commit()
    
    return {"message": f"تم حذف الصنف {item.name} بنجاح"}

@router.post("/requests")
def request_stock(
    request_data: dict,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_pharmacist)
):
    """تقديم طلب مخزون (للصيدلي فقط)"""
    item = db.query(StockItemModel).filter(StockItemModel.id == request_data.get("item_id")).first()
    if not item:
        raise HTTPException(status_code=404, detail="الصنف غير موجود")
    
    # التحقق من عدم وجود طلب معلق لنفس الصنف
    existing_request = db.query(StockRequestModel).filter(
        StockRequestModel.pharmacy_id == current_user.id,
        StockRequestModel.stock_item_id == request_data.get("item_id"),
        StockRequestModel.status == "pending"
    ).first()
    
    if existing_request:
        raise HTTPException(status_code=400, detail="يوجد طلب معلق لهذا الصنف بالفعل")
    
    new_request = StockRequestModel(
        pharmacy_id=current_user.id,
        stock_item_id=request_data.get("item_id"),
        requested_quantity=request_data.get("quantity", 1),
        notes=request_data.get("notes")
    )
    db.add(new_request)
    db.commit()
    db.refresh(new_request)
    
    return {
        "message": "تم إرسال الطلب بنجاح",
        "request_id": new_request.id,
        "status": new_request.status,
        "item_name": item.name,
        "requested_quantity": new_request.requested_quantity
    }

@router.get("/requests/my")
def get_my_requests(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_pharmacist)
):
    """جلب طلبات المخزون الخاصة بالصيدلي"""
    requests = db.query(StockRequestModel).filter(
        StockRequestModel.pharmacy_id == current_user.id
    ).order_by(StockRequestModel.requested_at.desc()).all()
    
    result = []
    for req in requests:
        item = db.query(StockItemModel).filter(StockItemModel.id == req.stock_item_id).first()
        result.append({
            "id": req.id,
            "pharmacy_id": req.pharmacy_id,
            "item_id": req.stock_item_id,
            "item_name": item.name if item else None,
            "requested_quantity": req.requested_quantity,
            "status": req.status,
            "notes": req.notes,
            "requested_at": req.requested_at,
            "processed_at": req.processed_at,
            "delivered_at": req.delivered_at
        })
    return result

@router.get("/requests/all")
def get_all_requests(
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_finance_manager)
):
    """جلب جميع طلبات المخزون (للمسؤول المالي فقط)"""
    query = db.query(StockRequestModel)
    if status:
        query = query.filter(StockRequestModel.status == status)
    
    requests = query.order_by(StockRequestModel.requested_at.desc()).all()
    
    result = []
    for req in requests:
        pharmacy = db.query(UserModel).filter(UserModel.id == req.pharmacy_id).first()
        item = db.query(StockItemModel).filter(StockItemModel.id == req.stock_item_id).first()
        result.append({
            "id": req.id,
            "pharmacy_id": req.pharmacy_id,
            "pharmacy_name": pharmacy.username if pharmacy else None,
            "item_id": req.stock_item_id,
            "item_name": item.name if item else None,
            "requested_quantity": req.requested_quantity,
            "status": req.status,
            "notes": req.notes,
            "requested_at": req.requested_at,
            "processed_at": req.processed_at,
            "delivered_at": req.delivered_at
        })
    return result

@router.put("/requests/{request_id}/status")
def update_request_status(
    request_id: int,
    status_data: dict,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_finance_manager)
):
    """تحديث حالة طلب المخزون (للمسؤول المالي فقط)"""
    stock_request = db.query(StockRequestModel).filter(StockRequestModel.id == request_id).first()
    if not stock_request:
        raise HTTPException(status_code=404, detail="طلب المخزون غير موجود")
    
    new_status = status_data.get("status")
    if new_status not in ["approved", "rejected", "delivered"]:
        raise HTTPException(status_code=400, detail="حالة غير صالحة")
    
    if stock_request.status == "pending" and new_status in ["approved", "rejected"]:
        stock_request.status = new_status
        stock_request.finance_manager_id = current_user.id
        stock_request.processed_at = datetime.utcnow()
    elif stock_request.status == "approved" and new_status == "delivered":
        stock_request.status = new_status
        stock_request.delivered_at = datetime.utcnow()
        
        # تحديث كمية المخزون عند التوصيل
        item = db.query(StockItemModel).filter(StockItemModel.id == stock_request.stock_item_id).first()
        if item:
            item.quantity += stock_request.requested_quantity
            item.updated_at = datetime.utcnow()
    else:
        raise HTTPException(status_code=400, detail="لا يمكن تغيير الحالة بهذا الشكل")
    
    db.commit()
    db.refresh(stock_request)
    
    return {
        "message": f"تم تحديث حالة الطلب إلى {new_status}",
        "request_id": request_id,
        "status": stock_request.status
    }

@router.get("/low-stock")
def get_low_stock_items(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """جلب الأصناف التي وصلت للحد الأدنى"""
    items = db.query(StockItemModel).filter(
        StockItemModel.quantity <= StockItemModel.min_quantity
    ).order_by(StockItemModel.quantity).all()
    
    return [{
        "id": item.id,
        "name": item.name,
        "category": item.category,
        "quantity": item.quantity,
        "min_quantity": item.min_quantity,
        "unit": item.unit,
        "price_per_unit": item.price_per_unit
    } for item in items]

@router.get("/categories")
def get_stock_categories(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """جلب جميع أقسام المخزون"""
    categories = db.query(StockItemModel.category).distinct().all()
    return [cat[0] for cat in categories if cat[0]]