from sqlalchemy import create_engine, text
import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost/ehr_db")

engine = create_engine(DATABASE_URL)

with engine.connect() as conn:
    # إضافة العمود patient_name
    try:
        conn.execute(text("ALTER TABLE complaints ADD COLUMN patient_name VARCHAR(200)"))
        conn.commit()
        print("✅ تم إضافة العمود patient_name بنجاح")
    except Exception as e:
        if 'duplicate column' in str(e).lower():
            print("⚠️ العمود patient_name موجود بالفعل")
        else:
            print(f"❌ خطأ: {e}")
    
    # تحديث البيانات الموجودة
    try:
        conn.execute(text("""
            UPDATE complaints 
            SET patient_name = (
                SELECT username FROM users WHERE users.id = complaints.patient_id
            )
            WHERE patient_name IS NULL
        """))
        conn.commit()
        print("✅ تم تحديث البيانات الموجودة")
    except Exception as e:
        print(f"⚠️ خطأ في التحديث: {e}")

engine.dispose()
