
from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Boolean,
    DateTime,
    ForeignKey,
    Text,
    UniqueConstraint,
    Index,
)
from sqlalchemy.orm import relationship
from sqlalchemy.types import JSON

from app.database import Base
# Inside IngestionJob:

counts = Column(JSON, nullable=False, default=dict)

def utc_now():
    return datetime.now(timezone.utc)


class Tenant(Base):
    __tablename__ = "tenants"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False, unique=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)


class GoldenMember(Base):
    __tablename__ = "golden_members"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "canonical_member_id",
            name="uq_golden_tenant_member"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)

    canonical_member_id = Column(String(100), nullable=False)
    first_name = Column(String(100))
    last_name = Column(String(100))
    sex = Column(String(30))
    birth_year = Column(Integer)
    preferred_language = Column(String(30))
    phone = Column(String(30))

    care_manager = Column(String(100))
    risk_score = Column(Float, default=0)
    open_gaps = Column(JSON, default=list)

    last_contact_at = Column(DateTime(timezone=True), nullable=True)
    last_contact_outcome = Column(String(50), nullable=True)

    outreach_consent = Column(String(20), nullable=False)
    enrollment_status = Column(String(30), nullable=False)

    needs_review = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
    )


class SourceRecord(Base):
    __tablename__ = "source_records"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "source_member_id",
            name="uq_source_tenant_member"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)

    source_member_id = Column(String(100), nullable=False)
    golden_member_id = Column(
        Integer,
        ForeignKey("golden_members.id"),
        nullable=True,
    )

    raw_data = Column(JSON, nullable=False)
    imported_at = Column(DateTime(timezone=True), default=utc_now)


class MemberAlias(Base):
    __tablename__ = "member_aliases"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "alias_member_id",
            name="uq_alias_tenant_member"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)

    alias_member_id = Column(String(100), nullable=False)
    golden_member_id = Column(
        Integer,
        ForeignKey("golden_members.id"),
        nullable=False,
    )


class Claim(Base):
    __tablename__ = "claims"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "claim_fingerprint",
            name="uq_claim_tenant_fingerprint"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)

    golden_member_id = Column(
        Integer,
        ForeignKey("golden_members.id"),
        nullable=True,
    )

    source_member_id = Column(String(100), nullable=False)
    claim_fingerprint = Column(String(128), nullable=False)
    code = Column(String(50), nullable=False)
    service_date = Column(DateTime(timezone=True), nullable=False)
    received_date = Column(DateTime(timezone=True), nullable=False)
    note = Column(Text, nullable=True)


class IngestionJob(Base):
    __tablename__ = "ingestion_jobs"

    id = Column(String(36), primary_key=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)

    status = Column(String(30), default="pending", nullable=False)
    records_processed = Column(Integer, default=0)
    members_created = Column(Integer, default=0)
    members_updated = Column(Integer, default=0)
    duplicates_merged = Column(Integer, default=0)
    claims_processed = Column(Integer, default=0)

    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)


class OutreachOutcome(Base):
    __tablename__ = "outreach_outcomes"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    golden_member_id = Column(
        Integer,
        ForeignKey("golden_members.id"),
        nullable=False,
    )

    outcome = Column(String(50), nullable=False)
    notes = Column(Text, nullable=True)
    contacted_at = Column(DateTime(timezone=True), default=utc_now)


class MergeAudit(Base):
    __tablename__ = "merge_audit"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)

    surviving_member_id = Column(
        Integer,
        ForeignKey("golden_members.id"),
        nullable=False,
    )
    merged_member_reference = Column(String(100), nullable=False)

    match_confidence = Column(Float, nullable=False)
    decision_reason = Column(Text, nullable=False)
    field_conflicts = Column(JSON, default=dict)
    created_at = Column(DateTime(timezone=True), default=utc_now)


    Index("ix_members_tenant_manager", GoldenMember.tenant_id,
    GoldenMember.care_manager)
    Index("ix_members_tenant_risk", GoldenMember.tenant_id,
    GoldenMember.risk_score)
    Index("ix_members_tenant_status", GoldenMember.tenant_id,
    GoldenMember.enrollment_status)
    Index("ix_jobs_tenant_status", IngestionJob.tenant_id,
    IngestionJob.status)
