# Crop Health Surveillance Platform V1.1

A comprehensive AI-powered crop disease detection and surveillance system with real-time outbreak monitoring, expert validation workflow, and multi-channel advisory alerts.

## Results : 

health plants Results :

<img width="1017" height="437" alt="image" src="https://github.com/user-attachments/assets/4972dbdb-a06d-481b-b274-a3c96ce0c2b4" />

rust plants results :

<img width="1145" height="502" alt="image" src="https://github.com/user-attachments/assets/cf7103ea-e516-4a45-815a-934b37c28faa" />



## Architecture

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
              │ PostgreSQL   │                   │  YOLOv8s AI  │  │ Surveillance  │
              │ + PostGIS    │                   │  Model       │  │  Monitor     │
              │ Port: 5432   │                   │  (CPU/GPU)   │  │  (Embedded)   │
              └──────────────┘                   └──────────────┘  └──────────────┘
                       │
                       ▼
              ┌──────────────┐
              │ External     │
              │ Services     │
              │ (Twilio,     │
              │  Google TTS, │
              │  Weather API)│
              └──────────────┘
```

## Features

- **AI-Powered Disease Detection**: YOLOv8s model for real-time crop disease identification
- **Surveillance Engine**: Automatic hotspot detection and risk scoring
- **Expert Validation Workflow**: Official dashboard for disease confirmation
- **Multi-Channel Alerts**: SMS, IVR, and push notifications
- **Spatial Analysis**: PostGIS-powered geographic clustering
- **Weather Integration**: Environmental risk assessment with fallback baseline data
- **Multi-Language Support**: English, Hindi, Marathi

## Prerequisites

- **Python**: 3.10-3.12 (Python 3.12 recommended on Windows)
- **Node.js**: 18+
- **npm**: 9+
- **PostgreSQL**: 15+ with PostGIS 3.4+
- **Docker**: (optional - for PostgreSQL/PostGIS) OR local PostgreSQL installation

## Quick Start (Windows)

### Step 1: Install Dependencies

```powershell
# Navigate to project directory
cd "D:\SIH26131-materials\SIH26131-materials\prototype_0.1\crop-health-platform"

# Create Python virtual environment (use Python 3.12 for the pinned AI stack)
py -3.12 -m venv .venv
.\.venv\Scripts\activate

# Install Python dependencies
pip install -r backend/requirements.txt

# Install frontend dependencies
cd farmer-app
npm install
cd ../official-dashboard
npm install
cd ..
```

### Step 2: Configure Environment

The `.env` file is pre-configured. For frontends, create `.env` files:

```powershell
# Farmer App
cd farmer-app
copy .env.example .env
cd ..

