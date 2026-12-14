# CROP-HEALTH-PLATFORM V1.1 - Comprehensive Project Analysis

## Executive Summary

**CROP-HEALTH-PLATFORM** is an enterprise-grade AI-powered crop disease detection and surveillance system designed for smallholder farmers in India. It combines computer vision (YOLOv8s), geospatial analysis (PostGIS), expert validation workflow, and multi-channel communication to enable real-time crop health monitoring and outbreak prevention.

**Version**: 1.1.0  
**Platform Type**: Full-stack web application with embedded AI/ML  
**Target Users**: Farmers, Agricultural Experts, Officials  
**Supported Languages**: English, Hindi, Marathi  

---

## 1. Architecture Overview

### 1.1 System Architecture Diagram

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│  Farmer App     │     │ Official Dash   │     │   FastAPI       │
│  (React + Vite) │────▶│  (React + Vite) │────▶│   Backend       │
│  Port: 5173     │     │  Port: 5174     │     │   Port: 8000    │
└─────────────────┘     └─────────────────┘     └────────┬────────┘
                                                          │
                       ┌──────────────────────────────────┼────────────────┐
                       │                                  │                │
                       ▼                                  ▼                ▼
              ┌──────────────┐                   ┌──────────────┐  ┌──────────────┐
              │ PostgreSQL   │                   │  YOLOv8s AI  │  │ Surveillance │
              │ + PostGIS    │                   │  Model       │  │  Monitor     │
              │ Port: 5432   │                   │  (CPU/GPU)   │  │  (Embedded)   │
              └──────────────┘                   └──────────────┘  └──────────────┘
                       │
                       ▼
              ┌──────────────┐
              │ External     │
              │ Services     │
              │ (Twilio SMS, │
              │  Google TTS, │
              │  Weather API)│
              └──────────────┘
```

### 1.2 Key Architectural Principles

- **Layered Architecture**: Clear separation between API routes, services, models, and schemas
- **Async/Await**: FastAPI with async task execution for non-blocking operations
- **Decoupled Subsystems**: AI, surveillance, advisory, and communication systems are loosely coupled
- **Background Processing**: Surveillance monitor runs as an asyncio task independent of HTTP requests
- **Lazy Loading**: AI pipeline imports deferred to prevent torch dependency on core application startup
- **Database-First Design**: PostGIS-enabled PostgreSQL as single source of truth
- **Containerized**: Docker/Docker-Compose for consistent deployment across environments

---

## 2. Core Technology Stack

### Backend
- **Framework**: FastAPI 0.104.1 (Python async web framework)
- **Runtime**: Uvicorn 0.24.0 (ASGI server)
- **Language**: Python 3.10+
- **ORM**: SQLAlchemy 2.0.23 with GeoAlchemy2 for PostGIS support
- **Database Migrations**: Alembic 1.13.0

### Database
- **Primary DB**: PostgreSQL 15 with PostGIS 3.4
- **Connection Pooling**: SQLAlchemy connection pooling
- **Geographic Support**: PostGIS for spatial clustering and distance calculations

### AI/ML
- **Computer Vision Model**: YOLOv8s (object detection)
- **Deep Learning Framework**: PyTorch 2.2.2 (CPU/GPU compatible)
- **Image Processing**: OpenCV 4.8.1, NumPy 1.26.2, Pillow 10.1.0
- **Model Hub**: Ultralytics 8.0.207 for YOLOv8 inference

### Frontend Applications
- **Framework**: React 18.3.1 with Vite 8.2.2
- **Styling**: Tailwind CSS 3.4.3
- **Routing**: React Router DOM 7.18.3
- **State Management**: Zustand 4.5.2 (lightweight global store)
- **i18n**: i18next + react-i18next for multilingual support

### Communication Services
- **SMS**: Twilio 8.10.0 (SMS dispatch)
- **Text-to-Speech**: Google Cloud Text-to-Speech 2.14.1 (TTS for IVR calls)
- **IVR/Call**: Custom IVR call client for phone-based alerts

### Task Queue (Optional)
- **Job Queue**: Celery 5.3.4 (for background monitoring)
- **Cache/Message Broker**: Redis 5.0.1

### Development & Tooling
- **Testing**: pytest 7.4.3, pytest-asyncio 0.21.1
- **HTTP Testing**: httpx 0.25.2
- **Code Formatting**: black 23.12.0
- **Linting**: flake8 6.1.0
- **Import Sorting**: isort 5.13.2
- **Logging**: python-json-logger 2.0.7

### Containerization
- **Container Runtime**: Docker
- **Orchestration**: Docker Compose
- **Python Image**: python:3.11-slim (optimized base image)
- **PostgreSQL Image**: postgis/postgis:15-3.4 (pre-built PostGIS)

---

## 3. Data Model & Database Schema

### 3.1 Entity-Relationship Overview

```
farmer (1)
  ├── N fields
  |    ├── N observations
  |    └── N weather_observations
  |         └── N priority_events
  |              ├── N expert_validations
  |              └── N notifications
