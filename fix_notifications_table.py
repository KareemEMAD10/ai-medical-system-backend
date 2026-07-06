import sys
import os

# أضف مسار المشروع إلى sys.path
sys.path.insert(0, os.getcwd())

from sqlalchemy import create_engine, text
from app.core.config import settings

def fix_table():
    print("بدء عملية إصلاح جدول notifications...")
    try:
        engine = create_engine(settings.DATABASE_URL)
        with engine.connect() as conn:
            with conn.begin():
                # التحقق من وجود الأعمدة وإضافتها إذا لم تكن موجودة
                columns_to_add = [
                    ("title", "VARCHAR(200) NOT NULL DEFAULT ''"),
                    ("message", "TEXT NOT NULL DEFAULT ''"),
                    ("type", "VARCHAR(50) DEFAULT 'info'"),
                    ("is_read", "BOOLEAN DEFAULT FALSE"),
                    ("read_at", "TIMESTAMP WITHOUT TIME ZONE")
                ]
                
                for col_name, col_def in columns_to_add:
                    try:
                        print(f"جارٍ إضافة العمود {col_name}...")
                        conn.execute(text(f"ALTER TABLE notifications ADD COLUMN IF NOT EXISTS {col_name} {col_def}"))
                        print(f"  ✅ تم إضافة العمود {col_name}")
                    except Exception as e:
                        print(f"  ⚠️ {col_name}: {e}")
                
                print("\n✅ اكتملت العملية! جدول notifications الآن متوافق مع النموذج.")
    except Exception as e:
        print(f"\n❌ حدث خطأ: {e}")

if __name__ == "__main__":
    fix_table()
