from sqlalchemy import create_engine, text
import os

os.chdir(os.path.dirname(os.path.abspath(__file__)))
with open('.env') as f:
    for line in f:
        if line.startswith('DATABASE_URL='):
            db_url = line.strip().split('=', 1)[1]
            break

engine = create_engine(db_url)

fixes = {
    'ai_explanations': [
        ('lab_result_id', 'INTEGER REFERENCES lab_requests(id)'),
        ('prescription_id', 'INTEGER REFERENCES prescriptions(id)'),
        ('radiology_result_id', 'INTEGER REFERENCES radiology_requests(id)'),
        ('technical_details', 'TEXT'),
    ],
    'medical_files': [
        ('file_name', 'VARCHAR(255) NOT NULL DEFAULT \'\''),
        ('file_size', 'INTEGER DEFAULT 0'),
        ('uploaded_by', 'INTEGER REFERENCES users(id)'),
        ('created_at', 'TIMESTAMP DEFAULT CURRENT_TIMESTAMP'),
        ('updated_at', 'TIMESTAMP DEFAULT CURRENT_TIMESTAMP'),
    ],
    'medications': [
        ('active_ingredient', 'VARCHAR(200)'),
        ('concentration', 'VARCHAR(50)'),
        ('manufacturer', 'VARCHAR(200)'),
        ('min_quantity', 'INTEGER DEFAULT 10'),
    ],
}

with engine.connect() as conn:
    for table, cols in fixes.items():
        for col, dtype in cols:
            conn.execute(text(f'ALTER TABLE {table} ADD COLUMN IF NOT EXISTS {col} {dtype}'))
    conn.commit()

print('Done - all columns added')
