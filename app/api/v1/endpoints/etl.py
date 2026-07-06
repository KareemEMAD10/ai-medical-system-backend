from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import List
import os
import zipfile
from datetime import datetime
from app.core.security import check_admin
from app.infrastructure.database.session import get_db
from app.infrastructure.models.user_model import UserModel
from app.etl import ETLService, DataExporter, ReportGenerator

router = APIRouter(prefix="/etl", tags=["ETL & Big Data"])

@router.post("/export-all")
def export_all_data(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    """Export all system data to CSV files"""
    etl = ETLService(db)
    files = etl.run_full_etl()
    
    return {
        "message": "Export completed successfully",
        "files": files,
        "export_path": etl.export_path
    }

@router.post("/export-complete-csv")
def export_complete_csv(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    """Generate complete CSV export with all project details"""
    etl = ETLService(db)
    data = etl.extract_all_data()
    
    exporter = DataExporter()
    exports = exporter.generate_complete_export(data)
    
    return {
        "message": "Complete CSV export generated",
        "files": exports,
        "export_path": exporter.export_path
    }

@router.get("/download-csv/{filename}")
def download_csv(
    filename: str,
    current_user: UserModel = Depends(check_admin)
):
    """Download exported CSV file"""
    from app.core.config import settings
    export_dir = os.path.join(settings.BIG_DATA_PATH, "exports")
    complete_dir = os.path.join(settings.BIG_DATA_PATH, "complete_export")
    
    filepath = os.path.join(export_dir, filename)
    if not os.path.exists(filepath):
        filepath = os.path.join(complete_dir, filename)
    
    if not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="File not found")
    
    return FileResponse(
        filepath,
        media_type="text/csv",
        filename=filename
    )

@router.post("/generate-report")
def generate_report(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    """Generate HTML report with all analytics"""
    etl = ETLService(db)
    data = etl.extract_all_data()
    
    report_gen = ReportGenerator()
    report_file = report_gen.generate_full_report(data)
    
    return {
        "message": "Report generated successfully",
        "report_path": report_file
    }

@router.get("/download-report/{filename}")
def download_report(
    filename: str,
    current_user: UserModel = Depends(check_admin)
):
    """Download generated report"""
    from app.core.config import settings
    report_path = os.path.join(settings.BIG_DATA_PATH, "reports", filename)
    
    if not os.path.exists(report_path):
        raise HTTPException(status_code=404, detail="Report not found")
    
    return FileResponse(
        report_path,
        media_type="text/html",
        filename=filename
    )

@router.post("/export-all-zip")
def export_all_as_zip(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(check_admin)
):
    """Export all data and create a ZIP file"""
    from app.core.config import settings
    
    # First export all data
    etl = ETLService(db)
    etl.run_full_etl()
    
    # Create ZIP file
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    zip_filename = f"ehr_full_export_{timestamp}.zip"
    zip_path = os.path.join(settings.BIG_DATA_PATH, zip_filename)
    
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        # Add exports
        exports_dir = os.path.join(settings.BIG_DATA_PATH, "exports")
        if os.path.exists(exports_dir):
            for root, dirs, files in os.walk(exports_dir):
                for file in files:
                    filepath = os.path.join(root, file)
                    arcname = os.path.relpath(filepath, settings.BIG_DATA_PATH)
                    zipf.write(filepath, arcname)
        
        # Add complete export
        complete_dir = os.path.join(settings.BIG_DATA_PATH, "complete_export")
        if os.path.exists(complete_dir):
            for root, dirs, files in os.walk(complete_dir):
                for file in files:
                    filepath = os.path.join(root, file)
                    arcname = os.path.relpath(filepath, settings.BIG_DATA_PATH)
                    zipf.write(filepath, arcname)
        
        # Add reports
        reports_dir = os.path.join(settings.BIG_DATA_PATH, "reports")
        if os.path.exists(reports_dir):
            for root, dirs, files in os.walk(reports_dir):
                for file in files:
                    filepath = os.path.join(root, file)
                    arcname = os.path.relpath(filepath, settings.BIG_DATA_PATH)
                    zipf.write(filepath, arcname)
    
    return {
        "message": "ZIP export completed",
        "zip_file": zip_filename,
        "download_url": f"/api/v1/etl/download-zip/{zip_filename}"
    }

@router.get("/download-zip/{filename}")
def download_zip(
    filename: str,
    current_user: UserModel = Depends(check_admin)
):
    """Download ZIP export file"""
    from app.core.config import settings
    zip_path = os.path.join(settings.BIG_DATA_PATH, filename)
    
    if not os.path.exists(zip_path):
        raise HTTPException(status_code=404, detail="ZIP file not found")
    
    return FileResponse(
        zip_path,
        media_type="application/zip",
        filename=filename
    )
