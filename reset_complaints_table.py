from sqlalchemy import create_engine, text
import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost/ehr_db")

engine = create_engine(DATABASE_URL)

with engine.connect() as conn:
    # حذف الجداول القديمة
    try:
        conn.execute(text("DROP TABLE IF EXISTS complaint_replies CASCADE"))
        conn.execute(text("DROP TABLE IF EXISTS complaints CASCADE"))
        conn.commit()
        print("✅ تم حذف الجداول القديمة")
    except Exception as e:
        print(f"⚠️ خطأ: {e}")
    
    # إعادة إنشاء الجداول
    try:
        conn.execute(text("""
            CREATE TABLE complaints (
                id SERIAL PRIMARY KEY,
                patient_id INTEGER NOT NULL REFERENCES users(id),
                patient_name VARCHAR(200),
                title VARCHAR(500) NOT NULL,
                content TEXT NOT NULL,
                status VARCHAR(50) DEFAULT 'pending',
                replied_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """))
        conn.execute(text("""
            CREATE TABLE complaint_replies (
                id SERIAL PRIMARY KEY,
                complaint_id INTEGER NOT NULL REFERENCES complaints(id) ON DELETE CASCADE,
                doctor_id INTEGER NOT NULL REFERENCES users(id),
                doctor_name VARCHAR(200) NOT NULL,
                message TEXT NOT NULL,
                action VARCHAR(100) NOT NULL,
                action_details TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """))
        conn.commit()
        print("✅ تم إعادة إنشاء الجداول بنجاح")
    except Exception as e:
        print(f"❌ خطأ: {e}")

engine.dispose()
