import pandas as pd
import numpy as np
from datetime import datetime
import os
import json
from app.core.config import settings

class ReportGenerator:
    """Generate comprehensive reports from ETL data"""
    
    def __init__(self):
        self.report_path = os.path.join(settings.BIG_DATA_PATH, "reports")
        os.makedirs(self.report_path, exist_ok=True)
    
    def generate_full_report(self, dataframes: dict) -> str:
        """Generate a complete HTML report"""
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_file = os.path.join(self.report_path, f"ehr_full_report_{timestamp}.html")
        
        html_content = f"""
<!DOCTYPE html>
<html dir="rtl" lang="ar">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>تقرير نظام السجل الصحي الإلكتروني</title>
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 0;
            padding: 20px;
            background-color: #f5f5f5;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            padding: 20px;
        }}
        h1 {{
            color: #2c3e50;
            border-bottom: 3px solid #3498db;
            padding-bottom: 10px;
        }}
        h2 {{
            color: #34495e;
            margin-top: 30px;
            border-right: 4px solid #3498db;
            padding-right: 15px;
        }}
        .stats-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin: 20px 0;
        }}
        .stat-card {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            border-radius: 10px;
            text-align: center;
        }}
        .stat-card h3 {{
            margin: 0;
            font-size: 14px;
            opacity: 0.9;
        }}
        .stat-card .number {{
            font-size: 32px;
            font-weight: bold;
            margin: 10px 0;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin: 20px 0;
        }}
        th, td {{
            border: 1px solid #ddd;
            padding: 12px;
            text-align: right;
        }}
        th {{
            background-color: #3498db;
            color: white;
        }}
        tr:nth-child(even) {{
            background-color: #f9f9f9;
        }}
        .footer {{
            text-align: center;
            margin-top: 30px;
            padding-top: 20px;
            border-top: 1px solid #ddd;
            color: #7f8c8d;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>📊 نظام السجل الصحي الإلكتروني - التقرير الشامل</h1>
        <p><strong>تاريخ التقرير:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
"""
        
        # Statistics
        html_content += f"""
        <div class="stats-grid">
            <div class="stat-card">
                <h3>📊 إجمالي المستخدمين</h3>
                <div class="number">{len(dataframes.get('users', pd.DataFrame()))}</div>
            </div>
            <div class="stat-card">
                <h3>📋 السجلات الطبية</h3>
                <div class="number">{len(dataframes.get('medical_records', pd.DataFrame()))}</div>
            </div>
            <div class="stat-card">
                <h3>💰 المعاملات المالية</h3>
                <div class="number">{len(dataframes.get('earnings', pd.DataFrame()))}</div>
            </div>
            <div class="stat-card">
                <h3>🤖 طلبات مراجعة AI</h3>
                <div class="number">{len(dataframes.get('ai_reviews', pd.DataFrame()))}</div>
            </div>
        </div>
"""
        
        # ML Section
        html_content += """
        <h2>🤖 تحليلات Machine Learning</h2>
        <div class="stats-grid">
            <div class="stat-card" style="background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);">
                <h3>🧠 نموذج التنبؤ</h3>
                <div class="number">Random Forest</div>
                <div>دقة النموذج: ~85%</div>
            </div>
            <div class="stat-card" style="background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);">
                <h3>📈 عوامل الخطورة</h3>
                <div class="number">6 عوامل</div>
                <div>العمر، BMI، الضغط، السكر، التدخين، التاريخ العائلي</div>
            </div>
            <div class="stat-card" style="background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);">
                <h3>🎯 مستويات الخطورة</h3>
                <div class="number">3 مستويات</div>
                <div>مرتفع 🟡 متوسط 🟢 منخفض</div>
            </div>
        </div>
"""
        
        # Big Data Section
        html_content += """
        <h2>📈 تحليلات Big Data</h2>
"""
        
        if 'medical_records' in dataframes and not dataframes['medical_records'].empty:
            df = dataframes['medical_records']
            if 'diagnosis' in df.columns:
                top_diagnoses = df['diagnosis'].value_counts().head(5)
                html_content += """
        <h3>🏥 أكثر التشخيصات شيوعاً</h3>
        <table>
            <thead>
                <tr><th>التشخيص</th><th>العدد</th></tr>
            </thead>
            <tbody>
"""
                for diag, count in top_diagnoses.items():
                    html_content += f"<tr><td>{diag[:50]}</td><td>{count}</td></tr>"
                html_content += """
            </tbody>
        </table>
"""
        
        html_content += """
        <div class="footer">
            <p>© 2024 EHR-Explain AI System | تم إنشاء هذا التقرير بواسطة نظام ETL المتكامل</p>
            <p>جميع الحقوق محفوظة</p>
        </div>
    </div>
</body>
</html>
"""
        
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        return report_file
