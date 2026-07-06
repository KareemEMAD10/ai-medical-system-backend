from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import Optional
from app.core.security import get_current_user
from app.infrastructure.ai.gemini_client import GeminiClient

router = APIRouter(prefix="/ai", tags=["AI"])

# ========== Schemas ==========
class ComplaintAnalysis(BaseModel):
    complaint: str

class RadiologyAnalysis(BaseModel):
    scan_id: int
    scan_type: str
    body_part: str
    description: Optional[str] = None
    result: Optional[str] = None

class RadiologyAnalysisResponse(BaseModel):
    analysis: str
    success: bool = True

class LabAnalysis(BaseModel):
    test_type: str
    test_name: str
    description: Optional[str] = None
    result: Optional[str] = None

class LabAnalysisResponse(BaseModel):
    analysis: str
    success: bool = True


# ========== Endpoints ==========
@router.post("/analyze-complaint")
def analyze_complaint(
    data: ComplaintAnalysis,
    current_user = Depends(get_current_user)
):
    gemini = GeminiClient()
    instruction = f"""
    حلل شكوى المريض التالية وقدم:
    1. التشخيص المحتمل (1-2 سطر)
    2. الفحوصات الموصى بها
    3. نصيحة عاجلة
    الشكوى: {data.complaint}
    """
    response = gemini.get_response(data.complaint, instruction)
    return {"analysis": response}


@router.post("/analyze-radiology", response_model=RadiologyAnalysisResponse)
def analyze_radiology(
    data: RadiologyAnalysis,
    current_user = Depends(get_current_user)
):
    """
    تحليل نتائج الأشعة باستخدام الذكاء الاصطناعي (Gemini)
    """
    gemini = GeminiClient()
    
    if data.result:
        instruction = f"""
        أنت طبيب أشعة خبير. قم بتحليل تقرير الأشعة التالي:

        نوع الأشعة: {data.scan_type}
        جزء الجسم: {data.body_part}
        {f'وصف الحالة: {data.description}' if data.description else ''}
        
        تقرير الأشعة:
        {data.result}

        المطلوب منك:
        1. تلخيص النتائج الرئيسية بشكل واضح ومبسط للمريض
        2. تحديد أي شذوذ أو مشاكل ملحوظة
        3. تقديم توصيات طبية واضحة
        4. تحديد مدى إلحاح الحالة (عادي / يستدعي مراجعة / عاجل)

        اكتب الرد باللغة العربية.
        """
        response = gemini.get_response(data.result, instruction)
        
    else:
        instruction = f"""
        أنت طبيب أشعة خبير. قدم معلومات عامة عن الأشعة التالية:

        نوع الأشعة: {data.scan_type}
        جزء الجسم: {data.body_part}
        {f'وصف الحالة: {data.description}' if data.description else ''}

        المطلوب منك:
        1. شرح بسيط عن هذا النوع من الأشعة
        2. ماذا يمكن أن يكشف هذا الفحص في جزء {data.body_part}
        3. نصائح للمريض قبل وبعد الفحص
        4. متى يحتاج المريض لاستشارة الطبيب بعد الفحص

        اكتب الرد باللغة العربية.
        """
        response = gemini.get_response(
            f"أريد معلومات عن {data.scan_type} لـ {data.body_part}",
            instruction
        )
    
    return RadiologyAnalysisResponse(analysis=response, success=True)


@router.post("/analyze-lab", response_model=LabAnalysisResponse)
def analyze_lab(
    data: LabAnalysis,
    current_user = Depends(get_current_user)
):
    """
    تحليل نتائج التحاليل الطبية باستخدام الذكاء الاصطناعي (Gemini)
    """
    gemini = GeminiClient()
    
    if data.result:
        instruction = f"""
        أنت طبيب تحاليل طبية خبير. قم بتحليل نتيجة التحليل التالية:

        نوع التحليل: {data.test_type}
        اسم التحليل: {data.test_name}
        {f'وصف الحالة: {data.description}' if data.description else ''}
        
        نتيجة التحليل:
        {data.result}

        المطلوب منك:
        1. تلخيص النتائج الرئيسية بشكل واضح ومبسط للمريض
        2. تحديد إذا كانت النتائج طبيعية أم غير طبيعية
        3. تقديم توصيات طبية واضحة بناءً على النتائج
        4. تحديد مدى إلحاح الحالة (عادي / يستدعي مراجعة / عاجل)

        اكتب الرد باللغة العربية.
        """
        response = gemini.get_response(data.result, instruction)
        
    else:
        instruction = f"""
        أنت طبيب تحاليل طبية خبير. قدم معلومات عامة عن التحليل التالي:

        نوع التحليل: {data.test_type}
        اسم التحليل: {data.test_name}
        {f'وصف الحالة: {data.description}' if data.description else ''}

        المطلوب منك:
        1. شرح بسيط عن هذا النوع من التحليل
        2. ماذا يكشف هذا التحليل
        3. النطاقات الطبيعية المتوقعة
        4. نصائح للمريض قبل إجراء التحليل

        اكتب الرد باللغة العربية.
        """
        response = gemini.get_response(
            f"أريد معلومات عن تحليل {data.test_name}",
            instruction
        )
    
    return LabAnalysisResponse(analysis=response, success=True)