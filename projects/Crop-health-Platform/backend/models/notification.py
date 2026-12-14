# backend/models/notification.py

"""
Canonical SQLAlchemy ORM model for the `notification` table.

This module is a pure persistence mapping — it mirrors the locked
`database/schema/schema.sql` definition of the `notification` table
exactly. It contains no business logic, communication transport,
advisory generation, risk calculation, or dispatch orchestration.

The notification entity represents one outbound communication record
associated with a farmer-facing alert. It is the persistence/audit
boundary for the alert dispatch pipeline:

    PriorityEvent
          ↓
    alert_dispatch_service.py   ← decides who/what/when
          ↓
    Notification                ← persists the dispatch record
          ↓
    communication/              ← actual transport (Twilio SMS/IVR)
        ├── sms/sms_client.py
        └── tts/ivr_call_client.py

Architectural invariants:
    - The model does NOT send SMS, initiate IVR calls, or generate TTS.
    - The model does NOT contain provider-specific identifiers (sms_sid,
      call_sid) unless the canonical schema defines them.
    - The model does NOT store the full advisory text — only the
      dispatched message payload.
    - Farmer identity is reachable via farmer_id; priority event context
      is reachable via priority_event_id. No redundant FKs are added.
    - Idempotency for dispatch deduplication uses the combination of
      (priority_event_id, farmer_id, channel, status) at the service
      layer — the model itself is passive.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database.base import Base


class Notification(Base):
    """
    ORM representation of the `notification` table.

    Columns, types, nullability, defaults, and constraints are taken
    verbatim from the canonical schema.sql CREATE TABLE notification block.

    Canonical column list (must match schema.sql exactly):
        id                  UUID PRIMARY KEY DEFAULT gen_random_uuid()
        farmer_id           UUID NOT NULL  FK → farmer.id ON DELETE CASCADE
        priority_event_id   UUID NULLABLE  FK → priority_event.id ON DELETE CASCADE
        channel             VARCHAR(20) NOT NULL  (push, sms, ivr)
        title               VARCHAR(200) NOT NULL
        message             TEXT NOT NULL
        audio_url           TEXT NULLABLE  (IVR audio artifact reference)
        status              VARCHAR(24) NOT NULL DEFAULT 'pending'
                            CHECK (status IN ('pending','sent','delivered','failed'))
        sent_at             TIMESTAMPTZ NULLABLE
        delivered_at        TIMESTAMPTZ NULLABLE
        created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
    """

    __tablename__ = "notification"

    # ------------------------------------------------------------------
    # Columns (mirror schema.sql exactly)
    # ------------------------------------------------------------------

    # id UUID PRIMARY KEY DEFAULT gen_random_uuid()
    id: Mapped[UUID] = mapped_column(
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )

    # farmer_id UUID NOT NULL
    # FK → farmer.id ON DELETE CASCADE
    #
    # The farmer receiving the notification. Farmer identity is reachable
    # via this direct FK; no additional farmer_id is added for convenience.
    farmer_id: Mapped[UUID] = mapped_column(
        ForeignKey("farmer.id", ondelete="CASCADE"),
        nullable=False,
    )

    # priority_event_id UUID NULLABLE
    # FK → priority_event.id ON DELETE CASCADE
    #
    # Nullable because some notifications may be dispatched outside the
    # priority-event pipeline (e.g., direct advisory dispatch for a
    # validated observation without a linked hotspot event). When present,
    # this FK enables idempotency deduplication at the service layer via
    # the (priority_event_id, farmer_id, channel, status) combination.
    priority_event_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("priority_event.id", ondelete="SET NULL"),
        nullable=True,
    )

    # channel VARCHAR(20) NOT NULL
    channel: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    # title VARCHAR(200) NOT NULL
    title: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    # message TEXT NOT NULL
    # The dispatched message payload — the final localized/formatted text
    # sent to the farmer. This is the application-level record, not the
    # full advisory content (which lives in advisory_builder output).
    message: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    # audio_url TEXT NULLABLE
    # Reference to the IVR audio artifact (e.g., a TTS-generated MP3 URL).
    # NULL for SMS notifications. The audio artifact lifecycle is owned
    # by tts_media.py (TTL-based cleanup); the notification only stores
    # the reference at the time of dispatch.
    audio_url: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # status VARCHAR(24) NOT NULL DEFAULT 'pending'
    # CHECK (status IN ('pending', 'sent', 'delivered', 'failed'))
    #
    # Application-level dispatch state. This is distinct from provider
    # delivery confirmation — 'sent' means the transport client accepted
    # the request; 'delivered' means confirmed receipt; 'failed' means
    # the transport rejected or failed. State transitions are performed
    # by alert_dispatch_service.py, not by the ORM.
    status: Mapped[str] = mapped_column(
        String(24),
        nullable=False,
        server_default=text("'pending'"),
    )

    # sent_at TIMESTAMPTZ NULLABLE
    sent_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # delivered_at TIMESTAMPTZ NULLABLE
    delivered_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("NOW()"),
    )

    # ------------------------------------------------------------------
    # Relationships
    # ------------------------------------------------------------------
    # Bidirectional relationships are exposed only where the canonical
    # schema defines a FK pointing to notification's referenced tables.
    #
    # No ORM-level cascade is configured — deletion semantics are handled
    # by the database's ON DELETE rules (CASCADE for both farmer and
    # priority_event). This avoids introducing ORM-only cascading behavior
    # that diverges from the locked schema.
    #
    # No relationships to Observation, Field, or ExpertValidation — those
    # are reacshable indirectly through priority_event → observation → field.
    # Adding them here would duplicate the relational path and risk schema drift.
    #
    # Default lazy loading is used — the service/query layer explicitly
    # chooses eager loading where needed to avoid N+1 queries.

    # notification → farmer (N:1) via notification.farmer_id
    # DB constraint: ON DELETE CASCADE
    farmer: Mapped["Farmer"] = relationship(
        "Farmer",
        back_populates="notifications",
    )

    # notification → priority_event (N:1) via notification.priority_event_id
    # DB constraint: ON DELETE CASCADE
    #
    # Nullable relationship — some notifications may not be linked to a
    # priority event (e.g., direct advisory dispatch). When present, this
    # provides the audit trail back to the originating surveillance event.
    priority_event: Mapped[Optional["PriorityEvent"]] = relationship(
        "PriorityEvent",
        back_populates="notifications",
    )