# Setup Guide

## Prerequisites

Before setting up the Sales Enablement AI, ensure you have:

- **Python 3.10+** - Required for all components
- **Git** - For version control
- **Docker & Docker Compose** (optional) - For containerized deployment
- **Snowflake Account** (optional) - For production SQL execution
- **Hugging Face Account** - For LLaMA-3 API access

## Environment Setup

### 1. Clone the Repository

```bash
git clone https://github.com/your-org/sales-enablement-ai.git
cd sales-enablement-ai
```

### 2. Create Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate (Linux/Mac)
source venv/bin/activate

# Activate (Windows)
venv\Scripts\activate
```

### 3. Install Dependencies

```bash
# Install all dependencies
pip install -r requirements.txt

# Or install separately
pip install -r backend/requirements.txt
pip install -r frontend/requirements.txt
```

### 4. Configure Environment Variables

Copy the example environment file:

```bash
cp .env.example .env
```

Edit `.env` with your credentials:

```bash
# Required
HUGGINGFACE_API_TOKEN=your_huggingface_token

# Snowflake (for production)
SNOWFLAKE_ACCOUNT=your_account
SNOWFLAKE_USER=your_username
SNOWFLAKE_PASSWORD=your_password
SNOWFLAKE_WAREHOUSE=COMPUTE_WH
SNOWFLAKE_DATABASE=SALES_ENABLEMENT
SNOWFLAKE_SCHEMA=PUBLIC

# Optional
LOG_LEVEL=INFO
CHROMA_PERSIST_DIR=./data/chroma_db
```

### 5. Set Up the Database

For local development (SQLite):

```bash
# Create database schema
python scripts/setup_db.py --db sqlite

# Seed with sample data
python scripts/seed_data.py --format both
```

For Snowflake:

```bash
# Create Snowflake tables
python scripts/setup_db.py --db snowflake

# The seed script creates CSV files that can be loaded into Snowflake
python scripts/seed_data.py --format csv
```

### 6. Index Documents

The sample documents are in `data/pdfs/`. To index them:

```bash
# Start the backend first, then use the API
curl -X POST http://localhost:8000/api/v1/documents/index
```

## Running the Application

### Option 1: Run Separately

**Terminal 1 - Backend:**
```bash
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Terminal 2 - Frontend:**
```bash
cd frontend
streamlit run app.py
```

**Access:**
- Frontend: http://localhost:8501
- API Docs: http://localhost:8000/docs

### Option 2: Docker Compose

```bash
# Build and start all services
docker-compose up --build

# Run in background
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

**Access:**
- Frontend: http://localhost:8501
- Backend: http://localhost:8000

## Streamlit Cloud Deployment

### 1. Push to GitHub

```bash
git add .
git commit -m "Initial commit"
git push origin main
```

### 2. Connect to Streamlit Cloud

1. Go to [share.streamlit.io](https://share.streamlit.io)
2. Sign in with GitHub
3. Click "New app"
4. Select your repository
5. Set main file path: `frontend/app.py`

### 3. Configure Secrets

In Streamlit Cloud, go to Settings > Secrets and add:

```toml
[secrets]
API_BASE_URL = "https://your-backend-url.com"
HUGGINGFACE_API_TOKEN = "your_token"
```

### 4. Deploy Backend

The backend can be deployed to:
- **Heroku**: Use the included `Procfile`
- **AWS**: Use Lambda + API Gateway or ECS
- **Google Cloud**: Use Cloud Run
- **Azure**: Use Container Apps

## Configuration Reference

### Backend Configuration

| Variable | Description | Default |
|----------|-------------|---------|
| `HUGGINGFACE_API_TOKEN` | HuggingFace API token | Required |
| `SNOWFLAKE_ACCOUNT` | Snowflake account identifier | - |
| `SNOWFLAKE_USER` | Snowflake username | - |
| `SNOWFLAKE_PASSWORD` | Snowflake password | - |
| `SNOWFLAKE_WAREHOUSE` | Warehouse name | `COMPUTE_WH` |
| `SNOWFLAKE_DATABASE` | Database name | `SALES_ENABLEMENT` |
| `SNOWFLAKE_SCHEMA` | Schema name | `PUBLIC` |
| `CHROMA_PERSIST_DIR` | ChromaDB storage path | `./data/chroma_db` |
| `LOG_LEVEL` | Logging level | `INFO` |
| `DEBUG` | Enable debug mode | `false` |

### Frontend Configuration

| Variable | Description | Default |
|----------|-------------|---------|
| `API_BASE_URL` | Backend API URL | `http://localhost:8000` |

## Troubleshooting

### Common Issues

**1. Backend won't start**
```
Error: ModuleNotFoundError
Solution: Ensure you've installed all dependencies: pip install -r requirements.txt
```

**2. Snowflake connection fails**
```
Error: Failed to connect to Snowflake
Solution: Check your credentials and ensure your IP is whitelisted in Snowflake
```

**3. ChromaDB initialization error**
```
Error: Failed to initialize vector store
Solution: Ensure the chroma_persist_dir exists and is writable
```

**4. Hugging Face API error**
```
Error: 401 Unauthorized
Solution: Verify your HUGGINGFACE_API_TOKEN is correct and has API access
```

**5. Frontend can't connect to backend**
```
Error: Connection refused
Solution: Ensure backend is running and API_BASE_URL is correct
```

### Getting Help

- Check the [FAQ](./faq.md)
- Open an issue on GitHub
- Contact the development team

## Next Steps

1. Read the [Architecture Documentation](./architecture.md)
2. Explore the [API Documentation](./api.md)
3. Review [Security Best Practices](./security.md)
4. Try sample queries in the UI
