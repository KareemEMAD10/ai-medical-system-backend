import numpy as np
import joblib
import os
from typing import Dict, Any, List
from app.core.config import settings

class ChronicDiseasePredictor:
    def __init__(self):
        self.model_path = os.path.join(settings.ML_MODELS_PATH, "chronic_disease_model.pkl")
        self.scaler_path = os.path.join(settings.ML_MODELS_PATH, "scaler.pkl")
        self.model = None
        self.scaler = None
        self._load_or_create()
    
    def _load_or_create(self):
        if os.path.exists(self.model_path):
            self.model = joblib.load(self.model_path)
            self.scaler = joblib.load(self.scaler_path)
        else:
            self._create_demo_model()
    
    def _create_demo_model(self):
        from sklearn.ensemble import RandomForestClassifier
        from sklearn.preprocessing import StandardScaler
        
        np.random.seed(42)
        n_samples = 2000
        
        age = np.random.normal(50, 15, n_samples)
        bmi = np.random.normal(27, 5, n_samples)
        sbp = np.random.normal(120, 15, n_samples)
        fasting_glucose = np.random.normal(95, 20, n_samples)
        smoking = np.random.choice([0, 1], n_samples, p=[0.7, 0.3])
        family_history = np.random.choice([0, 1], n_samples, p=[0.6, 0.4])
        
        X = np.column_stack([age, bmi, sbp, fasting_glucose, smoking, family_history])
        
        risk_score = (age - 30) / 70 * 0.3 + (bmi - 18) / 25 * 0.2 + (sbp - 90) / 80 * 0.2 + (fasting_glucose - 70) / 150 * 0.2 + smoking * 0.1 + family_history * 0.1
        y = (risk_score + np.random.normal(0, 0.1, n_samples)) > 0.5
        y = y.astype(int)
        
        self.scaler = StandardScaler()
        X_scaled = self.scaler.fit_transform(X)
        
        self.model = RandomForestClassifier(n_estimators=100, random_state=42)
        self.model.fit(X_scaled, y)
        
        os.makedirs(settings.ML_MODELS_PATH, exist_ok=True)
        joblib.dump(self.model, self.model_path)
        joblib.dump(self.scaler, self.scaler_path)
    
    def predict_risk(self, patient_data: Dict[str, Any]) -> Dict[str, Any]:
        features = np.array([[
            patient_data.get('age', 50),
            patient_data.get('bmi', 25),
            patient_data.get('blood_pressure_systolic', 120),
            patient_data.get('fasting_glucose', 95),
            patient_data.get('smoking', 0),
            patient_data.get('family_history', 0)
        ]])
        
        features_scaled = self.scaler.transform(features)
        prediction = self.model.predict(features_scaled)[0]
        probability = self.model.predict_proba(features_scaled)[0][1]
        
        return {
            'has_risk': bool(prediction),
            'risk_probability': float(probability),
            'risk_level': 'high' if probability > 0.7 else 'medium' if probability > 0.3 else 'low',
            'recommendations': self._get_recommendations(probability)
        }
    
    def _get_recommendations(self, probability: float) -> List[str]:
        recommendations = []
        if probability > 0.7:
            recommendations.extend(["مراجعة طبيب فورية", "فحص شامل", "تغيير نمط الحياة"])
        elif probability > 0.3:
            recommendations.extend(["متابعة دورية", "فحوصات وقائية", "تحسين النظام الغذائي"])
        else:
            recommendations.extend(["نمط حياة صحي", "فحص سنوي"])
        return recommendations
