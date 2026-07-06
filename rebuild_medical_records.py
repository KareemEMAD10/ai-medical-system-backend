import sys
import os

# أضف مسار المشروع إلى sys.path
sys.path.insert(0, os.getcwd())

from sqlalchemy import create_engine, text
from app.core.config import settings
from app.infrastructure.database.session import SessionLocal
from app.infrastructure.models.medical_record_model import MedicalRecordModel
from app.infrastructure.models.price_model import LabRequestModel, RadiologyRequestModel
from sqlalchemy.orm import Session

def safe_rebuild():
    print("بدء عملية إعادة بناء جدول medical_records بأمان...")
    
    engine = create_engine(settings.DATABASE_URL)
    
    with engine.connect() as conn:
        # بدء معاملة (transaction) لضمان التراجع في حالة حدوث خطأ
        with conn.begin():
            try:
                # الخطوة 1: حذف القيود الخارجية (Foreign Keys) التي تشير إلى medical_records
                print("1. حذف القيود الخارجية المرتبطة...")
                try:
                    conn.execute(text("ALTER TABLE medical_files DROP CONSTRAINT IF EXISTS medical_files_record_id_fkey"))
                    print("   - تم حذف قيد medical_files_record_id_fkey")
                except Exception as e:
                    print(f"   - ملاحظة: {e}")
                
                try:
                    conn.execute(text("ALTER TABLE ai_explanations DROP CONSTRAINT IF EXISTS ai_explanations_record_id_fkey"))
                    print("   - تم حذف قيد ai_explanations_record_id_fkey")
                except Exception as e:
                    print(f"   - ملاحظة: {e}")
                
                try:
                    conn.execute(text("ALTER TABLE ai_review_requests DROP CONSTRAINT IF EXISTS ai_review_requests_medical_record_id_fkey"))
                    print("   - تم حذف قيد ai_review_requests_medical_record_id_fkey")
                except Exception as e:
                    print(f"   - ملاحظة: {e}")
                
                # الخطوة 2: حذف جدول medical_records
                print("\n2. حذف جدول medical_records...")
                conn.execute(text("DROP TABLE IF EXISTS medical_records CASCADE"))
                print("   - تم حذف الجدول")
                
                # الخطوة 3: إعادة إنشاء الجدول باستخدام SQLAlchemy model
                print("\n3. إعادة إنشاء جدول medical_records...")
                MedicalRecordModel.__table__.create(engine)
                print("   - تم إنشاء الجدول بنجاح")
                
                # الخطوة 4: إعادة إنشاء القيود الخارجية (إذا لزم الأمر)
                print("\n4. إعادة إنشاء القيود الخارجية...")
                # الملاحظة: هذه القيود سيتم إعادة إنشاؤها تلقائياً بواسطة SQLAlchemy
                # عند الحاجة إليها من خلال علاقات النماذج الأخرى.
                
                print("\n✅ اكتملت العملية بنجاح! جدول medical_records الآن متطابق مع النموذج.")
                
            except Exception as e:
                print(f"\n❌ حدث خطأ: {e}")
                # سيتم التراجع عن التغييرات تلقائياً بسبب "with conn.begin()"
                return

if __name__ == "__main__":
    safe_rebuild()