```

### 3.2 Core Entities

#### **1. Farmer**
- **Purpose**: Primary user entity representing an agricultural producer
- **Key Fields**:
  - `id` (UUID): Unique identifier
  - `phone_number` (VARCHAR 20, UNIQUE): Primary contact, used for authentication and SMS dispatch
  - `name` (VARCHAR 120): Farmer's full name
  - `preferred_language` (VARCHAR 5): 'en', 'hi', or 'mr' for localized advisories
  - `is_active` (BOOLEAN): Account status flag
  - `created_at`, `updated_at` (TIMESTAMPTZ): Audit timestamps

#### **2. Field**
- **Purpose**: Represents individual agricultural plots/fields belonging to a farmer
- **Key Fields**:
  - `id` (UUID): Unique field identifier
  - `farmer_id` (UUID, FK): Reference to parent farmer (CASCADE delete)
  - `name` (VARCHAR 120): Field identifier (e.g., "North Plot", "Wheat Field 2")
  - `location` (GEOMETRY Point, SRID 4326): Centroid geographic point for spatial queries
  - `boundary` (GEOMETRY Polygon, SRID 4326): Optional field boundary for precise geospatial analysis
  - `crop_id` (VARCHAR 100): Standardized crop identifier
  - `crop_name` (VARCHAR 120): Crop common name (e.g., "Rice", "Wheat", "Mango")
  - `variety` (VARCHAR 120): Crop variety (e.g., "Basmati", "IR64")
  - `planting_date` (DATE): Crop lifecycle tracking
  - `created_at`, `updated_at` (TIMESTAMPTZ): Audit timestamps

#### **3. Observation**
- **Purpose**: Central entity for individual farmer-submitted crop health reports
- **Key Fields**:
  - `id` (UUID): Pre-generated by application for image coordination
  - `field_id` (UUID, FK): Parent field reference (CASCADE delete)
  - `image_filename` (VARCHAR 300): S3/local storage path reference
  - `image_hash` (VARCHAR 64, UNIQUE, NOT NULL): SHA-256 hash for deduplication
  - `ai_diagnosis` (VARCHAR 100): YOLOv8s predicted disease class (e.g., "Leaf_Spot", "No_Disease")
  - `ai_confidence` (FLOAT [0-1]): Model confidence score from YOLO
  - `ai_bounding_boxes` (JSONB): Serialized bounding box coordinates and class scores
  - `ai_coverage_percent` (FLOAT): Estimated % of leaf coverage affected
  - `ai_severity_score` (FLOAT [0-1]): Composite severity from coverage + confidence
  - `submitted_at` (TIMESTAMPTZ): When farmer captured the image
  - `created_at` (TIMESTAMPTZ): Server timestamp

#### **4. Weather Observation**
- **Purpose**: Environmental context for disease risk assessment
- **Key Fields**:
  - `id` (UUID): Unique weather record
  - `field_id` (UUID, FK): Associated field
  - `temperature_celsius` (FLOAT): Ambient temperature
  - `humidity_percent` (FLOAT [0-100]): Relative humidity (primary disease driver)
  - `rainfall_mm` (FLOAT): Recent precipitation
  - `wind_speed_kmh` (FLOAT): Wind speed
  - `source` (VARCHAR 20): 'api' (real-time) or 'baseline' (fallback historical data)
  - `recorded_at` (TIMESTAMPTZ): Observation timestamp

#### **5. Priority Event** (Surveillance Alert)
- **Purpose**: Triggered surveillance alert representing a potential outbreak
- **Key Fields**:
  - `id` (UUID): Alert identifier
  - `event_type` (VARCHAR 20): 'disease_outbreak', 'weather_anomaly', etc.
  - `diagnosis` (VARCHAR 100): Confirmed disease class
  - `status` (VARCHAR 20): 'active', 'resolved', 'dismissed'
  - `severity_level` (VARCHAR 20): 'low', 'medium', 'high', 'critical'
  - `prototype_spatial_risk_score` (FLOAT): GIS-derived prototype risk metric
  - `confidence_score` (FLOAT [0-1]): Combined AI + expert confidence
  - `affected_fields_count` (INT): Number of fields in spatial cluster
  - `observation_count` (INT): Detections in this cluster
  - `cluster_center` (GEOMETRY Point): Centroid of outbreak cluster
  - `cluster_radius_meters` (FLOAT): DBSCAN cluster radius
  - `triggered_at` (TIMESTAMPTZ): Alert creation time
  - `resolved_at` (TIMESTAMPTZ, NULL): When dismissed/resolved

#### **6. Expert Validation**
- **Purpose**: Official agricultural expert's validation decision on observations
- **Key Fields**:
  - `id` (UUID): Validation record ID
  - `priority_event_id` (UUID, FK): Associated alert
  - `observation_id` (UUID, FK): Validated observation
  - `expert_diagnosis` (VARCHAR 100): Expert's confirmed disease class
  - `status` (VARCHAR 20): 'pending', 'confirmed', 'rejected', 'needs_more_data'
  - `confidence_score` (FLOAT [0-1]): Expert confidence override
  - `notes` (TEXT): Expert-provided clinical notes
  - `validated_at` (TIMESTAMPTZ): Expert decision timestamp
  - `validator_id` (VARCHAR 50): Expert identifier

#### **7. Notification**
- **Purpose**: Audit log of all outbound farmer communications
- **Key Fields**:
  - `id` (UUID): Notification record
  - `farmer_id` (UUID, FK): Recipient farmer
  - `priority_event_id` (UUID, FK): Triggered alert reference
  - `channel` (VARCHAR 20): 'sms', 'tts', 'app_push'
  - `status` (VARCHAR 20): 'pending', 'sent', 'failed'
  - `message_content` (TEXT): Localized advisory message
  - `sent_at` (TIMESTAMPTZ): Delivery timestamp
  - `external_provider_id` (VARCHAR 100): Twilio SID or provider reference

---

## 4. Core Subsystems & Components

### 4.1 Backend API Subsystems

#### **A. Observation Pipeline** (`backend/services/observation_service.py`)
```
Farmer Image Submission
    │
    ▼
[1] Field Validation ──── Verify field exists & belongs to farmer
    │
    ▼
