import sys
import os

# أضف مسار المشروع إلى sys.path
sys.path.insert(0, os.getcwd())

from app.infrastructure.database.session import engine
from app.infrastructure.database.base import Base
from app.infrastructure.models.medical_record_model import MedicalRecordModel

def reset_table():
    print("بدء عملية إعادة تعيين جدول medical_records...")
    try:
        # 1. حذف الجدول إذا كان موجوداً
        print(f"جارٍ حذف الجدول {MedicalRecordModel.__tablename__}...")
        MedicalRecordModel.__table__.drop(engine, checkfirst=True)
        print("تم الحذف بنجاح.")

        # 2. إعادة إنشاء الجدول
        print("جارٍ إعادة إنشاء الجدول...")
        MedicalRecordModel.__table__.create(engine, checkfirst=True)
        print("تم إنشاء الجدول الجديد بنجاح.")

        print("\n✅ اكتملت العملية! جدول medical_records الآن متطابق مع النموذج.")
    except Exception as e:
        print(f"\n❌ حدث خطأ: {e}")

if __name__ == "__main__":
    reset_table()
