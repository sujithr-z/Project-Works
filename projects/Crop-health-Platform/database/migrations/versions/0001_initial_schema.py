"""Initial Crop Health Surveillance and Early Warning Platform V1.1 schema.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-08-30
"""

from alembic import op
import sqlalchemy as sa
from geoalchemy2 import Geometry


# ---------------------------------------------------------------------------
# Alembic revision identifiers
# ---------------------------------------------------------------------------

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


# ===========================================================================
# UPGRADE
# ===========================================================================

def upgrade() -> None:
    # -----------------------------------------------------------------------
    # PostgreSQL extensions
    # -----------------------------------------------------------------------

    op.execute(
        "CREATE EXTENSION IF NOT EXISTS postgis"
    )

    op.execute(
        "CREATE EXTENSION IF NOT EXISTS pgcrypto"
    )

    # =======================================================================
    # 1. FARMER
    # =======================================================================

    op.create_table(
        "farmer",

        sa.Column(
            "id",
            sa.UUID(),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),

        sa.Column(
            "phone_number",
            sa.String(length=20),
            nullable=False,
        ),

        sa.Column(
            "name",
            sa.String(length=120),
            nullable=False,
        ),

        sa.Column(
            "preferred_language",
            sa.String(length=5),
            nullable=False,
            server_default=sa.text("'en'"),
        ),

        sa.Column(
            "is_active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("TRUE"),
        ),

        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),

        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),

        sa.PrimaryKeyConstraint(
            "id",
        ),

        sa.UniqueConstraint(
            "phone_number",
        ),

        sa.CheckConstraint(
            "preferred_language IN ('en', 'hi', 'mr')",
            name="farmer_language_check",
        ),
    )

    # =======================================================================
    # 2. FIELD
    # =======================================================================

    op.create_table(
        "field",

        sa.Column(
            "id",
            sa.UUID(),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),

        sa.Column(
            "farmer_id",
            sa.UUID(),
            nullable=False,
        ),

        sa.Column(
            "name",
            sa.String(length=120),
            nullable=False,
        ),

        sa.Column(
            "location",
            Geometry(
                geometry_type="POINT",
                srid=4326,
            ),
            nullable=False,
        ),

        sa.Column(
            "boundary",
            Geometry(
                geometry_type="POLYGON",
                srid=4326,
            ),
            nullable=True,
        ),

        sa.Column(
            "crop_id",
            sa.String(length=100),
            nullable=True,
        ),

        sa.Column(
            "crop_name",
            sa.String(length=120),
            nullable=True,
        ),

        sa.Column(
            "variety",
            sa.String(length=120),
            nullable=True,
        ),

        sa.Column(
            "planting_date",
            sa.Date(),
            nullable=True,
        ),

        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),

        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),

        sa.PrimaryKeyConstraint(
            "id",
        ),

        sa.ForeignKeyConstraint(
            ["farmer_id"],
            ["farmer.id"],
            name="fk_field_farmer",
            ondelete="CASCADE",
        ),

        sa.CheckConstraint(
            "ST_IsValid(location)",
            name="field_location_valid",
        ),

        sa.CheckConstraint(
            "boundary IS NULL OR ST_IsValid(boundary)",
            name="field_boundary_valid",
        ),
    )

    # =======================================================================
    # 3. OBSERVATION
    # =======================================================================

    op.create_table(
        "observation",

        sa.Column(
            "id",
            sa.UUID(),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),

        sa.Column(
            "field_id",
            sa.UUID(),
            nullable=False,
        ),

        sa.Column(
            "crop",
            sa.String(length=120),
            nullable=False,
        ),

        sa.Column(
            "image_url",
            sa.Text(),
            nullable=False,
        ),

        sa.Column(
            "thumbnail_url",
            sa.Text(),
            nullable=True,
        ),

        sa.Column(
            "symptoms",
            sa.Text(),
            nullable=True,
        ),

        sa.Column(
            "location",
            Geometry(
                geometry_type="POINT",
                srid=4326,
            ),
            nullable=False,
        ),

        sa.Column(
            "diagnosis",
            sa.String(length=160),
            nullable=True,
        ),

        sa.Column(
            "confidence",
            sa.Float(),
            nullable=True,
        ),

        sa.Column(
            "severity",
            sa.String(length=32),
            nullable=True,
        ),

        sa.Column(
            "expert_status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'pending'"),
        ),

        sa.Column(
            "submitted_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),

        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),

        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),

        sa.PrimaryKeyConstraint(
            "id",
        ),

        sa.ForeignKeyConstraint(
            ["field_id"],
            ["field.id"],
            name="fk_observation_field",
            ondelete="CASCADE",
        ),

        sa.CheckConstraint(
            "ST_IsValid(location)",
            name="observation_location_valid",
        ),

        sa.CheckConstraint(
            """
            confidence IS NULL
            OR (
                confidence >= 0
                AND confidence <= 1
            )
            """,
            name="observation_confidence_range",
        ),

        sa.CheckConstraint(
            """
            expert_status IN (
                'pending',
                'confirmed',
                'corrected',
                'rejected'
            )
            """,
            name="observation_expert_status_check",
        ),
    )

    # =======================================================================
    # 4. WEATHER OBSERVATION
    # =======================================================================

    op.create_table(
        "weather_observation",

        sa.Column(
            "id",
            sa.UUID(),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),

        sa.Column(
            "field_id",
            sa.UUID(),
            nullable=True,
        ),

        sa.Column(
            "location",
            Geometry(
                geometry_type="POINT",
                srid=4326,
            ),
            nullable=False,
        ),

        sa.Column(
            "observed_at",
            sa.DateTime(timezone=True),
            nullable=False,
        ),

        sa.Column(
            "temperature_c",
            sa.Float(),
            nullable=True,
        ),

        sa.Column(
            "relative_humidity",
            sa.Float(),
            nullable=True,
        ),

        sa.Column(
            "rainfall_mm",
            sa.Float(),
            nullable=True,
        ),

        sa.Column(
            "wind_speed_mps",
            sa.Float(),
            nullable=True,
        ),

        # schema.sql: BOOLEAN
        sa.Column(
            "leaf_wetness",
            sa.Boolean(),
            nullable=True,
        ),

        sa.Column(
            "source",
            sa.String(length=80),
            nullable=False,
        ),

        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),

        sa.PrimaryKeyConstraint(
            "id",
        ),

        sa.ForeignKeyConstraint(
            ["field_id"],
            ["field.id"],
            name="fk_weather_field",
            ondelete="SET NULL",
        ),

        sa.CheckConstraint(
            "ST_IsValid(location)",
            name="weather_location_valid",
        ),

        sa.CheckConstraint(
            """
            relative_humidity IS NULL
            OR (
                relative_humidity >= 0
                AND relative_humidity <= 100
            )
            """,
            name="weather_humidity_range",
        ),

        sa.CheckConstraint(
            """
            rainfall_mm IS NULL
            OR rainfall_mm >= 0
            """,
            name="weather_rainfall_nonnegative",
        ),

        sa.CheckConstraint(
            """
            wind_speed_mps IS NULL
            OR wind_speed_mps >= 0
            """,
            name="weather_wind_nonnegative",
        ),
    )

    # =======================================================================
    # 5. PRIORITY EVENT
    # =======================================================================

    op.create_table(
        "priority_event",

        sa.Column(
            "id",
            sa.UUID(),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),

        # schema.sql: NOT NULL + ON DELETE CASCADE
        sa.Column(
            "observation_id",
            sa.UUID(),
            nullable=False,
        ),

        sa.Column(
            "event_type",
            sa.String(length=40),
            nullable=False,
        ),

        sa.Column(
            "risk_score",
            sa.Float(),
            nullable=False,
        ),

        sa.Column(
            "spatial_score",
            sa.Float(),
            nullable=True,
        ),

        sa.Column(
            "weather_score",
            sa.Float(),
            nullable=True,
        ),

        sa.Column(
            "confidence_score",
            sa.Float(),
            nullable=True,
        ),

        sa.Column(
            "severity_score",
            sa.Float(),
            nullable=True,
        ),

        sa.Column(
            "case_count",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("1"),
        ),

        sa.Column(
            "radius_km",
            sa.Float(),
            nullable=True,
        ),

        sa.Column(
            "window_days",
            sa.Integer(),
            nullable=True,
        ),

        sa.Column(
            "location",
            Geometry(
                geometry_type="POINT",
                srid=4326,
            ),
            nullable=False,
        ),

        sa.Column(
            "status",
            sa.String(length=24),
            nullable=False,
            server_default=sa.text("'active'"),
        ),

        sa.Column(
            "detected_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),

        sa.Column(
            "resolved_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),

        sa.PrimaryKeyConstraint(
            "id",
        ),

        sa.ForeignKeyConstraint(
            ["observation_id"],
            ["observation.id"],
            name="fk_priority_event_observation",
            ondelete="CASCADE",
        ),

        sa.CheckConstraint(
            """
            risk_score >= 0
            AND risk_score <= 1
            """,
            name="priority_risk_range",
        ),

        sa.CheckConstraint(
            "case_count > 0",
            name="priority_case_count_positive",
        ),

        sa.CheckConstraint(
            """
            radius_km IS NULL
            OR radius_km > 0
            """,
            name="priority_radius_positive",
        ),

        sa.CheckConstraint(
            """
            window_days IS NULL
            OR window_days > 0
            """,
            name="priority_window_positive",
        ),

        sa.CheckConstraint(
            """
            status IN (
                'active',
                'resolved',
                'dismissed'
            )
            """,
            name="priority_status_check",
        ),
    )

    # =======================================================================
    # 6. EXPERT VALIDATION
    # =======================================================================

    op.create_table(
        "expert_validation",

        sa.Column(
            "id",
            sa.UUID(),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),

        sa.Column(
            "observation_id",
            sa.UUID(),
            nullable=False,
        ),

        sa.Column(
            "expert_id",
            sa.UUID(),
            nullable=False,
        ),

        sa.Column(
            "decision",
            sa.String(length=32),
            nullable=False,
        ),

        sa.Column(
            "corrected_diagnosis",
            sa.String(length=160),
            nullable=True,
        ),

        sa.Column(
            "comments",
            sa.Text(),
            nullable=True,
        ),

        sa.Column(
            "validated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),

        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),

        sa.PrimaryKeyConstraint(
            "id",
        ),

        sa.ForeignKeyConstraint(
            ["observation_id"],
            ["observation.id"],
            name="fk_expert_validation_observation",
            ondelete="CASCADE",
        ),

        sa.CheckConstraint(
            """
            decision IN (
                'confirmed',
                'corrected',
                'rejected'
            )
            """,
            name="expert_decision_check",
        ),
    )

    # =======================================================================
    # 7. NOTIFICATION
    # =======================================================================

    op.create_table(
        "notification",

        sa.Column(
            "id",
            sa.UUID(),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),

        sa.Column(
            "farmer_id",
            sa.UUID(),
            nullable=False,
        ),

        sa.Column(
            "priority_event_id",
            sa.UUID(),
            nullable=True,
        ),

        sa.Column(
            "channel",
            sa.String(length=20),
            nullable=False,
        ),

        sa.Column(
            "title",
            sa.String(length=200),
            nullable=False,
        ),

        sa.Column(
            "message",
            sa.Text(),
            nullable=False,
        ),

        sa.Column(
            "audio_url",
            sa.Text(),
            nullable=True,
        ),

        sa.Column(
            "status",
            sa.String(length=24),
            nullable=False,
            server_default=sa.text("'pending'"),
        ),

        sa.Column(
            "sent_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),

        sa.Column(
            "delivered_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),

        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),

        sa.PrimaryKeyConstraint(
            "id",
        ),

        sa.ForeignKeyConstraint(
            ["farmer_id"],
            ["farmer.id"],
            name="fk_notification_farmer",
            ondelete="CASCADE",
        ),

        sa.ForeignKeyConstraint(
            ["priority_event_id"],
            ["priority_event.id"],
            name="fk_notification_priority_event",
            ondelete="SET NULL",
        ),

        sa.CheckConstraint(
            """
            channel IN (
                'push',
                'sms',
                'ivr'
            )
            """,
            name="notification_channel_check",
        ),

        sa.CheckConstraint(
            """
            status IN (
                'pending',
                'sent',
                'delivered',
                'failed'
            )
            """,
            name="notification_status_check",
        ),
    )

    # =======================================================================
    # INDEXES
    # =======================================================================

    # -----------------------------------------------------------------------
    # FIELD
    # -----------------------------------------------------------------------

    op.create_index(
        "idx_field_farmer_id",
        "field",
        ["farmer_id"],
    )

    op.create_index(
        "idx_field_location_gist",
        "field",
        ["location"],
        postgresql_using="gist",
    )

    op.create_index(
        "idx_field_boundary_gist",
        "field",
        ["boundary"],
        postgresql_using="gist",
    )

    # -----------------------------------------------------------------------
    # OBSERVATION
    # -----------------------------------------------------------------------

    op.create_index(
        "idx_observation_field_id",
        "observation",
        ["field_id"],
    )

    op.create_index(
        "idx_observation_location_gist",
        "observation",
        ["location"],
        postgresql_using="gist",
    )

    # DESC ordering — matches schema.sql
    op.create_index(
        "idx_observation_submitted_at",
        "observation",
        [sa.text("submitted_at DESC")],
    )

    op.create_index(
        "idx_observation_expert_status",
        "observation",
        ["expert_status"],
    )

    # -----------------------------------------------------------------------
    # WEATHER OBSERVATION
    # -----------------------------------------------------------------------

    op.create_index(
        "idx_weather_field_id",
        "weather_observation",
        ["field_id"],
    )

    op.create_index(
        "idx_weather_location_gist",
        "weather_observation",
        ["location"],
        postgresql_using="gist",
    )

    # DESC ordering — matches schema.sql
    op.create_index(
        "idx_weather_observed_at",
        "weather_observation",
        [sa.text("observed_at DESC")],
    )

    # -----------------------------------------------------------------------
    # PRIORITY EVENT
    # -----------------------------------------------------------------------

    op.create_index(
        "idx_priority_event_observation",
        "priority_event",
        ["observation_id"],
    )

    op.create_index(
        "idx_priority_event_status",
        "priority_event",
        ["status"],
    )

    op.create_index(
        "idx_priority_event_location_gist",
        "priority_event",
        ["location"],
        postgresql_using="gist",
    )

    # DESC ordering — matches schema.sql
    op.create_index(
        "idx_priority_event_detected_at",
        "priority_event",
        [sa.text("detected_at DESC")],
    )

    # -----------------------------------------------------------------------
    # EXPERT VALIDATION
    # -----------------------------------------------------------------------

    op.create_index(
        "idx_expert_validation_observation",
        "expert_validation",
        ["observation_id"],
    )

    op.create_index(
        "idx_expert_validation_expert",
        "expert_validation",
        ["expert_id"],
    )

    op.create_index(
        "idx_expert_validation_validated_at",
        "expert_validation",
        [sa.text("validated_at DESC")],
    )

    # -----------------------------------------------------------------------
    # NOTIFICATION
    # -----------------------------------------------------------------------

    op.create_index(
        "idx_notification_farmer",
        "notification",
        ["farmer_id"],
    )

    op.create_index(
        "idx_notification_priority_event",
        "notification",
        ["priority_event_id"],
    )

    op.create_index(
        "idx_notification_status",
        "notification",
        ["status"],
    )

    # DESC ordering — matches schema.sql
    op.create_index(
        "idx_notification_created_at",
        "notification",
        [sa.text("created_at DESC")],
    )


# ===========================================================================
# DOWNGRADE
# ===========================================================================

def downgrade() -> None:

    # =======================================================================
    # Drop indexes
    # =======================================================================

    # -----------------------------------------------------------------------
    # notification
    # -----------------------------------------------------------------------

    op.drop_index(
        "idx_notification_created_at",
        table_name="notification",
    )

    op.drop_index(
        "idx_notification_status",
        table_name="notification",
    )

    op.drop_index(
        "idx_notification_priority_event",
        table_name="notification",
    )

    op.drop_index(
        "idx_notification_farmer",
        table_name="notification",
    )

    # -----------------------------------------------------------------------
    # expert_validation
    # -----------------------------------------------------------------------

    op.drop_index(
        "idx_expert_validation_validated_at",
        table_name="expert_validation",
    )

    op.drop_index(
        "idx_expert_validation_expert",
        table_name="expert_validation",
    )

    op.drop_index(
        "idx_expert_validation_observation",
        table_name="expert_validation",
    )

    # -----------------------------------------------------------------------
    # priority_event
    # -----------------------------------------------------------------------

    op.drop_index(
        "idx_priority_event_detected_at",
        table_name="priority_event",
    )

    op.drop_index(
        "idx_priority_event_location_gist",
        table_name="priority_event",
    )

    op.drop_index(
        "idx_priority_event_status",
        table_name="priority_event",
    )

    op.drop_index(
        "idx_priority_event_observation",
        table_name="priority_event",
    )

    # -----------------------------------------------------------------------
    # weather_observation
    # -----------------------------------------------------------------------

    op.drop_index(
        "idx_weather_observed_at",
        table_name="weather_observation",
    )

    op.drop_index(
        "idx_weather_location_gist",
        table_name="weather_observation",
    )

    op.drop_index(
        "idx_weather_field_id",
        table_name="weather_observation",
    )

    # -----------------------------------------------------------------------
    # observation
    # -----------------------------------------------------------------------

    op.drop_index(
        "idx_observation_expert_status",
        table_name="observation",
    )

    op.drop_index(
        "idx_observation_submitted_at",
        table_name="observation",
    )

    op.drop_index(
        "idx_observation_location_gist",
        table_name="observation",
    )

    op.drop_index(
        "idx_observation_field_id",
        table_name="observation",
    )

    # -----------------------------------------------------------------------
    # field
    # -----------------------------------------------------------------------

    op.drop_index(
        "idx_field_boundary_gist",
        table_name="field",
    )

    op.drop_index(
        "idx_field_location_gist",
        table_name="field",
    )

    op.drop_index(
        "idx_field_farmer_id",
        table_name="field",
    )

    # =======================================================================
    # Drop tables in reverse dependency order
    # =======================================================================

    op.drop_table("notification")

    op.drop_table("expert_validation")

    op.drop_table("priority_event")

    op.drop_table("weather_observation")

    op.drop_table("observation")

    op.drop_table("field")

    op.drop_table("farmer")

    # =======================================================================
    # Drop extensions
    # =======================================================================

    op.execute(
        "DROP EXTENSION IF EXISTS postgis"
    )

    op.execute(
        "DROP EXTENSION IF EXISTS pgcrypto"
    )