[2] Image Persistence ─── Store image, generate observation_id
    │
    ▼
[3] AI Analysis ───────── Invoke YOLOv8s model via ai/image_detection/service.py
    │                     Returns: diagnosis, confidence, bounding_boxes, severity
    ▼
[4] DB Persistence ────── Write observation record
    │
    ▼
[5] Response Enrichment ─ Add disease metadata (symptoms, spread risk, etc.)
    │
    ▼
Farmer Receives Diagnosis
```

**Key Entry Point**: `create_observation(session, farmer_id, field_id, image_bytes)`

**Responsibilities**:
- Validates farmer ownership of field
- Delegates image storage to `image_storage.py`
- Lazy-loads AI pipeline to avoid torch import overhead
- Enriches response with disease taxonomy from knowledge base
- Creates observation record for surveillance pipeline

**Error Handling**: Custom exceptions for missing fields, image storage failures, unknown diseases

---

#### **B. AI Vision Pipeline** (`ai/image_detection/service.py`)

**Four-Stage Processing**:

1. **Quality Gate** (`preprocessing/quality_gate.py`)
   - Validates image sharpness using Laplacian variance
   - Rejects blurry/low-quality images as 'rejected' result (not an exception)
   - Configurable quality threshold

2. **Inference** (`inference/detector.py`)
   - Runs YOLOv8s model on preprocessed image
   - Returns detected objects with class labels and confidence scores
   - Handles zero detections gracefully

3. **Postprocessing** (`postprocessing/postprocessor.py`)
   - Calculates bounding box coverage percentage
   - Derives composite severity score from coverage + confidence
   - Validates detected classes against knowledge base

4. **Knowledge Base Lookup** (`postprocessing/knowledge_base.py`)
   - Retrieves disease metadata (symptoms, spread vectors, high-risk weather conditions)
   - Pure-data module, safe to import without torch
   - Raises `UnknownDiseaseClassError` on model drift

**Entry Point**: `analyze_image(image_bytes: bytes) → dict`

**Output Structure**:
```python
{
    "status": "analyzed" | "rejected" | "no_detection",
    "diagnosis": "Leaf_Spot",  # or None if rejected/no detection
    "confidence": 0.92,
    "bounding_boxes": [...],
    "coverage_percent": 35.5,
    "severity_score": 0.75,
    "disease_metadata": {
        "common_name": "Early Blight",
        "symptoms": [...],
        "spread_vectors": [...],
        "high_risk_conditions": {...}
    }
}
```

---

#### **C. Surveillance Monitor** (`surveillance/aggregation/monitor.py`)

**Purpose**: Background async process detecting disease outbreaks via spatial clustering

**Execution Model**: 
- Runs as asyncio task in FastAPI lifespan
- Periodic polling (configurable interval)
- No HTTP request dependency

**Workflow**:

```
[Runs Every N seconds]
    │
    ▼
[1] Load Recent Observations ─ Fetch unprocessed observations (last 24-48h)
    │
    ▼
[2] Spatial Clustering ──────── PostGIS DBSCAN on observation locations
    │                           Groups nearby detections of same disease
    ▼
[3] Risk Aggregation ───────── Calculate prototype_spatial_risk_score:
    │                           • Distance-based density
    │                           • Humidity from weather observations
    │                           • Mean AI confidence
    ▼
[4] Threshold Detection ────── Compare against risk thresholds
    │
    ▼
[5] Alert Creation ────────── Create priority_event records if threshold exceeded
    │
    ▼
[6] Notification Dispatch ──── Trigger alert_dispatch_service for farmer/expert alerts
    │
    ▼
[7] Mark Processed ────────── Flag observations as included in monitoring cycle
```

**Key Functions**:
- `detect_clusters()`: PostGIS DBSCAN clustering
- `calculate_prototype_spatial_risk_score()`: Prototype epidemiological metric
- `trigger_alerts()`: Creates priority_event records

---

#### **D. Expert Validation Workflow** (`expert_validation/`, `backend/services/expert_service.py`)

**Review Queue** (`expert_validation/review_queue.py`):
- Queries observations awaiting expert review
- Scopes by assigned expert, geographic region, or disease type
- Priority ordering by risk score and time

**Validation Recording** (`expert_validation/validation_recorder.py`):
- Records expert decision (confirmed/rejected/needs_more_data)
- Persists validation reason and notes
- Updates priority_event confidence using expert override

**Backend Service Orchestrator** (`expert_service.py`):
- Composition layer between FastAPI routes and validation subsystem
- Enriches validation context with disease metadata
- Enforces transaction boundaries

**Status Transitions**:
```
observation
    │
    ├── [Awaiting Validation] ──► expert_validation (status: pending)
    │
    ├── Confirmed by Expert ────► (status: confirmed) ──► Update priority_event confidence
    │
    ├── Rejected by Expert ─────► (status: rejected) ──► Deprioritize alert
    │
    └── Needs More Data ────────► (status: needs_more_data) ──► Flag for observer
```

---

#### **E. Alert Dispatch Service** (`backend/services/alert_dispatch_service.py`)

**Multi-Channel Communication**:
- **SMS**: Twilio integration for farmer notifications
- **TTS/IVR**: Google Cloud TTS + custom IVR client for phone-based alerts
- **App Push**: Framework-ready (not fully implemented in V1.1)

**Workflow**:
```
priority_event triggered
    │
    ▼
[1] Compose Message ──── Invoke advisory_builder.py
    │                    Returns: farmer-facing advisory text
    ▼
