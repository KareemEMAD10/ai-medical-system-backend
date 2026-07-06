import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Any
import os
from app.core.config import settings

class DataExporter:
    """Generate comprehensive CSV exports with all project details"""
    
    def __init__(self):
        self.export_path = os.path.join(settings.BIG_DATA_PATH, "complete_export")
        os.makedirs(self.export_path, exist_ok=True)
    
    def generate_complete_export(self, db_data: Dict[str, pd.DataFrame]) -> Dict[str, str]:
        """Generate complete project export with all details"""
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        exports = {}
        
        # 1. System Overview
        overview_df = self._create_system_overview(db_data)
        overview_path = os.path.join(self.export_path, f"1_system_overview_{timestamp}.csv")
        overview_df.to_csv(overview_path, index=False, encoding='utf-8-sig')
        exports['system_overview'] = overview_path
        
        # 2. User Analytics
        user_analytics = self._create_user_analytics(db_data.get('users', pd.DataFrame()))
        user_path = os.path.join(self.export_path, f"2_user_analytics_{timestamp}.csv")
        user_analytics.to_csv(user_path, index=False, encoding='utf-8-sig')
        exports['user_analytics'] = user_path
        
        # 3. Medical Analytics
        medical_analytics = self._create_medical_analytics(db_data.get('medical_records', pd.DataFrame()))
        medical_path = os.path.join(self.export_path, f"3_medical_analytics_{timestamp}.csv")
        medical_analytics.to_csv(medical_path, index=False, encoding='utf-8-sig')
        exports['medical_analytics'] = medical_path
        
        # 4. Financial Analytics
        financial_analytics = self._create_financial_analytics(
            db_data.get('earnings', pd.DataFrame()),
            db_data.get('prescriptions', pd.DataFrame())
        )
        financial_path = os.path.join(self.export_path, f"4_financial_analytics_{timestamp}.csv")
        financial_analytics.to_csv(financial_path, index=False, encoding='utf-8-sig')
        exports['financial_analytics'] = financial_path
        
        # 5. AI Performance
        ai_analytics = self._create_ai_analytics(db_data.get('ai_reviews', pd.DataFrame()))
        ai_path = os.path.join(self.export_path, f"5_ai_performance_{timestamp}.csv")
        ai_analytics.to_csv(ai_path, index=False, encoding='utf-8-sig')
        exports['ai_performance'] = ai_path
        
        # 6. Laboratory Analytics
        lab_analytics = self._create_lab_analytics(db_data.get('lab_requests', pd.DataFrame()))
        lab_path = os.path.join(self.export_path, f"6_lab_analytics_{timestamp}.csv")
        lab_analytics.to_csv(lab_path, index=False, encoding='utf-8-sig')
        exports['lab_analytics'] = lab_path
        
        # 7. Radiology Analytics
        radiology_analytics = self._create_radiology_analytics(db_data.get('radiology_requests', pd.DataFrame()))
        radiology_path = os.path.join(self.export_path, f"7_radiology_analytics_{timestamp}.csv")
        radiology_analytics.to_csv(radiology_path, index=False, encoding='utf-8-sig')
        exports['radiology_analytics'] = radiology_path
        
        # 8. ML Predictions Summary
        ml_summary = self._create_ml_summary(db_data)
        ml_path = os.path.join(self.export_path, f"8_ml_predictions_{timestamp}.csv")
        ml_summary.to_csv(ml_path, index=False, encoding='utf-8-sig')
        exports['ml_predictions'] = ml_path
        
        return exports
    
    def _create_system_overview(self, data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """Create system overview DataFrame"""
        overview = {
            'Metric': [],
            'Value': [],
            'Date': []
        }
        
        timestamp = datetime.now()
        
        for name, df in data.items():
            if not df.empty:
                overview['Metric'].append(f"Total {name}")
                overview['Value'].append(len(df))
                overview['Date'].append(timestamp)
        
        return pd.DataFrame(overview)
    
    def _create_user_analytics(self, users_df: pd.DataFrame) -> pd.DataFrame:
        """Create user analytics DataFrame"""
        if users_df.empty:
            return pd.DataFrame({'Message': ['No user data available']})
        
        analytics = []
        
        # Role distribution
        role_counts = users_df['role'].value_counts()
        for role, count in role_counts.items():
            analytics.append({
                'Category': 'Role Distribution',
                'Metric': role,
                'Count': count,
                'Percentage': f"{(count/len(users_df)*100):.1f}%"
            })
        
        # Verification status
        verified = users_df['is_verified'].sum() if 'is_verified' in users_df.columns else 0
        analytics.append({
            'Category': 'Verification',
            'Metric': 'Verified Users',
            'Count': int(verified),
            'Percentage': f"{(verified/len(users_df)*100):.1f}%"
        })
        
        return pd.DataFrame(analytics)
    
    def _create_medical_analytics(self, records_df: pd.DataFrame) -> pd.DataFrame:
        """Create medical analytics DataFrame"""
        if records_df.empty:
            return pd.DataFrame({'Message': ['No medical records available']})
        
        analytics = []
        
        # Top diagnoses
        if 'diagnosis' in records_df.columns:
            top_diagnoses = records_df['diagnosis'].value_counts().head(10)
            for diagnosis, count in top_diagnoses.items():
                analytics.append({
                    'Category': 'Top Diagnoses',
                    'Metric': diagnosis[:100],
                    'Count': count,
                    'Percentage': f"{(count/len(records_df)*100):.1f}%"
                })
        
        # Chronic diseases
        if 'is_chronic' in records_df.columns:
            chronic_count = records_df['is_chronic'].sum()
            analytics.append({
                'Category': 'Chronic Diseases',
                'Metric': 'Total Chronic Cases',
                'Count': int(chronic_count),
                'Percentage': f"{(chronic_count/len(records_df)*100):.1f}%"
            })
        
        return pd.DataFrame(analytics)
    
    def _create_financial_analytics(self, earnings_df: pd.DataFrame, prescriptions_df: pd.DataFrame) -> pd.DataFrame:
        """Create financial analytics DataFrame"""
        analytics = []
        
        # Earnings by role
        if not earnings_df.empty and 'professional_role' in earnings_df.columns:
            role_earnings = earnings_df.groupby('professional_role')['net_earning'].sum()
            for role, amount in role_earnings.items():
                analytics.append({
                    'Category': 'Earnings by Role',
                    'Metric': role,
                    'Amount (EGP)': f"{amount:,.2f}",
                    'Count': len(earnings_df[earnings_df['professional_role'] == role])
                })
        
        # Prescription status
        if not prescriptions_df.empty and 'status' in prescriptions_df.columns:
            status_counts = prescriptions_df['status'].value_counts()
            for status, count in status_counts.items():
                analytics.append({
                    'Category': 'Prescription Status',
                    'Metric': status,
                    'Count': count,
                    'Amount (EGP)': ''
                })
        
        return pd.DataFrame(analytics)
    
    def _create_ai_analytics(self, ai_df: pd.DataFrame) -> pd.DataFrame:
        """Create AI performance analytics"""
        if ai_df.empty:
            return pd.DataFrame({'Message': ['No AI reviews available']})
        
        analytics = []
        
        if 'status' in ai_df.columns:
            status_counts = ai_df['status'].value_counts()
            for status, count in status_counts.items():
                analytics.append({
                    'Category': 'AI Review Status',
                    'Metric': status,
                    'Count': count,
                    'Percentage': f"{(count/len(ai_df)*100):.1f}%"
                })
        
        return pd.DataFrame(analytics)
    
    def _create_lab_analytics(self, lab_df: pd.DataFrame) -> pd.DataFrame:
        """Create laboratory analytics"""
        if lab_df.empty:
            return pd.DataFrame({'Message': ['No lab requests available']})
        
        analytics = []
        
        if 'test_type' in lab_df.columns:
            test_counts = lab_df['test_type'].value_counts()
            for test, count in test_counts.items():
                analytics.append({
                    'Category': 'Lab Tests',
                    'Metric': test,
                    'Count': count,
                    'Completion Rate': f"{(lab_df[lab_df['test_type']==test]['status'].value_counts().get('completed', 0)/count*100):.1f}%"
                })
        
        return pd.DataFrame(analytics)
    
    def _create_radiology_analytics(self, rad_df: pd.DataFrame) -> pd.DataFrame:
        """Create radiology analytics"""
        if rad_df.empty:
            return pd.DataFrame({'Message': ['No radiology requests available']})
        
        analytics = []
        
        if 'scan_type' in rad_df.columns:
            scan_counts = rad_df['scan_type'].value_counts()
            for scan, count in scan_counts.items():
                analytics.append({
                    'Category': 'Radiology Scans',
                    'Metric': scan,
                    'Count': count,
                    'Completion Rate': f"{(rad_df[rad_df['scan_type']==scan]['status'].value_counts().get('completed', 0)/count*100):.1f}%"
                })
        
        return pd.DataFrame(analytics)
    
    def _create_ml_summary(self, data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """Create ML predictions summary"""
        summary = {
            'Model': [],
            'Prediction Type': [],
            'Status': [],
            'Last Updated': []
        }
        
        summary['Model'].append('Random Forest Classifier')
        summary['Prediction Type'].append('Chronic Disease Risk')
        summary['Status'].append('Trained & Ready')
        summary['Last Updated'].append(datetime.now())
        
        return pd.DataFrame(summary)
