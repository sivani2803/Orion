"""ReportLab professional PDF analytical report generation service."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

from fastapi import HTTPException, status
from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    HRFlowable,
    Image,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.prediction import PredictionModel
from app.models.reporting import GeneratedReport
from app.models.user import User
from app.repositories.report_repository import ReportRepository
from app.schemas.report import ReportGenerateRequest, ReportResponse
from app.services.anomaly_service import AnomalyService
from app.services.correlation_service import CorrelationService
from app.services.dataset_service import DatasetService
from app.services.profiling_service import ProfilingService
from app.services.statistics_service import StatisticsService
from app.services.storytelling_service import StorytellingService
from app.services.trend_service import TrendService
from app.services.visualization_service import VisualizationService
from app.utils.dataframe_utils import make_json_safe
from app.utils.security import safe_resolve_path

# ORION Editorial Palette (White background + Deep Indigo accents + Celestial Cyan)
INDIGO_DARK = colors.HexColor("#1E1B4B")
INDIGO_PRIMARY = colors.HexColor("#312E81")
INDIGO_ACCENT = colors.HexColor("#4F46E5")
CYAN_ACCENT = colors.HexColor("#0EA5E9")
SLATE_TEXT = colors.HexColor("#1F2937")
SLATE_MUTED = colors.HexColor("#64748B")
SURFACE_LIGHT = colors.HexColor("#F8FAFC")
BORDER_SUBTLE = colors.HexColor("#CBD5E1")


class ReportService:
    """Builds and persists editorial-grade PDF reports aligned with dataset versions and filters."""

    def __init__(
        self,
        dataset_service: DatasetService | None = None,
        report_repo: ReportRepository | None = None,
    ) -> None:
        self.dataset_service = dataset_service or DatasetService()
        self.report_repo = report_repo or ReportRepository()
        self.profiling_service = ProfilingService()
        self.stats_service = StatisticsService()
        self.corr_service = CorrelationService()
        self.anomaly_service = AnomalyService()
        self.trend_service = TrendService()
        self.viz_service = VisualizationService()
        self.story_service = StorytellingService()

    def generate_report(
        self,
        db: Session,
        user: User,
        dataset_id: int,
        payload: ReportGenerateRequest,
    ) -> ReportResponse:
        settings = get_settings()
        dataset, version, df = self.dataset_service.load_version_dataframe(
            db, user, dataset_id, version_id=payload.version_id
        )

        # Apply active filters if provided so all report stats, charts, and stories reflect filtered view
        filtered_df, applied_filters = self.viz_service._apply_filters(df, payload.filters)
        if filtered_df.empty:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No rows match the active report filters.",
            )

        # Recompute profile on filtered subset when filters are active; else reuse version profile
        if applied_filters:
            profile_bundle = self.profiling_service.profile_dataframe(filtered_df)
            profile = profile_bundle["profile_summary"]
        else:
            profile = version.profile_json or self.profiling_service.profile_dataframe(filtered_df)["profile_summary"]

        stats_data = self.stats_service.analyze(filtered_df)
        corr_data = self.corr_service.analyze(filtered_df)
        anomaly_data = self.anomaly_service.detect(filtered_df)
        trend_data = self.trend_service.analyze(filtered_df)
        story = self.story_service.generate_story(
            db,
            dataset=dataset,
            version=version,
            df=filtered_df,
            narrative_style=payload.narrative_style,
            detail_level="standard",
        )

        # Fetch predictive models trained on this dataset
        pred_models = list(
            db.execute(
                select(PredictionModel)
                .where(PredictionModel.dataset_id == dataset.id, PredictionModel.user_id == user.id)
                .order_by(desc(PredictionModel.created_at))
                .limit(3)
            ).scalars().all()
        )

        user_report_dir = safe_resolve_path(settings.report_dir, f"user_{user.id}")
        user_report_dir.mkdir(parents=True, exist_ok=True)
        unique_id = uuid.uuid4().hex[:10]
        pdf_filename = f"orion_report_ds{dataset.id}_v{version.version_number}_{unique_id}.pdf"
        pdf_path = safe_resolve_path(user_report_dir, pdf_filename)

        chart_images: list[dict[str, str]] = []
        if payload.include_charts:
            chart_images = self.viz_service.render_summary_charts_for_report(
                filtered_df, user_report_dir, prefix=f"tmp_{unique_id}"
            )

        report_title = (payload.title or f"ORION Analytical Report — {dataset.name}").strip()
        generated_at = datetime.now(timezone.utc)
        author_label = user.full_name.strip() or user.username

        sections_included = [
            "ORION Cover & Metadata",
            "Dataset Overview",
            "Data Quality Assessment",
            "Executive Summary",
            "Descriptive Statistics",
            "Visualizations & Interpretations",
            "Correlation Analysis",
            "Trend Analysis",
            "Anomaly Analysis",
            "Predictive Insights",
            "Recommendations",
            "Analytical Limitations",
            "Conclusion",
        ]

        try:
            self._build_pdf(
                pdf_path=pdf_path,
                report_title=report_title,
                author_label=author_label,
                author_email=user.email,
                generated_at=generated_at,
                dataset_name=dataset.name,
                version_number=version.version_number,
                applied_filters=applied_filters,
                profile=profile,
                stats_data=stats_data,
                corr_data=corr_data,
                anomaly_data=anomaly_data,
                trend_data=trend_data,
                story=story,
                chart_images=chart_images,
                pred_models=pred_models,
            )
        finally:
            for ch in chart_images:
                try:
                    Path(ch["image_path"]).unlink(missing_ok=True)
                except Exception:
                    pass

        size_bytes = int(pdf_path.stat().st_size)
        saved = self.report_repo.create_report(
            db,
            user_id=user.id,
            dataset_id=dataset.id,
            version_id=version.id,
            title=report_title,
            narrative_style=payload.narrative_style,
            file_path=str(pdf_path),
            file_size_bytes=size_bytes,
            filters_json=make_json_safe(applied_filters),
            sections_included_json=sections_included,
        )
        return self._to_response(saved)

    def list_reports(
        self, db: Session, user: User, *, dataset_id: int | None = None
    ) -> list[ReportResponse]:
        items = self.report_repo.list_for_user(db, user.id, dataset_id=dataset_id)
        return [self._to_response(r) for r in items]

    def resolve_report_download(
        self, db: Session, user: User, report_id: int
    ) -> tuple[Path, str]:
        settings = get_settings()
        report = self.report_repo.get_owned_report(db, report_id, user.id)
        user_dir = safe_resolve_path(settings.report_dir, f"user_{user.id}")
        resolved = safe_resolve_path(user_dir, report.file_path)
        if not resolved.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Report PDF file could not be located in storage.",
            )
        safe_title = "".join(c if c.isalnum() or c in ("_", "-") else "_" for c in report.title)[:60]
        return resolved, f"{safe_title or 'orion_report'}.pdf"

    def _to_response(self, r: GeneratedReport) -> ReportResponse:
        return ReportResponse(
            id=r.id,
            dataset_id=r.dataset_id,
            version_id=r.version_id,
            title=r.title,
            narrative_style=r.narrative_style,
            file_size_bytes=r.file_size_bytes,
            filters_json=r.filters_json,
            sections_included_json=r.sections_included_json,
            download_url=f"/api/v1/reports/{r.id}/download",
            created_at=r.created_at,
        )

    def _build_pdf(
        self,
        *,
        pdf_path: Path,
        report_title: str,
        author_label: str,
        author_email: str,
        generated_at: datetime,
        dataset_name: str,
        version_number: int,
        applied_filters: dict[str, Any],
        profile: dict[str, Any],
        stats_data: dict[str, Any],
        corr_data: dict[str, Any],
        anomaly_data: dict[str, Any],
        trend_data: dict[str, Any],
        story: dict[str, Any],
        chart_images: list[dict[str, str]],
        pred_models: list[PredictionModel],
    ) -> None:
        base_styles = getSampleStyleSheet()
        styles = {
            "brand": ParagraphStyle(
                "OrionBrand",
                parent=base_styles["Normal"],
                fontName="Helvetica-Bold",
                fontSize=10,
                textColor=CYAN_ACCENT,
                spaceAfter=4,
            ),
            "title": ParagraphStyle(
                "OrionTitle",
                parent=base_styles["Title"],
                fontName="Helvetica-Bold",
                fontSize=20,
                leading=24,
                textColor=INDIGO_DARK,
                alignment=0,
                spaceAfter=6,
            ),
            "subtitle": ParagraphStyle(
                "OrionSubtitle",
                parent=base_styles["Normal"],
                fontName="Helvetica",
                fontSize=10,
                textColor=SLATE_MUTED,
                spaceAfter=12,
            ),
            "h2": ParagraphStyle(
                "OrionH2",
                parent=base_styles["Heading2"],
                fontName="Helvetica-Bold",
                fontSize=13,
                leading=16,
                textColor=INDIGO_PRIMARY,
                spaceBefore=14,
                spaceAfter=6,
            ),
            "body": ParagraphStyle(
                "OrionBody",
                parent=base_styles["Normal"],
                fontName="Helvetica",
                fontSize=9.5,
                leading=14,
                textColor=SLATE_TEXT,
                spaceAfter=6,
            ),
            "caption": ParagraphStyle(
                "OrionCaption",
                parent=base_styles["Normal"],
                fontName="Helvetica-Oblique",
                fontSize=8.8,
                leading=12,
                textColor=SLATE_MUTED,
                spaceBefore=4,
                spaceAfter=10,
            ),
            "bullet": ParagraphStyle(
                "OrionBullet",
                parent=base_styles["Normal"],
                fontName="Helvetica",
                fontSize=9.3,
                leading=13,
                leftIndent=14,
                textColor=SLATE_TEXT,
                spaceAfter=4,
            ),
        }

        doc = SimpleDocTemplate(
            str(pdf_path),
            pagesize=LETTER,
            leftMargin=0.72 * inch,
            rightMargin=0.72 * inch,
            topMargin=0.82 * inch,
            bottomMargin=0.72 * inch,
            title=report_title,
            author=f"ORION ({author_label})",
        )

        date_str = generated_at.strftime("%Y-%m-%d %H:%M UTC")

        def _draw_chrome(canvas, doc_obj) -> None:
            canvas.saveState()
            width, height = LETTER
            # Top indigo accent rule & subtle constellation motif
            canvas.setStrokeColor(INDIGO_PRIMARY)
            canvas.setLineWidth(1.5)
            canvas.line(0.72 * inch, height - 0.56 * inch, width - 0.72 * inch, height - 0.56 * inch)

            # Three subtle Orion belt star dots top-right
            for offset_x in (0, 8, 16):
                canvas.setFillColor(CYAN_ACCENT if offset_x == 8 else INDIGO_ACCENT)
                canvas.circle(width - 0.85 * inch + offset_x, height - 0.44 * inch, 2.0, stroke=0, fill=1)

            canvas.setFont("Helvetica-Bold", 8)
            canvas.setFillColor(INDIGO_PRIMARY)
            canvas.drawString(0.72 * inch, height - 0.47 * inch, "ORION  |  CONNECTING THE DOTS. REVEALING THE UNSEEN.")

            # Footer rule & page number
            canvas.setStrokeColor(BORDER_SUBTLE)
            canvas.setLineWidth(0.7)
            canvas.line(0.72 * inch, 0.55 * inch, width - 0.72 * inch, 0.55 * inch)
            canvas.setFont("Helvetica", 8)
            canvas.setFillColor(SLATE_MUTED)
            canvas.drawString(0.72 * inch, 0.38 * inch, f"Generated {date_str}  •  Dataset v{version_number}")
            canvas.drawRightString(width - 0.72 * inch, 0.38 * inch, f"Page {doc_obj.page}")
            canvas.restoreState()

        elements: list[Any] = []

        # Cover Header
        elements.append(Paragraph("ORION ANALYTICAL INTELLIGENCE", styles["brand"]))
        elements.append(Paragraph(escape(report_title), styles["title"]))
        elements.append(
            Paragraph(
                f"Prepared for <b>{escape(author_label)}</b> ({escape(author_email)})  |  "
                f"Dataset: <b>{escape(dataset_name)}</b> (Version {version_number})  |  Generated: {date_str}",
                styles["subtitle"],
            )
        )
        if applied_filters:
            elements.append(
                Paragraph(
                    f"<b>Active Filters Applied:</b> {escape(str(applied_filters))}",
                    styles["caption"],
                )
            )
        elements.append(HRFlowable(width="100%", thickness=1.2, color=INDIGO_ACCENT, spaceAfter=10))

        # 1. Executive Summary
        elements.append(Paragraph("1. Executive Summary", styles["h2"]))
        elements.append(Paragraph(escape(story.get("executive_summary", "")), styles["body"]))

        # 2. Dataset Overview
        dims = profile.get("dimensions", {})
        types = profile.get("column_type_summary", {})
        elements.append(Paragraph("2. Dataset Overview", styles["h2"]))
        elements.append(Paragraph(escape(story.get("dataset_overview", "")), styles["body"]))
        overview_table = Table(
            [
                ["Rows", "Columns", "Numerical", "Categorical", "Datetime", "Duplicate Rows"],
                [
                    str(dims.get("rows", 0)),
                    str(dims.get("columns", 0)),
                    str(len(types.get("numerical", []))),
                    str(len(types.get("categorical", []))),
                    str(len(types.get("datetime", []))),
                    str(profile.get("duplicate_records", {}).get("duplicate_rows", 0)),
                ],
            ],
            colWidths=[1.1 * inch] * 6,
        )
        overview_table.setStyle(self._table_style())
        elements.append(overview_table)
        elements.append(Spacer(1, 8))

        # 3. Data Quality Assessment
        qa = profile.get("quality_assessment", {})
        elements.append(Paragraph("3. Data Quality Assessment", styles["h2"]))
        elements.append(
            Paragraph(
                f"<b>Quality Score:</b> {qa.get('overall_score', 'N/A')}/100 (Grade {qa.get('grade', 'N/A')}) — "
                f"{escape(qa.get('explanation', ''))}",
                styles["body"],
            )
        )
        qa_table = Table(
            [
                ["Completeness", "Uniqueness", "Consistency", "Validity", "Overall"],
                [
                    f"{qa.get('completeness_score', 0)}%",
                    f"{qa.get('uniqueness_score', 0)}%",
                    f"{qa.get('consistency_score', 0)}%",
                    f"{qa.get('validity_score', 0)}%",
                    f"{qa.get('overall_score', 0)}/100",
                ],
            ],
            colWidths=[1.35 * inch] * 5,
        )
        qa_table.setStyle(self._table_style())
        elements.append(qa_table)
        elements.append(Spacer(1, 8))

        # 4. Descriptive Statistics
        elements.append(Paragraph("4. Descriptive Statistics", styles["h2"]))
        num_stats = stats_data.get("numerical_statistics", {})
        if num_stats:
            stat_rows = [["Column", "Count", "Mean", "Median", "Std Dev", "Min", "Max"]]
            for col_name, st in list(num_stats.items())[:10]:
                stat_rows.append(
                    [
                        col_name[:22],
                        str(st.get("count", 0)),
                        str(st.get("mean", "-")),
                        str(st.get("median", "-")),
                        str(st.get("std", "-")),
                        str(st.get("min", "-")),
                        str(st.get("max", "-")),
                    ]
                )
            stat_table = Table(
                stat_rows,
                colWidths=[1.6 * inch, 0.75 * inch, 0.9 * inch, 0.9 * inch, 0.9 * inch, 0.85 * inch, 0.85 * inch],
            )
            stat_table.setStyle(self._table_style())
            elements.append(stat_table)
            elements.append(Spacer(1, 8))
        else:
            elements.append(Paragraph("No continuous numerical columns available for summary table.", styles["body"]))

        # 5. Charts and Visualizations + Interpretations
        elements.append(Paragraph("5. Visualizations & Chart Interpretations", styles["h2"]))
        if chart_images:
            for ch in chart_images:
                elements.append(Paragraph(f"<b>{escape(ch['title'])}</b>", styles["body"]))
                img = Image(ch["image_path"], width=6.4 * inch, height=3.4 * inch)
                elements.append(img)
                elements.append(Paragraph(f"Interpretation: {escape(ch['interpretation'])}", styles["caption"]))
        else:
            elements.append(Paragraph("No graphical charts were generated for this report configuration.", styles["body"]))

        # 6. Correlation Analysis
        elements.append(Paragraph("6. Correlation Analysis", styles["h2"]))
        elements.append(Paragraph(escape(story.get("variable_relationships", "")), styles["body"]))
        top_pairs = corr_data.get("top_relationships", [])[:6]
        if top_pairs:
            corr_rows = [["Variable A", "Variable B", "Pearson r", "Spearman rho", "Strength"]]
            for p in top_pairs:
                corr_rows.append(
                    [
                        p["column_a"][:22],
                        p["column_b"][:22],
                        str(p.get("pearson_r")),
                        str(p.get("spearman_rho")),
                        f"{p['strength']} ({p['direction']})",
                    ]
                )
            corr_table = Table(corr_rows, colWidths=[1.6 * inch, 1.6 * inch, 0.95 * inch, 1.05 * inch, 1.55 * inch])
            corr_table.setStyle(self._table_style())
            elements.append(corr_table)
            elements.append(Spacer(1, 8))

        # 7. Trend Analysis
        elements.append(Paragraph("7. Trend Analysis", styles["h2"]))
        elements.append(Paragraph(escape(story.get("trends", "")), styles["body"]))
        for tr in trend_data.get("trends", [])[:3]:
            elements.append(
                Paragraph(
                    f"• <b>{escape(tr['metric_column'])}</b> ({tr['granularity']}): "
                    f"{tr['direction']} (slope={tr['slope']}, R²={tr['r_squared']}, "
                    f"overall change={tr.get('overall_change_pct')}%).",
                    styles["bullet"],
                )
            )

        # 8. Anomaly Analysis
        elements.append(Paragraph("8. Anomaly Analysis", styles["h2"]))
        elements.append(Paragraph(escape(story.get("anomalies", "")), styles["body"]))

        # 9. Predictive Results (when available)
        elements.append(Paragraph("9. Predictive Modeling Results", styles["h2"]))
        if pred_models:
            pm_rows = [["Model", "Task", "Target", "Key Metrics"]]
            for pm in pred_models:
                m_str = ", ".join(
                    f"{k}={v}" for k, v in (pm.metrics_json or {}).items()
                    if not isinstance(v, (list, dict))
                )
                pm_rows.append([pm.algorithm[:24], pm.task_type, pm.target_column[:20], m_str[:48]])
            pm_table = Table(pm_rows, colWidths=[1.6 * inch, 1.0 * inch, 1.4 * inch, 2.75 * inch])
            pm_table.setStyle(self._table_style())
            elements.append(pm_table)
            elements.append(Spacer(1, 6))
        else:
            elements.append(Paragraph(escape(story.get("predictive_insights", "")), styles["body"]))

        # 10. Recommendations
        elements.append(Paragraph("10. Strategic & Practical Recommendations", styles["h2"]))
        for rec in story.get("practical_recommendations", []):
            elements.append(Paragraph(f"• {escape(rec)}", styles["bullet"]))

        # 11. Analytical Limitations
        elements.append(Paragraph("11. Analytical Limitations", styles["h2"]))
        for lim in story.get("analytical_limitations", []):
            elements.append(Paragraph(f"• {escape(lim)}", styles["bullet"]))

        # 12. Conclusion
        elements.append(Paragraph("12. Conclusion", styles["h2"]))
        elements.append(Paragraph(escape(story.get("final_conclusion", "")), styles["body"]))

        doc.build(elements, onFirstPage=_draw_chrome, onLaterPages=_draw_chrome)

    @staticmethod
    def _table_style() -> TableStyle:
        return TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), INDIGO_PRIMARY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 8.5),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 6),
                ("TOPPADDING", (0, 0), (-1, 0), 6),
                ("BACKGROUND", (0, 1), (-1, -1), SURFACE_LIGHT),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, SURFACE_LIGHT]),
                ("TEXTCOLOR", (0, 1), (-1, -1), SLATE_TEXT),
                ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                ("FONTSIZE", (0, 1), (-1, -1), 8.2),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER_SUBTLE),
                ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 1), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 1), (-1, -1), 4),
            ]
        )