[2] Localize Message ──  advisory_localizer.py applies farmer's preferred_language
    │
    ├─► SMS Channel ────► Twilio Send (rate-limited, fallback retry)
    │
    ├─► TTS Channel ────► Google Cloud TTS + IVR Call (if farmer opted in)
    │
    └─► Push Channel ──► App notification (queued)
    
    ▼
[3] Log Notification ──  Record in notification table (audit trail)
    │
    ▼
Farmer Receives Alert
```

---

#### **F. Advisory Generation** (`advisory/`)

**Three-Module Pipeline**:

1. **advisory_builder.py**
   - Composes complete advisory from observation + expert_validation
   - Resolves confidence (AI vs. expert override)
   - Fetches chemical & biological control guidance
   - Validates disease eligibility

2. **disease_advisory_map.py**
   - Maps disease class → chemical fungicide/pesticide recommendations
   - Crop-specific guidance (e.g., "Rice" vs. "Wheat")
   - Raises `UnsupportedCropError` if crop not in knowledge base

3. **bio_fungicide_guidance.py**
   - Biological control methods (beneficial insects, organic alternatives)
   - Complements chemical guidance for integrated pest management

4. **advisory_localizer.py**
   - Renders advisory text in farmer's `preferred_language`
   - Applies region-specific recommendations (rainfall, season, etc.)

**Example Output**:
```
"Early Blight detected in your Tomato field (92% confidence).
Recommended Treatment:
• Chemical: Mancozeb (2g/L) + Copper Sulfate (1g/L) spray every 7 days
• Biological: Release Trichoderma harzianum (TH) in soil
• Cultural: Remove infected leaves, improve air circulation
• Weather: Monitor humidity; disease spreads above 90% RH

Alert sent: 2024-09-02 14:35 IST"
```

---

#### **G. Geospatial Analysis** (`gis/`)

**Hotspot Detection** (`gis/hotspot/cluster_engine.py`):
- PostGIS DBSCAN clustering on observation locations
- Groups detections within `radius_meters` (default: 15km)
- Requires minimum `min_points` (default: 2) for cluster formation

**Risk Calculator** (`gis/hotspot/risk_calculator.py`):
- Computes `prototype_spatial_risk_score`:
  - Distance-weighted density (nearer observations = higher weight)
  - Humidity stress index (disease spreads in high humidity)
  - Mean AI confidence of cluster members
  - Result: [0, 1] composite risk metric

**Map Renderer** (`gis/hotspot/map_renderer.py`):
- Renders base map (satellite imagery) with disease clusters overlay
- Saves PNG visualization + JSON results
- Matplotlib non-interactive backend for headless servers

**Spatial Utilities** (`gis/spatial/`):
- **coordinate_mapper.py**: Georeferencing and projection utilities
- **distance_calculator.py**: Haversine formula for geographic distances
- **postgis_queries.py**: Raw SQL DBSCAN and proximity queries

---

#### **H. Weather Integration** (`backend/services/weather_service.py`)

**Dual-Source Strategy**:
1. **Real-Time API**: External weather service (when available)
2. **Baseline Fallback**: Hardcoded historical seasonal averages (when API unavailable)

**Environmental Risk Factors**:
- High humidity (>85%) → Disease spread window
- Recent rainfall → Leaf wetness duration
- Temperature range → Optimal pathogen growth conditions

**Used By**: Surveillance monitor for risk score calculation and alert triggering

---

### 4.2 Frontend Applications

#### **Farmer App** (`farmer-app/`, Port 5173)

**Purpose**: Mobile-first interface for smallholder farmers

**Key Screens**:
1. **LoginScreen** (`screens/LoginScreen.jsx`)
   - Phone number authentication
   - farmer_id established via SMS/OTP (backend-configurable)

2. **DiagnoseScreen** (`screens/DiagnoseScreen.jsx`)
   - Camera capture component for in-field photo submission
   - GPS location auto-capture
   - Sends image to backend `/observations/create`
   - Displays real-time AI diagnosis with confidence

3. **FieldSetupScreen** (`screens/FieldSetupScreen.jsx`)
   - Register new agricultural plots
   - Input: field name, crop type, GPS location, boundary (optional)
   - POST `/fields/create`

4. **HistoryScreen** (`screens/HistoryScreen.jsx`)
   - Timeline of submitted observations
   - Displays AI diagnosis + expert validation status
   - Sortable by date, disease, confidence

5. **AlertScreen** (`screens/AlertScreen.jsx`)
   - Real-time surveillance alerts (priority_events)
   - Shows outbreak severity, affected fields, recommended action
   - Mark as "acknowledged" or "dismiss"

**Core Components**:
- **CameraCapture.jsx**: Image capture with preview
- **GpsLocator.jsx**: GPS coordinate fetcher
- **TtsPlayer.jsx**: Audio playback for spoken advisories
- **VoiceInput.jsx**: Experimental voice-based input
- **LanguageSwitcher.jsx**: Switch between en/hi/mr
- **AlertCard.jsx**: Alert display card
- **ObservationCard.jsx**: Observation history card

**State Management** (`src/state/sessionStore.js`):
- Zustand global store
- Persists: farmer_id, session token, preferred_language
- No Redux/MobX complexity

**i18n** (`src/i18n/`):
- i18next configuration
- Translation JSON files for en/hi/mr
- Dynamic locale switching

**Styling**: Tailwind CSS with mobile-first design (max-width: md for phone frame)

**API Client**: Axios/fetch to `VITE_API_URL` (default: http://localhost:8000/api/v1)

---

#### **Official Dashboard** (`official-dashboard/`, Port 5174)

**Purpose**: Web-based interface for agricultural officials and experts

**Features**:
- Expert review queue (list of observations awaiting validation)
- Surveillance map with outbreak hotspots
- Alert management and status updates
- Farmer reporting and compliance tracking
- Regional analytics and trend reports

**Tech Stack**: Same as Farmer App (React + Vite + Tailwind + i18next)

**Expected Screens** (architecture ready, full implementation context-dependent):
- Review Queue
- Outbreak Map
- Alert Dashboard
- Regional Analytics

---

### 4.3 Communication Services

#### **SMS Client** (`communication/sms/sms_client.py`)

**Provider**: Twilio 8.10.0

**Features**:
- Phone number validation (ITU-T E.164 format: +[1-9]\d{1,14})
- Message length validation (160 char per segment)
- Lazy Twilio client initialization (fails gracefully if not configured)

**Error Handling**:
- `InvalidPhoneNumberError`: Non-E.164 format
- `MessageTooLongError`: >160 chars without compression
- `SMSProviderError`: Twilio API failures
- Automatic fallback if Twilio credentials not configured

**Template System** (`communication/sms/sms_templates.py`):
- Pre-defined message templates
- Variable interpolation (farmer name, disease name, location)

---

#### **TTS/IVR Client** (`communication/tts/`)

**Text-to-Speech**: Google Cloud Text-to-Speech 2.14.1
- Converts advisory text → MP3 audio
- Supports en/hi/mr languages
- Stored in `/tmp/crop-health-tts` (configurable)

**IVR Call Client** (`ivr_call_client.py`):
- Initiates IVR calls to farmers
- Plays TTS audio via SIP/PSTN gateway (backend-configurable)
- Enables phone-based alerts for farmers without SMS access

**Media Cleanup** (`tts_media.py`):
- Garbage collection for stale TTS files
- Called on FastAPI startup
- Configurable retention period

---

## 5. Data Flow Diagrams

### 5.1 Complete Observation & Alert Lifecycle

```
┌─── FARMER INITIATES ───┐
│                         │
├─ Captures field photo  │
├─ Submits to Farmer App │
└─────────────┬───────────┘
              │
              ▼
    [POST /observations/create]
              │
         ┌────▼─────┐
         │  Backend  │
         │  API      │
         └────┬──────┘
              │
              ▼
    ┌─────────────────────┐
    │ [1] Validation      │
    │ • Field exists?     │
    │ • Farmer owner?     │
    └────────┬────────────┘
             │
             ▼
    ┌─────────────────────┐
    │ [2] Image Store     │
    │ • Generate obs_id   │
    │ • Write to disk/S3  │
    │ • SHA-256 hash      │
    └────────┬────────────┘
             │
             ▼
    ┌──────────────────────────┐
    │ [3] AI Analysis          │
    │ • Quality gate (blur?)   │
    │ • YOLOv8s inference      │
    │ • Postprocessing         │
    │ • Knowledge base lookup  │
    └────────┬─────────────────┘
             │
             ▼
    ┌──────────────────────┐
    │ [4] DB Persist       │
    │ • Write observation  │
    │ • Mark for monitor   │
    └────────┬─────────────┘
             │
             ▼
    ┌──────────────────────┐
    │ [5] Response to      │
    │     Farmer App       │
    │ • Diagnosis + conf   │
    │ • Recommendations    │
    └─────────────────────┘

