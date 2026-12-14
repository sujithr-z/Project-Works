-- database/schema/schema.sql

-- ============================================================
-- Crop Health Surveillance and Early Warning Platform V1.1
-- PostgreSQL + PostGIS canonical schema
--
-- Dependency order:
-- farmer
--   -> field
--      -> observation
--      -> weather_observation
--         -> priority_event
--            -> expert_validation
--            -> notification
-- ============================================================

CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS pgcrypto;


-- ============================================================
-- 1. FARMER
-- ============================================================

CREATE TABLE farmer (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    phone_number VARCHAR(20) NOT NULL UNIQUE,

    name VARCHAR(120) NOT NULL,

    preferred_language VARCHAR(5) NOT NULL DEFAULT 'en',

    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT farmer_language_check
        CHECK (
            preferred_language IN ('en', 'hi', 'mr')
        )
);


-- ============================================================
-- 2. FIELD
-- ============================================================

CREATE TABLE field (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    farmer_id UUID NOT NULL,

    name VARCHAR(120) NOT NULL,

    location GEOMETRY(Point, 4326) NOT NULL,

    boundary GEOMETRY(Polygon, 4326),

    crop_id VARCHAR(100),

    crop_name VARCHAR(120),

    variety VARCHAR(120),

    planting_date DATE,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT fk_field_farmer
        FOREIGN KEY (farmer_id)
        REFERENCES farmer(id)
        ON DELETE CASCADE,

    CONSTRAINT field_location_valid
        CHECK (
            ST_IsValid(location)
        ),

    CONSTRAINT field_boundary_valid
        CHECK (
            boundary IS NULL
            OR ST_IsValid(boundary)
        )
);


CREATE INDEX idx_field_farmer_id
    ON field (farmer_id);

CREATE INDEX idx_field_location_gist
    ON field
    USING GIST (location);

CREATE INDEX idx_field_boundary_gist
    ON field
    USING GIST (boundary);


-- ============================================================
-- 3. OBSERVATION
-- ============================================================

CREATE TABLE observation (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    field_id UUID NOT NULL,

    crop VARCHAR(120) NOT NULL,

    image_url TEXT NOT NULL,

    thumbnail_url TEXT,

    symptoms TEXT,

    location GEOMETRY(Point, 4326) NOT NULL,

    diagnosis VARCHAR(160),

    confidence DOUBLE PRECISION,

    severity VARCHAR(32),

    expert_status VARCHAR(32) NOT NULL DEFAULT 'pending',

    submitted_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT fk_observation_field
        FOREIGN KEY (field_id)
        REFERENCES field(id)
        ON DELETE CASCADE,

    CONSTRAINT observation_location_valid
        CHECK (
            ST_IsValid(location)
        ),

    CONSTRAINT observation_confidence_range
        CHECK (
            confidence IS NULL
            OR (
                confidence >= 0
                AND confidence <= 1
            )
        ),

    CONSTRAINT observation_expert_status_check
        CHECK (
            expert_status IN (
                'pending',
                'confirmed',
                'corrected',
                'rejected'
            )
        )
);


CREATE INDEX idx_observation_field_id
    ON observation (field_id);

CREATE INDEX idx_observation_location_gist
    ON observation
    USING GIST (location);

CREATE INDEX idx_observation_submitted_at
    ON observation (submitted_at DESC);

CREATE INDEX idx_observation_expert_status
    ON observation (expert_status);


-- ============================================================
-- 4. WEATHER OBSERVATION
-- ============================================================

CREATE TABLE weather_observation (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    field_id UUID,

    location GEOMETRY(Point, 4326) NOT NULL,

    observed_at TIMESTAMPTZ NOT NULL,

    temperature_c DOUBLE PRECISION,

    relative_humidity DOUBLE PRECISION,

    rainfall_mm DOUBLE PRECISION,

    wind_speed_mps DOUBLE PRECISION,

    leaf_wetness BOOLEAN,

    source VARCHAR(80) NOT NULL,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT fk_weather_field
        FOREIGN KEY (field_id)
        REFERENCES field(id)
        ON DELETE SET NULL,

    CONSTRAINT weather_location_valid
        CHECK (
            ST_IsValid(location)
        ),

    CONSTRAINT weather_humidity_range
        CHECK (
            relative_humidity IS NULL
            OR (
                relative_humidity >= 0
                AND relative_humidity <= 100
            )
        ),

    CONSTRAINT weather_rainfall_nonnegative
        CHECK (
            rainfall_mm IS NULL
            OR rainfall_mm >= 0
        ),

    CONSTRAINT weather_wind_nonnegative
        CHECK (
            wind_speed_mps IS NULL
            OR wind_speed_mps >= 0
        )
);


