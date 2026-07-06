import os
import PIL.Image
import json
import re
from typing import Any, List, Dict
from google import genai
from groq import Groq
from app.core.config import settings

class GeminiClient:
    def __init__(self):
        self.gemini_client = genai.Client(api_key=settings.GOOGLE_API_KEY)
        self.groq_client = Groq(api_key=settings.GROQ_API_KEY)
    
    def get_response(self, input_content: Any, instruction: str) -> str:
        try:
            if isinstance(input_content, list):
                full_contents = input_content + [instruction]
            else:
                full_contents = [str(input_content), instruction]
            
            response = self.gemini_client.models.generate_content(
                model="gemini-2.0-flash",
                contents=full_contents
            )
            return response.text
        except Exception as e:
            print(f"Gemini Error: {e}, switching to Groq")
            try:
                text_context = str(input_content)
                chat_completion = self.groq_client.chat.completions.create(
                    messages=[{"role": "user", "content": f"{text_context}\n\n{instruction}"}],
                    model="llama-3.3-70b-versatile",
                )
                return chat_completion.choices[0].message.content
            except Exception as groq_e:
                print(f"Groq Error: {groq_e}")
                return "عذراً، لا يمكن معالجة طلبك حالياً."
    
    def analyze_medical_image(self, image_path: str) -> Dict[str, Any]:
        try:
            img = PIL.Image.open(image_path)
            if img.width > 1200:
                img.thumbnail((1200, 1200))
            
            instruction = """حلل هذه الصورة الطبية وأجب بالتنسيق:
            {
                "result": "طبيعي/غير طبيعي",
                "analysis": "التحليل المفصل",
                "diagnoses": ["تشخيص1", "تشخيص2"],
                "recommendations": ["توصية1", "توصية2"]
            }"""
            
            response = self.get_response([img], instruction)
            try:
                return json.loads(re.search(r'\{.*\}', response, re.DOTALL).group())
            except:
                return {"result": "غير محدد", "analysis": response[:200], "diagnoses": [], "recommendations": []}
        except Exception as e:
            return {"result": "خطأ", "analysis": str(e), "diagnoses": [], "recommendations": []}
    
    def check_drug_interactions(self, medications: List[str]) -> List[Dict]:
        instruction = f"""قائمة الأدوية: {medications}
        حلل التداخلات الدوائية وأجب كـ JSON array:
        [{{"medications": ["دواء1","دواء2"], "interaction_level": "خطير/متوسط/بسيط", "description": "الوصف"}}]"""
        
        response = self.get_response(", ".join(medications), instruction)
        try:
            return json.loads(re.search(r'\[.*\]', response, re.DOTALL).group())
        except:
            return []
