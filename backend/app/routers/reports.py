from __future__ import annotations

import uuid
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse, PlainTextResponse, Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.finding import Finding
from app.models.report import Report
from app.models.scan import ScanRun
from app.schemas.report import ReportOut

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("", response_model=List[ReportOut])
def list_reports(db: Session = Depends(get_db)):
    return db.query(Report).order_by(Report.created_at.desc()).all()


@router.get("/{scan_id}", response_model=ReportOut)
def get_report(scan_id: str, db: Session = Depends(get_db)):
    report = db.query(Report).filter(Report.scan_id == uuid.UUID(scan_id)).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found for this scan")
    return report


@router.get("/{scan_id}/markdown", response_class=PlainTextResponse)
def get_report_markdown(scan_id: str, db: Session = Depends(get_db)):
    report = db.query(Report).filter(Report.scan_id == uuid.UUID(scan_id)).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return report.content_markdown or ""


@router.get("/{scan_id}/html", response_class=HTMLResponse)
def get_report_html(scan_id: str, db: Session = Depends(get_db)):
    report = db.query(Report).filter(Report.scan_id == uuid.UUID(scan_id)).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return report.content_html or "<p>No HTML report available.</p>"


@router.get("/{scan_id}/pdf")
def get_report_pdf(scan_id: str, db: Session = Depends(get_db)):
    """Generate and stream a PDF security report (free — uses fpdf2)."""
    try:
        scan_uuid = uuid.UUID(scan_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid scan ID")

    scan = db.query(ScanRun).filter(ScanRun.id == scan_uuid).first()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")

    findings = db.query(Finding).filter(Finding.scan_id == scan_uuid).all()

    try:
        from app.reports.pdf_generator import generate_pdf_report
        pdf_bytes = generate_pdf_report(scan, findings)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"PDF generation failed: {exc}")

    filename = f"ragguard-report-{scan_id[:8]}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
