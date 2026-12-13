"""Persistent domain records. Complaint identifiers are scoped to frozen snapshots."""

from datetime import date

from sqlalchemy import JSON, Date, ForeignKey, Index, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Snapshot(Base):
    __tablename__ = "snapshots"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    metadata_json: Mapped[dict] = mapped_column(JSON)


class Complaint(Base):
    __tablename__ = "complaints"
    __table_args__ = (
        Index(
            "ix_complaints_snap_state_date",
            "snapshot_id",
            "state",
            "date_received",
        ),
        Index(
            "ix_complaints_snap_company_date",
            "snapshot_id",
            "company",
            "date_received",
        ),
        Index(
            "ix_complaints_snap_issue_date",
            "snapshot_id",
            "issue",
            "date_received",
        ),
        Index(
            "ix_complaints_snap_date_id",
            "snapshot_id",
            "date_received",
            "complaint_id",
        ),
    )
    snapshot_id: Mapped[str] = mapped_column(
        ForeignKey("snapshots.id"), primary_key=True
    )
    complaint_id: Mapped[str] = mapped_column(String, primary_key=True)
    date_received: Mapped[date] = mapped_column(Date, index=True)
    product: Mapped[str] = mapped_column(String)
    sub_product: Mapped[str | None] = mapped_column(String)
    issue: Mapped[str] = mapped_column(String, index=True)
    sub_issue: Mapped[str | None] = mapped_column(String)
    company: Mapped[str] = mapped_column(String, index=True)
    state: Mapped[str | None] = mapped_column(String, index=True)
    narrative: Mapped[str | None] = mapped_column(Text)
    company_response: Mapped[str | None] = mapped_column(String)
    company_public_response: Mapped[str | None] = mapped_column(Text)
    timely: Mapped[str | None] = mapped_column(String)
    consent: Mapped[str | None] = mapped_column(String)
    submitted_via: Mapped[str | None] = mapped_column(String)


class CategoryMapping(Base):
    __tablename__ = "category_mappings"
    original: Mapped[str] = mapped_column(String, primary_key=True)
    mapped: Mapped[str] = mapped_column(String)
    review_note: Mapped[str] = mapped_column(Text)


class Investigation(Base):
    __tablename__ = "investigations"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    snapshot_id: Mapped[str] = mapped_column(ForeignKey("snapshots.id"))
    payload: Mapped[dict] = mapped_column(JSON)


class ToolEvent(Base):
    __tablename__ = "tool_events"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    investigation_id: Mapped[str] = mapped_column(ForeignKey("investigations.id"))
    payload: Mapped[dict] = mapped_column(JSON)


class EvaluationRun(Base):
    __tablename__ = "evaluation_runs"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    payload: Mapped[dict] = mapped_column(JSON)
