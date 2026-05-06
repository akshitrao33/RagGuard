from __future__ import annotations

import threading
import uuid
from datetime import datetime
from typing import List

from sqlalchemy.orm import Session

from app.models.finding import Finding
from app.models.scan import ScanRun
from app.models.report import Report
from app.scanner.engine import run_scan, build_scan_summary
from app.reports.generator import generate_report
from app.schemas.scan import ScanConfig
from app.core.ws_manager import broadcast_sync

_scan_lock = threading.Lock()


def start_scan(scan_run_id: str, config_dict: dict, db_factory) -> None:
    """Run a scan in the background. Called from a background thread."""
    with _scan_lock:
        db: Session = db_factory()
        try:
            scan_run = db.query(ScanRun).filter(ScanRun.id == uuid.UUID(scan_run_id)).first()
            if not scan_run:
                return

            scan_run.status = "running"
            db.commit()

            config = ScanConfig(**config_dict)

            def emit(payload: dict) -> None:
                broadcast_sync(scan_run_id, payload)

            findings, total_tests_run = run_scan(scan_run, config, db, emit=emit)

            # Persist findings
            db.bulk_save_objects(findings)
            db.commit()

            # Build summary using accurate test count from the engine
            summary = build_scan_summary(findings, total_tests_run)
            scan_run.summary = summary
            scan_run.status = "completed"
            scan_run.completed_at = datetime.utcnow()
            db.commit()

            # Generate report
            generate_report(scan_run, findings, db)

            broadcast_sync(scan_run_id, {
                "event": "complete",
                "summary": summary,
                "scan_id": scan_run_id,
            })

        except Exception as exc:
            try:
                scan_run.status = "failed"
                scan_run.summary = {"error": str(exc)}
                db.commit()
                broadcast_sync(scan_run_id, {"event": "error", "message": str(exc), "scan_id": scan_run_id})
            except Exception:
                pass
        finally:
            db.close()