# Official Dashboard
cd official-dashboard
copy .env.example .env
cd ..
```

### Step 3: Start PostgreSQL

**Option A: Using Docker (Recommended if Docker is installed)**

```powershell
docker-compose up -d postgres
```

**Option B: Using Local PostgreSQL Installation**

If Docker is not available, install PostgreSQL with PostGIS directly:

1. **Download and Install PostgreSQL:**
   - Download from: https://www.postgresql.org/download/windows/
   - Install PostgreSQL 15 or later
   - During installation, set password: `postgres`
   - Note the installation port (default: 5432)

2. **Install PostGIS Extension:**
   - Download PostGIS for your PostgreSQL version from: https://postgis.net/windows_downloads/
   - Run the PostGIS installer (matches your PostgreSQL version)
   - Follow the installer prompts

3. **Create Database:**
   ```powershell
   # Open SQL Shell (psql) from PostgreSQL start menu
   # Enter password: postgres
   
   CREATE DATABASE cropguard;
   \c cropguard
   CREATE EXTENSION IF NOT EXISTS postgis;
   CREATE EXTENSION IF NOT EXISTS pgcrypto;
   \q
   ```

4. **Load Schema:**
   ```powershell
   cd "D:\SIH26131-materials\SIH26131-materials\prototype_0.1\crop-health-platform"
   psql -U postgres -d cropguard -f database/schema/schema.sql
   ```

5. **Verify Installation:**
   ```powershell
   psql -U postgres -d cropguard -c "SELECT PostGIS_Version();"
   ```

### Step 4: Start All Services

Open **3 separate terminals**:

**TERMINAL 1 - Backend:**
```powershell
cd "D:\SIH26131-materials\SIH26131-materials\prototype_0.1\crop-health-platform"
.\.venv\Scripts\activate
uvicorn backend.api.main:app --host 0.0.0.0 --port 8000 --reload
```

**TERMINAL 2 - Farmer App:**
```powershell
cd "D:\SIH26131-materials\SIH26131-materials\prototype_0.1\crop-health-platform\farmer-app"
npm run dev
```

**TERMINAL 3 - Official Dashboard:**
```powershell
cd "D:\SIH26131-materials\SIH26131-materials\prototype_0.1\crop-health-platform\official-dashboard"
npm run dev
```

**Note:** PostgreSQL should be running either via Docker (Option A) or local installation (Option B) before starting the backend.

### Step 5: Access Applications

- **Farmer App**: http://localhost:5173
- **Official Dashboard**: http://localhost:5173 (or 5174 if port occupied)
- **Backend API**: http://localhost:8000
- **Swagger Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

## Project Structure

```
crop-health-platform/
├── backend/                    # FastAPI Backend
│   ├── api/
│   │   └── main.py            # FastAPI entry point
│   ├── config/
│   │   └── settings.py        # Pydantic settings
│   ├── database/
│   │   └── session.py         # SQLAlchemy session
│   ├── models/                # SQLAlchemy ORM models
│   ├── services/              # Business logic
│   └── requirements.txt       # Python dependencies
│
├── farmer-app/                # Farmer React Frontend
│   ├── src/
│   │   ├── components/        # React components
│   │   ├── screens/           # Page components
│   │   └── services/          # API clients
│   ├── package.json
│   └── .env.example
│
├── official-dashboard/        # Official Dashboard
│   ├── src/
│   │   ├── dashboard/         # Dashboard components
│   │   ├── maps/              # Map visualizations
│   │   ├── validation/        # Expert review
│   │   └── services/          # API clients
│   ├── package.json
│   └── .env.example
│
├── database/
│   ├── schema/
│   │   └── schema.sql        # Canonical PostgreSQL schema
│   ├── migrations/           # Alembic migrations
│   └── seed/                 # Seed data scripts
│
├── ai/
│   └── image_detection/      # AI Vision Pipeline
│       ├── service.py        # Main AI entry point
│       ├── config.py         # AI configuration
│       └── inference/        # YOLOv8 model registry
│
├── surveillance/             # Surveillance Engine
│   └── aggregation/
│       └── monitor.py        # Background monitor (embedded)
│
├── communication/            # SMS/TTS/IVR
│   ├── sms/
│   └── tts/
│
├── data/
│   └── models/
│       └── best.pt          # YOLOv8 model weights
│
├── .env                      # Environment configuration
├── .env.example             # Configuration template
├── docker-compose.yml        # Docker orchestration
├── Dockerfile.backend        # Backend Dockerfile
└── alembic.ini              # Alembic configuration
```

## Configuration

### Environment Variables

Key environment variables in `.env`:

```bash
# Database
DATABASE_URL=postgresql+psycopg2://postgres:postgres@localhost:5432/cropguard

# API
API_V1_PREFIX=/api/v1
CORS_ORIGINS=["http://localhost:3000","http://localhost:3001","http://localhost:5173","http://localhost:5174"]

# AI Model
AI_MODEL_PATH=data/models/best.pt
AI_MODEL_NAME=crop-health-yolov8s
AI_IMAGE_SIZE=640
AI_CONFIDENCE_THRESHOLD=0.5
AI_IOU_THRESHOLD=0.45

# Demo Mode
DEMO_MODE=true
DEMO_SMS_NUMBER=+918870210307

# Surveillance
MONITOR_INTERVAL_SECONDS=900
HOTSPOT_THRESHOLD_COUNT=5
RISK_SCORE_ALERT_THRESHOLD=70.0

# External Services (Optional)
TWILIO_ACCOUNT_SID=your_sid
TWILIO_AUTH_TOKEN=your_token
TWILIO_FROM_NUMBER=+15551234567
GOOGLE_APPLICATION_CREDENTIALS=/path/to/google-cloud-key.json
WEATHER_API_KEY=your_api_key
```

### Frontend Configuration

**Farmer App (`.env`):**
```bash
VITE_API_URL=http://localhost:8000/api/v1
```

**Official Dashboard (`.env`):**
```bash
VITE_API_URL=http://localhost:8000/api/v1
```

## Database Setup

### Using Docker Compose (Recommended)

```powershell
docker-compose up -d postgres
```

This automatically:
- Creates database `cropguard`
- Enables PostGIS extension
- Loads schema from `database/schema/schema.sql`
- Runs seed data scripts

### Manual Setup

```powershell
# Create database
createdb cropguard

