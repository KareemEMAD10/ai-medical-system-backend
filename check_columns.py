"""
Compare SQLAlchemy model columns vs PostgreSQL database columns.
"""
import os
import sys
from sqlalchemy import create_engine, MetaData, inspect, text
from sqlalchemy.orm import Session

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    print("ERROR: DATABASE_URL not found in .env")
    sys.exit(1)

print(f"Connecting to: {DATABASE_URL.split('@')[1] if '@' in DATABASE_URL else DATABASE_URL}")

engine = create_engine(DATABASE_URL)

# Import all models
from app.infrastructure.models.user_model import UserModel
from app.infrastructure.models.medical_record_model import MedicalRecordModel, ChronicDiseaseModel, MedicalFileModel
from app.infrastructure.models.medical_record_model import MedicationStockModel, PrescriptionMedicationModel, PatientAllergyModel, LabTestModel, RadiologyScanModel
from app.infrastructure.models.financial_model import FinancialTransactionModel, EarningRecordModel
from app.infrastructure.models.price_model import ServicePriceModel, PrescriptionModel, LabRequestModel, RadiologyRequestModel
from app.infrastructure.models.ai_models import AIExplanationModel, AIReviewRequestModel, AIAnalysisLogModel
from app.infrastructure.models.complaint_model import ComplaintModel, ComplaintReplyModel
from app.infrastructure.models.pharmacy_models import PharmacyPrescriptionModel, PharmacyMedicationModel
from app.infrastructure.models.rating_model import DoctorRatingModel
from app.infrastructure.models.medication_model import MedicationModel
from app.infrastructure.models.appointment_model import AppointmentModel
from app.infrastructure.models.notification_model import NotificationModel
from app.infrastructure.models.attendance_model import AttendanceModel, WorkingHoursModel
from app.infrastructure.models.salary_model import SalaryModel, PayrollModel
from app.infrastructure.models.payment_model import PaymentModel
from app.infrastructure.models.service_request_model import ServiceRequestModel
from app.infrastructure.models.stock_model import StockItemModel, StockRequestModel

MODELS = [
    UserModel,
    MedicalRecordModel,
    ChronicDiseaseModel,
    MedicalFileModel,
    MedicationStockModel,
    PrescriptionMedicationModel,
    PatientAllergyModel,
    LabTestModel,
    RadiologyScanModel,
    FinancialTransactionModel,
    EarningRecordModel,
    ServicePriceModel,
    PrescriptionModel,
    LabRequestModel,
    RadiologyRequestModel,
    AIExplanationModel,
    AIReviewRequestModel,
    AIAnalysisLogModel,
    ComplaintModel,
    ComplaintReplyModel,
    PharmacyPrescriptionModel,
    PharmacyMedicationModel,
    DoctorRatingModel,
    MedicationModel,
    AppointmentModel,
    NotificationModel,
    AttendanceModel,
    WorkingHoursModel,
    SalaryModel,
    PayrollModel,
    PaymentModel,
    ServiceRequestModel,
    StockItemModel,
    StockRequestModel,
]

# Build expected columns from models
expected = {}
for model in MODELS:
    table_name = model.__tablename__
    cols = set()
    for col_name, col in model.__table__.columns.items():
        cols.add(col_name)
    expected[table_name] = cols
    print(f"  Model: {model.__name__:35s} -> table: {table_name:25s} ({len(cols)} columns)")

print(f"\nTotal models: {len(MODELS)}")
print("=" * 80)

# Query actual database columns
actual = {}
inspector = inspect(engine)
all_db_tables = inspector.get_table_names()

print(f"\nDatabase tables found ({len(all_db_tables)}):")
for t in all_db_tables:
    cols = set()
    for col in inspector.get_columns(t):
        cols.add(col['name'])
    actual[t] = cols
    print(f"  table: {t:30s} ({len(cols)} columns)")

print("=" * 80)

# Compare
print("\n\n=== MISSING COLUMNS (in model but NOT in database) ===\n")
any_missing = False
for table_name in sorted(expected.keys()):
    model_cols = expected[table_name]
    db_cols = actual.get(table_name, set())
    
    missing = model_cols - db_cols
    if missing:
        any_missing = True
        print(f"\n  [{table_name}] ({len(missing)} missing):")
        for col in sorted(missing):
            print(f"    - {col}")

if not any_missing:
    print("  (none)")

print("\n\n=== EXTRA COLUMNS (in database but NOT in model) ===\n")
any_extra = False
for table_name in sorted(expected.keys()):
    model_cols = expected[table_name]
    db_cols = actual.get(table_name, set())
    
    extra = db_cols - model_cols
    if extra:
        any_extra = True
        print(f"\n  [{table_name}] ({len(extra)} extra):")
        for col in sorted(extra):
            print(f"    + {col}")

if not any_extra:
    print("  (none)")

# Check for tables in DB that have no model
print("\n\n=== TABLES IN DB WITH NO MODEL ===\n")
model_tables = set(expected.keys())
db_only_tables = set(actual.keys()) - model_tables
if db_only_tables:
    for t in sorted(db_only_tables):
        print(f"  ? {t}")
else:
    print("  (none - all DB tables have corresponding models)")

print("\n\n=== TABLES IN MODEL WITH NO DB TABLE ===\n")
model_only_tables = set(expected.keys()) - set(actual.keys())
if model_only_tables:
    for t in sorted(model_only_tables):
        print(f"  ! {t}")
else:
    print("  (none - all model tables exist in DB)")

engine.dispose()
