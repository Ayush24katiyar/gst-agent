"""Database model (implementation plan s8.3).

Every table carries firm_id. In Postgres, row-level security policies use it; in
the test/dev SQLite database the API enforces the same rule by filtering every
query on the firm_id taken from the authenticated token.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import (
    JSON,
    DateTime,
    ForeignKey,
    LargeBinary,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from apps.api.db import Base


def new_id() -> str:
    return uuid.uuid4().hex


def now() -> datetime:
    return datetime.now(UTC)


class Firm(Base):
    __tablename__ = "firms"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    firm_id: Mapped[str] = mapped_column(String(32), ForeignKey("firms.id"))
    username: Mapped[str] = mapped_column(String(100), unique=True)
    password_hash: Mapped[str] = mapped_column(String(200))
    role: Mapped[str] = mapped_column(String(20))  # partner | ca | staff
    token: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True)
    token_expires: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Client(Base):
    __tablename__ = "clients"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    firm_id: Mapped[str] = mapped_column(String(32), ForeignKey("firms.id"))
    name: Mapped[str] = mapped_column(String(200))


class Gstin(Base):
    __tablename__ = "gstins"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    firm_id: Mapped[str] = mapped_column(String(32), ForeignKey("firms.id"))
    client_id: Mapped[str] = mapped_column(String(32), ForeignKey("clients.id"))
    gstin: Mapped[str] = mapped_column(String(15))


class Period(Base):
    __tablename__ = "periods"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    firm_id: Mapped[str] = mapped_column(String(32), ForeignKey("firms.id"))
    client_id: Mapped[str] = mapped_column(String(32), ForeignKey("clients.id"))
    gstin_id: Mapped[str] = mapped_column(String(32), ForeignKey("gstins.id"))
    fp: Mapped[str] = mapped_column(String(6))


class Upload(Base):
    __tablename__ = "uploads"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    firm_id: Mapped[str] = mapped_column(String(32), ForeignKey("firms.id"))
    period_id: Mapped[str] = mapped_column(String(32), ForeignKey("periods.id"))
    kind: Mapped[str] = mapped_column(String(10))  # 2b | books | ims
    filename: Mapped[str] = mapped_column(String(200))
    checksum: Mapped[str] = mapped_column(String(64))
    uploaded_by: Mapped[str] = mapped_column(String(32))
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    content: Mapped[bytes] = mapped_column(LargeBinary)


class Invoice(Base):
    __tablename__ = "invoices"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    firm_id: Mapped[str] = mapped_column(String(32), ForeignKey("firms.id"))
    period_id: Mapped[str] = mapped_column(String(32), ForeignKey("periods.id"))
    upload_id: Mapped[str] = mapped_column(String(32), ForeignKey("uploads.id"))
    source: Mapped[str] = mapped_column(String(5))  # 2B | books
    source_row: Mapped[int] = mapped_column()
    supplier_gstin: Mapped[str] = mapped_column(String(15))
    supplier_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    invoice_number: Mapped[str] = mapped_column(String(100))
    invoice_number_normalised: Mapped[str] = mapped_column(String(100))
    invoice_date: Mapped[str] = mapped_column(String(10))  # ISO date, keeps SQLite simple
    taxable_value: Mapped[float] = mapped_column(Numeric(14, 2))
    igst: Mapped[float] = mapped_column(Numeric(14, 2))
    cgst: Mapped[float] = mapped_column(Numeric(14, 2))
    sgst: Mapped[float] = mapped_column(Numeric(14, 2))
    cess: Mapped[float] = mapped_column(Numeric(14, 2))
    document_type: Mapped[str] = mapped_column(String(20))
    table_name: Mapped[str | None] = mapped_column(String(20), nullable=True)
    itc_available: Mapped[str | None] = mapped_column(String(1), nullable=True)
    ims_action: Mapped[str | None] = mapped_column(String(1), nullable=True)  # A | R | P


class Supplier3bStatus(Base):
    __tablename__ = "supplier_3b_status"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    firm_id: Mapped[str] = mapped_column(String(32), ForeignKey("firms.id"))
    gstin_id: Mapped[str] = mapped_column(String(32), ForeignKey("gstins.id"))
    supplier_gstin: Mapped[str] = mapped_column(String(15))
    supplier_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    fp: Mapped[str] = mapped_column(String(6))
    status: Mapped[str] = mapped_column(String(10))  # filed | not_filed
    filed_date: Mapped[str | None] = mapped_column(String(10), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class MatchRun(Base):
    __tablename__ = "match_runs"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    firm_id: Mapped[str] = mapped_column(String(32), ForeignKey("firms.id"))
    period_id: Mapped[str] = mapped_column(String(32), ForeignKey("periods.id"))
    created_by: Mapped[str] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    document_count: Mapped[int] = mapped_column()


class MatchPair(Base):
    __tablename__ = "match_pairs"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    firm_id: Mapped[str] = mapped_column(String(32), ForeignKey("firms.id"))
    run_id: Mapped[str] = mapped_column(String(32), ForeignKey("match_runs.id"))
    two_b_invoice_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    books_invoice_ids: Mapped[list] = mapped_column(JSON, default=list)
    bucket: Mapped[str] = mapped_column(String(30))
    tier: Mapped[int] = mapped_column()
    score: Mapped[float] = mapped_column()
    reason_codes: Mapped[list] = mapped_column(JSON, default=list)
    reason: Mapped[str] = mapped_column(Text)
    confidence: Mapped[str] = mapped_column(String(10))


class MismatchItem(Base):
    __tablename__ = "mismatch_items"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    firm_id: Mapped[str] = mapped_column(String(32), ForeignKey("firms.id"))
    period_id: Mapped[str] = mapped_column(String(32), ForeignKey("periods.id"))
    run_id: Mapped[str] = mapped_column(String(32), ForeignKey("match_runs.id"))
    pair_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    # The exact source rows behind the item, so the UI can show both sides without
    # re-deriving them from the run. Empty on the books side means "2B only".
    two_b_invoice_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    books_invoice_ids: Mapped[list] = mapped_column(JSON, default=list)
    bucket: Mapped[str] = mapped_column(String(30))
    owner: Mapped[str | None] = mapped_column(String(100), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="open")
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    due_date: Mapped[str | None] = mapped_column(String(10), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class ItemEvent(Base):
    __tablename__ = "item_events"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    firm_id: Mapped[str] = mapped_column(String(32), ForeignKey("firms.id"))
    item_id: Mapped[str] = mapped_column(String(32), ForeignKey("mismatch_items.id"))
    actor: Mapped[str] = mapped_column(String(100))
    action: Mapped[str] = mapped_column(String(50))
    detail: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Claim(Base):
    __tablename__ = "claims"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    firm_id: Mapped[str] = mapped_column(String(32), ForeignKey("firms.id"))
    period_id: Mapped[str] = mapped_column(String(32), ForeignKey("periods.id"))
    planned_credit: Mapped[float] = mapped_column(Numeric(14, 2))
    safe_amount: Mapped[float] = mapped_column(Numeric(14, 2))
    warning: Mapped[str] = mapped_column(Text)
    created_by: Mapped[str] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
