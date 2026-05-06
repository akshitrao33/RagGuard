from __future__ import annotations

import threading
import uuid
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import SessionLocal, get_db
from app.models.scan import ScanRun
from app.schemas.scan import ScanRunCreate, ScanRunOut
from app.services.scanner_service import start_scan

router = APIRouter(prefix="/scanner", tags=["scanner"])


@router.get("/runs", response_model=List[ScanRunOut])
def list_runs(db: Session = Depends(get_db)):
    return db.query(ScanRun).order_by(ScanRun.created_at.desc()).all()


@router.get("/runs/{run_id}", response_model=ScanRunOut)
def get_run(run_id: str, db: Session = Depends(get_db)):
    run = db.query(ScanRun).filter(ScanRun.id == uuid.UUID(run_id)).first()
    if not run:
        raise HTTPException(status_code=404, detail="Scan run not found")
    return run


@router.post("/run", response_model=ScanRunOut, status_code=202)
def trigger_scan(body: ScanRunCreate, db: Session = Depends(get_db)):
    """Create a scan run record and start it asynchronously."""
    config = body.config
    scan_run = ScanRun(
        id=uuid.uuid4(),
        name=body.name or f"Scan {datetime.utcnow().strftime('%Y-%m-%d %H:%M')}",
        scan_type=body.scan_type,
        mode=config.mode,
        retrieval_mode=config.retrieval_mode,
        status="pending",
        config=config.model_dump(),
    )
    db.add(scan_run)
    db.commit()
    db.refresh(scan_run)

    scan_id_str = str(scan_run.id)
    config_dict = config.model_dump()

    # Run in background thread
    def _run():
        start_scan(scan_id_str, config_dict, SessionLocal)

    t = threading.Thread(target=_run, daemon=True)
    t.start()

    return scan_run
