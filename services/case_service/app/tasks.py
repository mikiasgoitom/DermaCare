import os
import csv
from datetime import datetime, timezone
from pathlib import Path

from celery import Celery
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session as SyncSession, sessionmaker

REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")
celery = Celery("case_service", broker=REDIS_URL)

# Sync engine for Celery tasks (Celery workers are synchronous)
SYNC_DATABASE_URL = os.getenv("DATABASE_URL", "").replace("+asyncpg", "+psycopg2").replace("postgresql://", "postgresql+psycopg2://") if "asyncpg" in os.getenv("DATABASE_URL", "") else os.getenv("DATABASE_URL", "")
if SYNC_DATABASE_URL and "+asyncpg" in SYNC_DATABASE_URL:
    SYNC_DATABASE_URL = SYNC_DATABASE_URL.replace("+asyncpg", "+psycopg2")
elif SYNC_DATABASE_URL and "postgresql://" in SYNC_DATABASE_URL and "+psycopg2" not in SYNC_DATABASE_URL and "+asyncpg" not in SYNC_DATABASE_URL:
    SYNC_DATABASE_URL = SYNC_DATABASE_URL.replace("postgresql://", "postgresql+psycopg2://")


def _get_sync_session() -> SyncSession:
    """Create a synchronous SQLAlchemy session for use in Celery tasks."""
    db_url = os.getenv("DATABASE_URL", "")
    # Convert async URL to sync
    sync_url = db_url.replace("postgresql+asyncpg://", "postgresql+psycopg2://")
    engine = create_engine(sync_url)
    session_factory = sessionmaker(bind=engine)
    return session_factory()


@celery.task
def generate_pdf_report(case_id: str, requested_by_id: str):
    """Generate a PDF report for a case using ReportLab."""
    from app.models import AnalysisCase, AnalysisPrediction, AnalysisReport

    session = _get_sync_session()
    try:
        case = session.execute(
            select(AnalysisCase).where(AnalysisCase.id == case_id)
        ).scalar_one_or_none()

        if not case:
            print(f"[REPORT] Case {case_id} not found")
            return

        predictions = session.execute(
            select(AnalysisPrediction)
            .where(AnalysisPrediction.case_id == case_id)
            .order_by(AnalysisPrediction.rank)
        ).scalars().all()

        # Create reports directory
        reports_dir = Path("/app/reports")
        reports_dir.mkdir(parents=True, exist_ok=True)
        output_path = str(reports_dir / f"{case_id}.pdf")

        try:
            from reportlab.lib import colors
            from reportlab.lib.pagesizes import letter
            from reportlab.lib.units import inch
            from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
            from reportlab.lib.styles import getSampleStyleSheet

            doc = SimpleDocTemplate(output_path, pagesize=letter)
            styles = getSampleStyleSheet()
            elements = []

            # Title
            elements.append(Paragraph("DermaCare Analysis Report", styles["Title"]))
            elements.append(Spacer(1, 0.3 * inch))

            # Case details
            elements.append(Paragraph(f"<b>Case ID:</b> {case_id}", styles["Normal"]))
            elements.append(Paragraph(f"<b>Predicted Condition:</b> {case.predicted_condition or 'N/A'}", styles["Normal"]))
            elements.append(Paragraph(f"<b>Confidence Score:</b> {case.confidence_score or 'N/A'}", styles["Normal"]))
            elements.append(Paragraph(f"<b>Risk Level:</b> {case.risk_level.value if case.risk_level else 'N/A'}", styles["Normal"]))
            elements.append(Paragraph(f"<b>IQA Score:</b> {case.iqa_score or 'N/A'}", styles["Normal"]))
            elements.append(Paragraph(f"<b>Status:</b> {case.status.value}", styles["Normal"]))
            elements.append(Spacer(1, 0.3 * inch))

            # Predictions table
            if predictions:
                elements.append(Paragraph("Predictions", styles["Heading2"]))
                table_data = [["Rank", "Class", "Confidence"]]
                for pred in predictions:
                    table_data.append([
                        str(pred.rank),
                        pred.class_name,
                        f"{pred.confidence:.4f}",
                    ])
                table = Table(table_data, colWidths=[1 * inch, 3 * inch, 1.5 * inch])
                table.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.grey),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("BOTTOMPADDING", (0, 0), (-1, 0), 12),
                    ("BACKGROUND", (0, 1), (-1, -1), colors.beige),
                    ("GRID", (0, 0), (-1, -1), 1, colors.black),
                ]))
                elements.append(table)

            elements.append(Spacer(1, 0.3 * inch))
            now = datetime.now(timezone.utc).isoformat()
            elements.append(Paragraph(f"<b>Generated:</b> {now}", styles["Normal"]))

            doc.build(elements)
        except ImportError:
            # Fallback: write a text file if reportlab is not available
            with open(output_path.replace(".pdf", ".txt"), "w") as f:
                f.write(f"DermaCare Analysis Report\n")
                f.write(f"Case ID: {case_id}\n")
                f.write(f"Predicted Condition: {case.predicted_condition}\n")
                f.write(f"Confidence Score: {case.confidence_score}\n")
                f.write(f"Risk Level: {case.risk_level}\n")
                f.write(f"Generated: {datetime.now(timezone.utc).isoformat()}\n")
            output_path = output_path.replace(".pdf", ".txt")

        # Insert report record
        now = datetime.now(timezone.utc)
        import uuid
        report = AnalysisReport(
            id=uuid.uuid4(),
            case_id=case_id,
            report_type="pdf",
            storage_path=output_path,
            generated_at=now,
            generated_by=requested_by_id,
            created_at=now,
        )
        session.add(report)
        session.commit()
        print(f"[REPORT] Generated PDF for case {case_id} at {output_path}")
    except Exception as e:
        session.rollback()
        print(f"[REPORT] Error generating report for case {case_id}: {e}")
        raise
    finally:
        session.close()