[ASYNC SURVEILLANCE MONITOR RUNS EVERY ~30 SECONDS]

    ┌──────────────────────┐
    │ [6] Spatial Cluster  │
    │ • PostGIS DBSCAN     │
    │ • Same disease, <15km│
    └────────┬─────────────┘
             │
             ▼
    ┌──────────────────────┐
    │ [7] Risk Calc        │
    │ • Distance density   │
    │ • Humidity factor    │
    │ • Confidence mean    │
    └────────┬─────────────┘
             │
             ▼
    ┌──────────────────────┐
    │ [8] Threshold Check  │
    │ • Score > threshold? │
    │ • Yes: Create alert  │
    └────────┬─────────────┘
             │
             ▼
    ┌──────────────────────┐
    │ [9] Alert Creation   │
    │ • priority_event     │
    │ • Status: active     │
    │ • Notify farmers     │
    └────────┬─────────────┘
             │
             ▼
    ┌──────────────────────┐
    │ [10] Notification    │
    │      Dispatch        │
    │ • SMS (Twilio)       │
    │ • TTS + IVR call     │
    │ • App push           │
    └──────────────────────┘

[EXPERT VALIDATION WORKFLOW]

    ┌──────────────────────┐
    │ Expert Reviews       │
    │ Queue of Alerts      │
    └────────┬─────────────┘
             │
             ▼
    ┌──────────────────────┐
    │ Expert Confirms or   │
    │ Rejects Diagnosis    │
    │ • Record validation  │
    │ • Override confidence│
    └────────┬─────────────┘
             │
             ▼
    ┌──────────────────────┐
    │ Generate Advisory    │
    │ • Confirmed disease  │
    │ • Treatment options  │
    │ • Localize to lang   │
    └────────┬─────────────┘
             │
             ▼
    ┌──────────────────────┐
    │ Send Multi-Channel   │
    │ Advisory to Farmers  │
    │ • SMS                │
    │ • TTS call           │
    │ • App notification   │
    └──────────────────────┘
