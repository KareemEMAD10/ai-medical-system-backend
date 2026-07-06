import os
import shutil
from datetime import datetime
from fastapi import UploadFile
from app.core.config import settings

class FileStorage:
    @staticmethod
    async def save_file(file: UploadFile, user_id: int, folder: str = "general") -> str:
        timestamp = datetime.utcnow().timestamp()
        safe_filename = f"{user_id}_{timestamp}_{file.filename.replace(' ', '_')}"
        subfolder = os.path.join(settings.UPLOAD_DIR, folder)
        os.makedirs(subfolder, exist_ok=True)
        
        file_path = os.path.join(subfolder, safe_filename)
        
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        return file_path
    
    @staticmethod
    def delete_file(file_path: str) -> bool:
        if os.path.exists(file_path):
            os.remove(file_path)
            return True
        return False
    
    @staticmethod
    def get_file_size(file_path: str) -> int:
        return os.path.getsize(file_path) if os.path.exists(file_path) else 0