CREATE INDEX idx_weather_field_id
    ON weather_observation (field_id);

CREATE INDEX idx_weather_location_gist
    ON weather_observation
    USING GIST (location);

CREATE INDEX idx_weather_observed_at
    ON weather_observation (observed_at DESC);


-- ============================================================
-- 5. PRIORITY EVENT
-- ============================================================

CREATE TABLE priority_event (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    observation_id UUID NOT NULL,

    event_type VARCHAR(40) NOT NULL,

    risk_score DOUBLE PRECISION NOT NULL,

    spatial_score DOUBLE PRECISION,

    weather_score DOUBLE PRECISION,

    confidence_score DOUBLE PRECISION,

    severity_score DOUBLE PRECISION,

    case_count INTEGER NOT NULL DEFAULT 1,

    radius_km DOUBLE PRECISION,

    window_days INTEGER,

    location GEOMETRY(Point, 4326) NOT NULL,

    status VARCHAR(24) NOT NULL DEFAULT 'active',

    detected_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    resolved_at TIMESTAMPTZ,

    CONSTRAINT fk_priority_event_observation
        FOREIGN KEY (observation_id)
        REFERENCES observation(id)
        ON DELETE CASCADE,

    CONSTRAINT priority_risk_range
        CHECK (
            risk_score >= 0
            AND risk_score <= 1
        ),

    CONSTRAINT priority_case_count_positive
        CHECK (
            case_count > 0
        ),

    CONSTRAINT priority_radius_positive
        CHECK (
            radius_km IS NULL
            OR radius_km > 0
        ),

    CONSTRAINT priority_window_positive
        CHECK (
            window_days IS NULL
            OR window_days > 0
        ),

    CONSTRAINT priority_status_check
        CHECK (
            status IN (
                'active',
                'resolved',
                'dismissed'
            )
        )
);


CREATE INDEX idx_priority_event_observation
    ON priority_event (observation_id);

CREATE INDEX idx_priority_event_status
    ON priority_event (status);

CREATE INDEX idx_priority_event_location_gist
    ON priority_event
    USING GIST (location);

CREATE INDEX idx_priority_event_detected_at
    ON priority_event (detected_at DESC);


-- ============================================================
-- 6. EXPERT VALIDATION
-- ============================================================

CREATE TABLE expert_validation (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    observation_id UUID NOT NULL,

    expert_id UUID NOT NULL,

    decision VARCHAR(32) NOT NULL,

    corrected_diagnosis VARCHAR(160),

    comments TEXT,

    validated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT fk_expert_validation_observation
        FOREIGN KEY (observation_id)
        REFERENCES observation(id)
        ON DELETE CASCADE,

    CONSTRAINT expert_decision_check
        CHECK (
            decision IN (
                'confirmed',
                'corrected',
                'rejected'
            )
        )
);


CREATE INDEX idx_expert_validation_observation
    ON expert_validation (observation_id);

CREATE INDEX idx_expert_validation_expert
    ON expert_validation (expert_id);

CREATE INDEX idx_expert_validation_validated_at
    ON expert_validation (validated_at DESC);


-- ============================================================
-- 7. NOTIFICATION
-- ============================================================

CREATE TABLE notification (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    farmer_id UUID NOT NULL,

    priority_event_id UUID,

    channel VARCHAR(20) NOT NULL,

    title VARCHAR(200) NOT NULL,

    message TEXT NOT NULL,

    audio_url TEXT,

    status VARCHAR(24) NOT NULL DEFAULT 'pending',

    sent_at TIMESTAMPTZ,

    delivered_at TIMESTAMPTZ,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT fk_notification_farmer
        FOREIGN KEY (farmer_id)
        REFERENCES farmer(id)
        ON DELETE CASCADE,

    CONSTRAINT fk_notification_priority_event
        FOREIGN KEY (priority_event_id)
        REFERENCES priority_event(id)
        ON DELETE SET NULL,

    CONSTRAINT notification_channel_check
        CHECK (
            channel IN (
                'push',
                'sms',
                'ivr'
            )
        ),

    CONSTRAINT notification_status_check
        CHECK (
            status IN (
                'pending',
                'sent',
                'delivered',
                'failed'
            )
        )
);


CREATE INDEX idx_notification_farmer
    ON notification (farmer_id);

CREATE INDEX idx_notification_priority_event
    ON notification (priority_event_id);

CREATE INDEX idx_notification_status
    ON notification (status);

CREATE INDEX idx_notification_created_at
    ON notification (created_at DESC);