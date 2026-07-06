import numpy as np
import os
from typing import List, Dict, Any
from datetime import datetime
from app.core.config import settings

class BigDataAnalyzer:
    def __init__(self):
        self.data_path = settings.BIG_DATA_PATH
    
    def analyze_disease_trends(self, disease_name: str, months: int = 12) -> Dict[str, Any]:
        dates = [datetime.now().replace(day=1) - __import__('pandas').DateOffset(months=i) for i in range(months)]
        cases = np.random.poisson(lam=50, size=months)
        
        return {
            'disease': disease_name,
            'period_months': months,
            'total_cases': int(cases.sum()),
            'monthly_average': float(cases.mean()),
            'trend': 'increasing' if cases[-3:].mean() > cases[:3].mean() else 'decreasing',
            'monthly_data': [{'month': d.strftime('%Y-%m'), 'cases': int(c)} for d, c in zip(reversed(dates), reversed(cases))]
        }
    
    def analyze_medication_effectiveness(self, medication_name: str) -> Dict[str, Any]:
        return {
            'medication': medication_name,
            'success_rate': float(np.random.uniform(70, 95)),
            'side_effects_rate': float(np.random.uniform(5, 20)),
            'average_improvement_days': int(np.random.uniform(3, 14)),
            'patient_satisfaction': float(np.random.uniform(3, 5))
        }
    
    def get_popular_diagnoses(self, limit: int = 10) -> List[Dict]:
        diagnoses = [
            "Hypertension", "Diabetes Type 2", "Upper Respiratory Infection",
            "Urinary Tract Infection", "Gastroenteritis", "Migraine",
            "Osteoarthritis", "Anxiety Disorder", "Asthma", "Allergic Rhinitis"
        ]
        return [{'diagnosis': d, 'count': int(np.random.uniform(50, 500))} for d in diagnoses[:limit]]
    
    def analyze_financial_trends(self, account_type: str) -> Dict[str, Any]:
        months = 6
        revenues = np.random.uniform(1000, 5000, months)
        
        return {
            'account_type': account_type,
            'total_revenue': float(revenues.sum()),
            'average_monthly': float(revenues.mean()),
            'growth_rate': float((revenues[-1] - revenues[0]) / revenues[0] * 100),
            'monthly_data': [{'month': i+1, 'amount': float(r)} for i, r in enumerate(revenues)]
        }
