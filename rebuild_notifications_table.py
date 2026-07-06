import sys
import os

# أضف مسار المشروع إلى sys.path
sys.path.insert(0, os.getcwd())

from sqlalchemy import create_engine, text
from app.core.config import settings
from app.infrastructure.models.notification_model import NotificationModel

def reset_table():
    print("بدء عملية إعادة تعيين جدول notifications...")
    try:
        engine = create_engine(settings.DATABASE_URL)
        with engine.connect() as conn:
            with conn.begin():
                # 1. حذف الجدول إذا كان موجوداً (مع CASCADE)
                print(f"جارٍ حذف الجدول {NotificationModel.__tablename__} (مع CASCADE)...")
                conn.execute(text(f"DROP TABLE IF EXISTS {NotificationModel.__tablename__} CASCADE"))
                print("تم الحذف بنجاح.")

                # 2. إعادة إنشاء الجدول
                print("جارٍ إعادة إنشاء الجدول...")
                NotificationModel.__table__.create(engine)
                print("تم إنشاء الجدول الجديد بنجاح.")

                print("\n✅ اكتملت العملية! جدول notifications الآن متطابق مع النموذج.")
    except Exception as e:
        print(f"\n❌ حدث خطأ: {e}")

if __name__ == "__main__":
    reset_table()