```

---

## 6. API Endpoints Structure

### Base URL: `/api/v1`

#### **Observations**
- `POST /observations/create` — Submit new field observation with image
- `GET /observations/{observation_id}` — Retrieve observation details
- `GET /observations/field/{field_id}` — List field observations

#### **Fields**
- `POST /fields/create` — Register new agricultural field
- `GET /fields/{field_id}` — Field details
- `GET /fields/farmer/{farmer_id}` — List farmer's fields

#### **Alerts (Priority Events)**
- `GET /alerts/` — List farmer's surveillance alerts (paginated, filterable)
- `GET /alerts/{alert_id}` — Alert details with cluster info
- `PUT /alerts/{alert_id}/status` — Update alert status (resolved/dismissed)

#### **Expert Review**
- `GET /expert/review-queue` — Observations awaiting expert validation
- `POST /expert/validate/{observation_id}` — Record expert decision
- `GET /expert/validations` — Expert validation history

#### **Weather**
- `GET /weather/field/{field_id}` — Current weather for field
- `GET /weather/field/{field_id}/history` — Weather history

#### **Reports**
- `GET /reports/observation/{observation_id}` — Advisory report
- `GET /reports/field/{field_id}/summary` — Field health summary

#### **TTS Media**
- `GET /tts/{media_id}` — Retrieve generated TTS audio file

#### **Health**
- `GET /health` — API readiness check
- `GET /docs` — Swagger UI
- `GET /redoc` — ReDoc documentation

---

## 7. Configuration Management

### **Backend Configuration** (`backend/config/settings.py`)

Environment Variables (via `.env` or `docker-compose.yml`):

```python
# Database
DATABASE_URL = "postgresql+psycopg2://postgres:postgres@postgres:5432/cropguard"

# API
APP_ENV = "development" | "production"
DEBUG = True | False
CORS_ORIGINS = ["http://localhost:3000", "http://localhost:3001"]

# Media Storage
MEDIA_BASE_URL = "http://localhost:8000"
MEDIA_UPLOAD_DIR = "data/uploads"

# AI Model
AI_MODEL_PATH = "data/models/best.pt"

# Communication
TWILIO_ACCOUNT_SID = "..."
TWILIO_AUTH_TOKEN = "..."
TWILIO_PHONE_NUMBER = "+1234567890"

GOOGLE_APPLICATION_CREDENTIALS = "/path/to/google-cloud-key.json"

# TTS
TTS_TEMP_DIR = "/tmp/crop-health-tts"
TTS_RETENTION_HOURS = 48

# Surveillance Monitor
SURVEILLANCE_CHECK_INTERVAL_SECONDS = 30
CLUSTER_RADIUS_METERS = 15000
CLUSTER_MIN_POINTS = 2
RISK_THRESHOLD = 0.65
```

### **Frontend Configuration** (`.env` in each frontend app)

```
VITE_API_URL = "http://localhost:8000/api/v1"
VITE_APP_NAME = "CropGuard Farmer"
VITE_DEFAULT_LANGUAGE = "en"
```

---

## 8. Deployment & Containerization

### **Docker Compose Services**

```yaml
services:
  postgres:
    Image: postgis/postgis:15-3.4
    Container: crophealth-postgres
    Port: 5432
    Volumes: PostgreSQL data persistence
    Health Check: pg_isready
    Initialization: schema.sql on startup

  backend:
    Image: Custom Dockerfile.backend (Python 3.11-slim)
    Container: crophealth-backend
    Port: 8000
    Volumes: Application code + data/uploads
    Depends On: postgres (healthy)
    Command: uvicorn backend.api.main:app --reload

  farmer-app:
    Image: Custom farmer-app/Dockerfile (Node 18 + Vite)
    Container: crophealth-farmer-app
    Port: 3000 (mapped from 5173)
    Volumes: src/ + public/ hot-reload
    
  official-dashboard:
    Image: Custom official-dashboard/Dockerfile (Node 18 + Vite)
    Container: crophealth-dashboard
    Port: 3001 (mapped from 5173)
    Volumes: src/ + public/ hot-reload

Networks:
  crophealth-network: All containers interconnected

Volumes:
  postgres_data: Persistent PostgreSQL storage
```

### **Dockerfile.backend Optimization**

- **Base Image**: `python:3.11-slim` (lightweight)
- **Dependencies**: Pre-installs PyTorch CPU (avoids 2.5GB CUDA on-demand)
- **Layers**: Multi-stage optimization for smaller final image
- **Volumes**: 
  - `/app/data/uploads` — Image storage
  - `/tmp/crop-health-tts` — TTS audio files

### **Starting the Platform (Windows)**

```powershell
# Create Python venv
python -m venv .venv
.\.venv\Scripts\activate

# Install dependencies
pip install -r backend/requirements.txt
cd farmer-app && npm install && cd ..
cd official-dashboard && npm install && cd ..

# Start Docker Compose (PostgreSQL + Backend + Frontends)
docker-compose up -d

# Check logs
docker-compose logs -f backend
```

---

## 9. Testing Strategy

### **Test Structure** (`tests/`)

```
tests/
  ├── unit/                 # Isolated component tests
  │   ├── test_observation_service.py
  │   ├── test_ai_service.py
  │   ├── test_alert_service.py
  │   └── ...
  │
  ├── integration/          # Database + service interactions
  │   ├── test_observation_flow.py
  │   ├── test_expert_validation_flow.py
  │   └── ...
  │
  └── acceptance/           # End-to-end API tests
      ├── test_farmer_app_flow.py
      ├── test_expert_dashboard_flow.py
      └── ...
