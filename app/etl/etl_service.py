import pandas as pd
import numpy as np
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import Dict, List, Any
import os
from app.core.config import settings
from app.infrastructure.models.user_model import UserModel
from app.infrastructure.models.medical_record_model import MedicalRecordModel, ChronicDiseaseModel
from app.infrastructure.models.financial_model import EarningRecordModel, FinancialTransactionModel
from app.infrastructure.models.price_model import PrescriptionModel, LabRequestModel, RadiologyRequestModel
from app.infrastructure.models.ai_models import AIReviewRequestModel, AIExplanationModel

class ETLService:
    """Extract, Transform, Load service for Big Data analytics"""
    
    def __init__(self, db: Session):
        self.db = db
        self.export_path = os.path.join(settings.BIG_DATA_PATH, "exports")
        os.makedirs(self.export_path, exist_ok=True)
    
    def extract_all_data(self) -> Dict[str, pd.DataFrame]:
        """Extract all data from database"""
        print("📤 Extracting data from database...")
        
        # Users data
        users = self.db.query(UserModel).all()
        users_df = pd.DataFrame([{
            'id': u.id,
            'username': u.username,
            'email': u.email,
            'role': u.role,
            'specialty': u.specialty,
            'gender': u.gender,
            'facility_name': u.facility_name,
            'is_verified': u.is_verified,
            'is_active': u.is_active,
            'created_at': u.created_at,
            'updated_at': u.updated_at
        } for u in users]) if users else pd.DataFrame()
        
        # Medical records
        records = self.db.query(MedicalRecordModel).all()
        records_df = pd.DataFrame([{
            'id': r.id,
            'patient_id': r.patient_id,
            'doctor_id': r.doctor_id,
            'chief_complaint': r.chief_complaint,
            'symptoms': str(r.symptoms),
            'vital_signs': str(r.vital_signs),
            'differential_diagnosis': str(r.differential_diagnosis),
            'diagnosis': r.diagnosis,
            'treatment_plan': r.treatment_plan,
            'is_chronic': r.is_chronic,
            'created_at': r.created_at
        } for r in records]) if records else pd.DataFrame()
        
        # Chronic diseases
        chronic = self.db.query(ChronicDiseaseModel).all()
        chronic_df = pd.DataFrame([{
            'id': c.id,
            'patient_id': c.patient_id,
            'disease_name': c.disease_name,
            'diagnosed_date': c.diagnosed_date,
            'is_active': c.is_active,
            'notes': c.notes
        } for c in chronic]) if chronic else pd.DataFrame()
        
        # Earnings
        earnings = self.db.query(EarningRecordModel).all()
        earnings_df = pd.DataFrame([{
            'id': e.id,
            'professional_id': e.professional_id,
            'professional_role': e.professional_role,
            'service_type': e.service_type,
            'amount': e.amount,
            'net_earning': e.net_earning,
            'is_withdrawn': e.is_withdrawn,
            'created_at': e.created_at
        } for e in earnings]) if earnings else pd.DataFrame()
        
        # Prescriptions
        prescriptions = self.db.query(PrescriptionModel).all()
        prescriptions_df = pd.DataFrame([{
            'id': p.id,
            'patient_id': p.patient_id,
            'doctor_id': p.doctor_id,
            'pharmacist_id': p.pharmacist_id,
            'medications': p.medications,
            'status': p.status,
            'total_amount': p.total_amount,
            'created_at': p.created_at,
            'dispensed_at': p.dispensed_at
        } for p in prescriptions]) if prescriptions else pd.DataFrame()
        
        # Lab requests
        lab_requests = self.db.query(LabRequestModel).all()
        lab_df = pd.DataFrame([{
            'id': l.id,
            'patient_id': l.patient_id,
            'doctor_id': l.doctor_id,
            'test_type': l.test_type,
            'test_name': l.test_name,
            'status': l.status,
            'result': l.result,
            'total_amount': l.total_amount,
            'requested_at': l.requested_at,
            'completed_at': l.completed_at
        } for l in lab_requests]) if lab_requests else pd.DataFrame()
        
        # Radiology requests
        radiology = self.db.query(RadiologyRequestModel).all()
        radiology_df = pd.DataFrame([{
            'id': r.id,
            'patient_id': r.patient_id,
            'doctor_id': r.doctor_id,
            'scan_type': r.scan_type,
            'body_part': r.body_part,
            'status': r.status,
            'result': r.result,
            'total_amount': r.total_amount,
            'requested_at': r.requested_at,
            'completed_at': r.completed_at
        } for r in radiology]) if radiology else pd.DataFrame()
        
        # AI Reviews
        ai_reviews = self.db.query(AIReviewRequestModel).all()
        ai_df = pd.DataFrame([{
            'id': a.id,
            'patient_id': a.patient_id,
            'doctor_id': a.doctor_id,
            'request_reason': a.request_reason,
            'status': a.status,
            'created_at': a.created_at,
            'approved_at': a.approved_at,
            'completed_at': a.completed_at
        } for a in ai_reviews]) if ai_reviews else pd.DataFrame()
        
        print("✅ Data extraction complete!")
        
        return {
            'users': users_df,
            'medical_records': records_df,
            'chronic_diseases': chronic_df,
            'earnings': earnings_df,
            'prescriptions': prescriptions_df,
            'lab_requests': lab_df,
            'radiology_requests': radiology_df,
            'ai_reviews': ai_df
        }
    
    def transform_data(self, dataframes: Dict[str, pd.DataFrame]) -> Dict[str, pd.DataFrame]:
        """Transform and enrich data for analysis"""
        print("🔄 Transforming data...")
        
        if 'users' in dataframes and not dataframes['users'].empty:
            users_df = dataframes['users']
            if 'created_at' in users_df.columns:
                users_df['created_date'] = pd.to_datetime(users_df['created_at']).dt.date
            dataframes['users'] = users_df
        
        if 'medical_records' in dataframes and not dataframes['medical_records'].empty:
            records_df = dataframes['medical_records']
            if 'created_at' in records_df.columns:
                records_df['created_date'] = pd.to_datetime(records_df['created_at']).dt.date
            dataframes['medical_records'] = records_df
        
        if 'earnings' in dataframes and not dataframes['earnings'].empty:
            earnings_df = dataframes['earnings']
            if 'created_at' in earnings_df.columns:
                earnings_df['created_month'] = pd.to_datetime(earnings_df['created_at']).dt.to_period('M')
            dataframes['earnings'] = earnings_df
        
        print("✅ Data transformation complete!")
        return dataframes
    
    def load_to_csv(self, dataframes: Dict[str, pd.DataFrame]) -> Dict[str, str]:
        """Load dataframes to CSV files"""
        print("💾 Loading data to CSV files...")
        
        exported_files = {}
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        for name, df in dataframes.items():
            if not df.empty:
                filename = f"{name}_{timestamp}.csv"
                filepath = os.path.join(self.export_path, filename)
                df.to_csv(filepath, index=False, encoding='utf-8-sig')
                exported_files[name] = filepath
                print(f"  ✓ Exported {name}: {len(df)} rows → {filename}")
        
        print(f"✅ Data loaded to {self.export_path}")
        return exported_files
    
    def run_full_etl(self) -> Dict[str, str]:
        """Run complete ETL pipeline"""
        print("\n" + "="*50)
        print("🚀 Starting ETL Pipeline...")
        print("="*50 + "\n")
        
        data = self.extract_all_data()
        transformed_data = self.transform_data(data)
        exported_files = self.load_to_csv(transformed_data)
        
        print("\n" + "="*50)
        print("🎉 ETL Pipeline Complete!")
        print(f"📁 Files saved in: {self.export_path}")
        print("="*50 + "\n")
        
        return exported_files
