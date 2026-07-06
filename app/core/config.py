import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    APP_NAME = "EHR-Explain AI System"
    APP_VERSION = "3.0"
    DEBUG = os.getenv("DEBUG", "False").lower() == "true"
    
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./ehr.db")
    
    SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-change-this")
    ALGORITHM = os.getenv("ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
    
    GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
    GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
    
    UPLOAD_DIR = "uploads"
    STATIC_DIR = "static"
    BIG_DATA_PATH = os.getenv("BIG_DATA_STORAGE_PATH", "./data")
    ML_MODELS_PATH = os.getenv("ML_MODELS_PATH", "./models")
    
    ALLOWED_ORIGINS = [
        "http://localhost:3000",
        "http://localhost:8000",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:8000",
    ]
    
    MAX_FILE_SIZE = 10 * 1024 * 1024
    ALLOWED_IMAGE_EXTENSIONS = ['.jpg', '.jpeg', '.png', '.webp']
    ALLOWED_FILE_EXTENSIONS = ['.pdf', '.jpg', '.jpeg', '.png', '.webp', '.doc', '.docx']
    
    DEFAULT_DOCTOR_CONSULTATION_PRICE = 100.0
    DEFAULT_PHARMACIST_COMMISSION_PERCENT = 10.0
    DEFAULT_LAB_TECH_COMMISSION_PERCENT = 15.0
    DEFAULT_RADIOLOGY_TECH_COMMISSION_PERCENT = 20.0
    ADMIN_PLATFORM_COMMISSION_PERCENT = 10.0

settings = Settings()

os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
os.makedirs(settings.STATIC_DIR, exist_ok=True)
os.makedirs(settings.BIG_DATA_PATH, exist_ok=True)
os.makedirs(settings.ML_MODELS_PATH, exist_ok=True)