```

### **Testing Stack**
- **Framework**: pytest 7.4.3
- **Async Support**: pytest-asyncio 0.21.1
- **HTTP Client**: httpx 0.25.2
- **Fixtures**: SQLAlchemy session fixtures + test database

### **Key Test Areas**
1. **AI Vision** — Image quality gate, YOLOv8s inference, postprocessing
2. **Observation Creation** — Input validation, image storage, DB persistence
3. **Surveillance Monitor** — Spatial clustering, risk calculation, alert triggering
4. **Expert Validation** — Decision recording, confidence override
5. **Alert Dispatch** — SMS/TTS formatting, multi-channel delivery
6. **GIS Operations** — PostGIS DBSCAN, Haversine distance, risk scoring

---

## 10. Security Considerations

### **Authentication** (Implicit Design)
- Phone number as primary identifier (farmer_id established via SMS OTP)
- Backend validates farmer_id on every request
- No OAuth/JWT tokens implemented in core; extensible architecture allows it

### **Data Protection**
- PostgreSQL password-protected (docker-compose default)
- Image hash (SHA-256) prevents duplicate processing
- TTS files auto-deleted after retention period

### **API Security**
- CORS middleware restricts frontend origins
- Input validation on all POST/PUT routes
- SQLAlchemy ORM prevents SQL injection

### **Image Storage**
- Filename sanitization before disk write
- Hash-based deduplication (SHA-256)
- Optional integration with cloud storage (S3 abstraction ready)

### **Communication Security** (Recommended)
- Twilio credentials from environment (never hardcoded)
- Google Cloud API key from service account JSON
- TLS/SSL for all external API calls (implicit via libraries)

---

## 11. Performance & Scalability Considerations

### **Bottlenecks & Optimizations**

| Component | Bottleneck | Mitigation |
|-----------|-----------|-----------|
| **AI Inference** | YOLOv8s runs on CPU (single request) | GPU support via torch; model quantization; batch inference |
| **Spatial Clustering** | PostGIS DBSCAN on large datasets | Partitioning by date range; incremental clustering |
| **SMS Dispatch** | Twilio rate limits (~1000/hour) | Queue system; async dispatch; retry logic |
| **TTS Generation** | Google Cloud API latency | Local TTS fallback; pre-generate for alerts |
| **Database Connections** | Connection pool exhaustion | SQLAlchemy pooling (default: 5 connections) |

### **Scaling Strategy**

1. **Horizontal API Scaling**: Multiple uvicorn workers via gunicorn
2. **Async Background Jobs**: Celery + Redis for surveillance monitor
3. **Database Replication**: PostgreSQL primary/replica for read-heavy workloads
4. **CDN for Media**: Cloudfront/Fastly for image/TTS delivery
5. **Caching Layer**: Redis for farmer session data + alert queries

---

## 12. Monitoring & Logging

### **Logging Setup** (`backend/config/logging.py`)

- **Logger**: python-json-logger 2.0.7 (structured JSON output)
- **Levels**: DEBUG, INFO, WARNING, ERROR, CRITICAL
- **Handlers**: Console (development), File (production)

### **Key Metrics to Monitor**

1. **API Response Times** — /observations/create, /alerts/
2. **AI Model Inference Time** — YOLOv8s latency
3. **Surveillance Monitor Cycle Time** — Clustering + risk calculation
4. **SMS/TTS Delivery Success Rate** — Twilio + Google Cloud
5. **Database Query Performance** — PostGIS DBSCAN queries
6. **Error Rates by Endpoint** — 4xx/5xx response codes

### **Alerting** (Recommended Integration)

- Prometheus + Grafana for metrics visualization
- Sentry for error aggregation
- DataDog/New Relic for APM

---

## 13. Development Workflow

### **Code Quality Tooling**

```bash
# Code formatting
black backend/ advisory/ ai/ communication/ expert_validation/ gis/ surveillance/

# Import sorting
isort backend/ advisory/ ai/ ...

# Linting
flake8 backend/ advisory/ ai/ ...

# Run tests
pytest tests/ -v