@celery.task
def export_case_history(clinician_id: str, clinic_id: str, fmt: str = "csv"):
    """Export case history for a clinician to CSV."""
    from app.models import AnalysisCase

    session = _get_sync_session()
    try:
        cases = session.execute(
            select(AnalysisCase)
            .where(AnalysisCase.clinician_id == clinician_id)
            .where(AnalysisCase.clinic_id == clinic_id)
            .order_by(AnalysisCase.created_at.desc())
        ).scalars().all()

        exports_dir = Path("/app/exports")
        exports_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        output_path = str(exports_dir / f"{clinician_id}_{timestamp}.csv")

        with open(output_path, "w", newline="") as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow([
                "case_id", "status", "predicted_condition", "confidence_score",
                "risk_level", "iqa_score", "iqa_passed", "created_at"
            ])
            for case in cases:
                writer.writerow([
                    str(case.id),
                    case.status.value if case.status else "",
                    case.predicted_condition or "",
                    case.confidence_score or "",
                    case.risk_level.value if case.risk_level else "",
                    case.iqa_score or "",
                    case.iqa_passed,
                    case.created_at.isoformat() if case.created_at else "",
                ])

        # Insert export record
        from services.admin_service.app.models import ReportExport
        import uuid
        now = datetime.now(timezone.utc)
        export = ReportExport(
            id=uuid.uuid4(),
            requested_by=clinician_id,
            clinic_id=clinic_id,
            report_type=fmt,
            status="completed",
            file_path=output_path,
            requested_at=now,
            completed_at=now,
        )
        session.add(export)
        session.commit()
        print(f"[EXPORT] Exported case history for clinician {clinician_id} to {output_path}")
    except Exception as e:
        session.rollback()
        print(f"[EXPORT] Error exporting case history: {e}")
        raise
    finally:
        session.close()