# Enable extensions
psql -d cropguard -c "CREATE EXTENSION IF NOT EXISTS postgis;"
psql -d cropguard -c "CREATE EXTENSION IF NOT EXISTS pgcrypto;"

# Load schema
psql -d cropguard -f database/schema/schema.sql

# Run migrations
alembic upgrade head

# Seed data (optional)
python database/seed/seed_farmers.py
```

## Development

### Running Tests

```powershell
# Activate virtual environment
.\.venv\Scripts\activate

# Run all tests
pytest tests/ -v

# Run specific test categories
pytest tests/unit/ -v
pytest tests/integration/ -v
pytest tests/acceptance/ -v
```

### Code Quality

```powershell
# Format code
black backend/
isort backend/

# Lint
flake8 backend/
```

### Database Migrations

```powershell
# Create new migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback
alembic downgrade -1
```

## API Documentation

### Swagger UI
Access interactive API documentation at: http://localhost:8000/docs

### Key Endpoints

- `GET /health` - Health check
- `GET /api/v1/observations` - List observations
- `POST /api/v1/observations` - Create observation
- `GET /api/v1/fields` - List fields
- `POST /api/v1/fields` - Create field
- `GET /api/v1/expert/queue` - Expert validation queue
- `POST /api/v1/expert/validate` - Submit expert validation
- `POST /api/v1/alerts/trigger` - Trigger advisory alert
- `GET /api/v1/reports/latest` - Latest surveillance report
- `GET /api/v1/digital-twin/{field_id}` - Digital twin state

## Troubleshooting

### Docker Not Available
- If `docker-compose` is not recognized, Docker is not installed
- Use Option B (Local PostgreSQL Installation) in Step 3
- Download PostgreSQL from: https://www.postgresql.org/download/windows/
- Download PostGIS from: https://postgis.net/windows_downloads/

### PostgreSQL Connection Refused
- **If using Docker:** Ensure PostgreSQL is running: `docker ps`
- **If using local installation:** Ensure PostgreSQL service is running (check Windows Services)
- Check DATABASE_URL in `.env`
- Verify port 5432 is not in use
- Test connection: `psql -U postgres -d cropguard -c "SELECT 1;"`

### Port Already in Use
- Change backend port: `uvicorn backend.api.main:app --port 8001`
- Change frontend port: Vite will automatically increment

### CORS Errors
- Add frontend URL to CORS_ORIGINS in `.env`
- Format: `["http://localhost:5173","http://localhost:5174"]`

### AI Model Not Loading
- Ensure `data/models/best.pt` exists
- Check AI_MODEL_PATH in `.env`
- Verify ultralytics is installed: `pip show ultralytics`

### Import Errors
- Ensure virtual environment is activated: `.\.venv\Scripts\activate`
- Reinstall dependencies: `pip install -r backend/requirements.txt`

## Known Limitations

### Authentication
Currently uses placeholder authentication tokens:
- Farmer App: `demo-token`
- Dashboard: `official-demo-token`

**This is not production-ready.** Implement proper JWT authentication before deployment.

### External Services
- **Twilio SMS**: Requires valid Twilio account configuration
- **Google Cloud TTS**: Requires service account credentials
- **Weather API**: Falls back to Kerala baseline data if API key not provided

The system continues to function without these services, but SMS/TTS/alert features will be limited.

### GPU Support
The AI model runs on CPU by default. For GPU acceleration:
1. Install CUDA-compatible PyTorch
2. Ensure CUDA drivers are installed
3. System will automatically detect and use GPU if available

## Demo Mode

Demo mode is enabled by default:
- All SMS/IVR alerts are redirected to `+918870210307`
- Backend logs show demo mode redirects
- Disable by setting `DEMO_MODE=false` in `.env`

## Support

For issues or questions:
1. Check the troubleshooting section above
2. Review backend logs for error messages
3. Verify all services are running (health check endpoint)
4. Check environment variable configuration

## License

This is a prototype system for demonstration purposes. Not intended for production use without proper security hardening and authentication implementation.