# Test coverage
pytest tests/ --cov=backend --cov=advisory --cov-report=html
```

### **Version Control** (Recommended)

- Main branch: production-ready code
- develop: integration branch
- feature/X: individual feature branches
- hotfix/X: urgent production fixes

---

## 14. Known Limitations & Future Enhancements

### **V1.1 Limitations**

1. **Authentication**: Basic phone-number based; no multi-factor authentication
2. **Offline Support**: Frontends require internet; no local sync capability
3. **Model Versioning**: No model versioning system; upgrades are monolithic
4. **App Push Notifications**: Framework ready but not fully implemented
5. **Voice Input**: Experimental; limited language support
6. **Expert Routing**: No automated expert-by-region assignment
7. **Mobile Optimization**: Farmer App designed for small screens but not iOS/Android native

### **Recommended Future Work**

1. **Mobile Native Apps** — React Native for iOS/Android with offline sync
2. **ML Model Versioning** — Track model versions, A/B testing, gradual rollouts
3. **Federated Learning** — Privacy-preserving model updates from farmer devices
4. **Precision Agriculture** — Drone integration, multispectral imaging
5. **Blockchain Traceability** — Immutable audit trail for certifications
6. **Advanced Analytics** — Time-series forecasting of disease spread
7. **IoT Sensors** — Integration with soil moisture, temperature sensors
8. **Payment Integration** — Farmer insurance payouts for validated outbreaks

---

## 15. Project Statistics

| Metric | Value |
|--------|-------|
| **Total Python Files** | ~40+ |
| **Total React Components** | ~15+ |
| **Database Tables** | 7 |
| **API Endpoints** | 25+ |
| **Languages Supported** | 3 (en, hi, mr) |
| **External API Integrations** | 3 (Twilio, Google Cloud TTS, Weather API) |
| **ML Model** | YOLOv8s |
| **Database Type** | PostgreSQL + PostGIS |
| **Frontend Framework** | React 18 + Vite |
| **Backend Framework** | FastAPI |

---

## 16. Repository Structure Quick Reference

```
CROP-HEALTH-PLATFORM/
│
├── README.md ............................ Setup & quick start
├── docker-compose.yml ................... Multi-service orchestration
├── Dockerfile.backend ................... Backend container image
├── alembic.ini .......................... Database migration config
│
├── backend/ ............................ FastAPI application
│   ├── api/
│   │   ├── main.py ..................... FastAPI app factory + lifespan
│   │   ├── deps.py ..................... Dependency injection (get_db, etc.)
│   │   └── routes/ ..................... API endpoint handlers
│   ├── config/ ......................... Settings & logging
│   ├── database/ ....................... SQLAlchemy session + base
│   ├── models/ ......................... ORM entity definitions
│   ├── schemas/ ........................ Pydantic request/response models
│   └── services/ ....................... Business logic layer
│
├── ai/ ................................ AI/ML pipeline
│   └── image_detection/
│       ├── service.py .................. Orchestrator entry point
│       ├── config.py ................... YOLO configuration
│       ├── preprocessing/ .............. Image quality gate, resizing
│       ├── inference/ .................. YOLO model loading & inference
│       ├── postprocessing/ ............. Coverage, severity, knowledge base
│       └── __init__.py
│
├── advisory/ .......................... Farmer-facing advisory generation
│   ├── advisory_builder.py ............. Compose complete advisory
│   ├── disease_advisory_map.py ......... Disease → treatment mapping
│   ├── bio_fungicide_guidance.py ....... Biological control methods
│   └── advisory_localizer.py ........... Multi-language localization
│
├── communication/ ..................... Multi-channel alert dispatch
│   ├── sms/
│   │   ├── sms_client.py .............. Twilio SMS adapter
│   │   ├── sms_templates.py ........... Message templates
│   │   └── sms_errors.py .............. Error handling
│   └── tts/
│       ├── tts_generator.py ........... Google Cloud TTS interface
│       ├── ivr_call_client.py ......... Phone call initiation
│       └── tts_media.py ............... Audio file lifecycle
│
├── expert_validation/ ................. Expert review workflow
│   ├── review_queue.py ................ Query observations to validate
│   ├── validation_recorder.py ......... Record expert decision
│   └── notes_templates.py ............. Expert note templates
│
├── gis/ .............................. Geospatial analysis
│   ├── hotspot/
│   │   ├── cluster_engine.py .......... PostGIS DBSCAN clustering
│   │   ├── risk_calculator.py ......... Prototype risk scoring
│   │   └── map_renderer.py ............ Visualization (matplotlib)
│   └── spatial/
│       ├── coordinate_mapper.py ....... Projection utilities
│       ├── distance_calculator.py ..... Haversine formula
│       └── postgis_queries.py ......... Raw spatial SQL
│
├── surveillance/ ...................... Outbreak detection monitor
│   ├── aggregation/
│   │   ├── monitor.py ................. Background async loop
│   │   ├── hotspot_trigger.py ......... Alert creation logic
│   │   └── risk_engine.py ............. Risk threshold evaluation
│   ├── alerts/ ........................ Alert-related queries
│   └── risk/ .......................... Risk calculation helpers
│
├── database/ .......................... Data layer
│   ├── schema/
│   │   └── schema.sql ................. Canonical schema definition
│   ├── seed/ .......................... Seed data scripts
│   └── migrations/
│       └── versions/ .................. Alembic versioned migrations
│
├── data/ .............................. Runtime data & samples
│   ├── models/
│   │   └── best.pt .................... Pre-trained YOLOv8s weights
│   ├── sample/ ........................ Example JSON for testing
│   └── uploads/ ....................... Farmer-submitted images
│
├── farmer-app/ ....................... React mobile-first farmer UI
│   ├── src/
│   │   ├── App.jsx .................... Root component & routing
│   │   ├── components/ ................ Reusable UI components
│   │   ├── screens/ ................... Full-page views
│   │   ├── services/ .................. API client adapters
│   │   ├── state/ ..................... Zustand stores
│   │   └── i18n/ ...................... Translation configs
│   ├── public/ ........................ Static assets & manifest
│   ├── Dockerfile ..................... Node 18 + Vite build
│   └── package.json ................... Dependencies
│
├── official-dashboard/ ............... React web-based official UI
│   └── [Same structure as farmer-app]
│
├── tests/ ............................ Automated testing
│   ├── unit/ .......................... Isolated tests
│   ├── integration/ ................... Flow tests with DB
│   └── acceptance/ .................... End-to-end API tests
│
└── [Configuration files]
    ├── .env ........................... Environment variables
    ├── alembic.ini .................... Migration settings
    └── ...
```

---

## Conclusion

**CROP-HEALTH-PLATFORM V1.1** is a production-ready, modular system designed to democratize crop disease detection and early warning for farmers in India. Its architecture balances sophistication (PostGIS spatial clustering, YOLOv8s AI, multi-channel communication) with pragmatism (fallback systems, lazy loading, graceful degradation).

The platform demonstrates strong software engineering practices:
- **Separation of Concerns**: Each module has a single, well-defined responsibility
- **Testability**: Decoupled services facilitate unit, integration, and end-to-end testing
- **Scalability**: Async architecture, background monitoring, optional Celery queuing
- **Maintainability**: Clear documentation, consistent error handling, configuration management
- **Resilience**: Fallback mechanisms (baseline weather, SMS retries, TTS caching)

Future enhancements will focus on mobile-native apps, advanced ML model management, IoT sensor integration, and precision agriculture features.

