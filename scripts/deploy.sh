#!/bin/bash
# Sales Enablement AI - Deployment Script

set -e

# Configuration
APP_NAME="sales-enablement-ai"
ENVIRONMENT="${1:-development}"

echo "=================================================="
echo "Sales Enablement AI - Deployment Script"
echo "Environment: $ENVIRONMENT"
echo "=================================================="

# Color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Functions
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

check_prerequisites() {
    log_info "Checking prerequisites..."

    # Check Python
    if ! command -v python3 &> /dev/null; then
        log_error "Python 3 is required but not installed."
        exit 1
    fi

    # Check pip
    if ! command -v pip &> /dev/null; then
        log_error "pip is required but not installed."
        exit 1
    fi

    # Check for .env file
    if [ ! -f ".env" ] && [ "$ENVIRONMENT" != "production" ]; then
        log_warn ".env file not found. Copying from .env.example..."
        if [ -f ".env.example" ]; then
            cp .env.example .env
            log_warn "Please update .env with your credentials."
        fi
    fi

    log_info "Prerequisites check passed."
}

setup_virtualenv() {
    log_info "Setting up virtual environment..."

    if [ ! -d "venv" ]; then
        python3 -m venv venv
    fi

    source venv/bin/activate
    pip install --upgrade pip
}

install_dependencies() {
    log_info "Installing dependencies..."
    pip install -r requirements.txt
}

setup_database() {
    log_info "Setting up database..."

    if [ "$ENVIRONMENT" == "development" ]; then
        python scripts/setup_db.py --db sqlite
        python scripts/seed_data.py --format both
    else
        log_info "Skipping database setup for $ENVIRONMENT environment."
        log_info "Ensure your Snowflake database is configured."
    fi
}

index_documents() {
    log_info "Indexing documents..."

    # Start backend temporarily for indexing
    uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 &
    BACKEND_PID=$!
    sleep 5

    # Index documents
    curl -X POST http://localhost:8000/api/v1/documents/index || true

    # Stop backend
    kill $BACKEND_PID 2>/dev/null || true
}

run_tests() {
    log_info "Running tests..."

    pytest tests/ -v --tb=short || {
        log_warn "Some tests failed. Check the output above."
    }
}

start_development() {
    log_info "Starting development servers..."

    # Start backend in background
    uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000 &
    BACKEND_PID=$!

    # Wait for backend to start
    sleep 3

    # Start frontend
    cd frontend && streamlit run app.py &
    FRONTEND_PID=$!

    echo ""
    log_info "=================================================="
    log_info "Development servers started!"
    log_info "Frontend: http://localhost:8501"
    log_info "Backend:  http://localhost:8000"
    log_info "API Docs: http://localhost:8000/docs"
    log_info "=================================================="
    echo ""
    log_info "Press Ctrl+C to stop all servers."

    # Wait for interrupt
    wait
}

build_docker() {
    log_info "Building Docker images..."

    if ! command -v docker &> /dev/null; then
        log_error "Docker is required for this operation."
        exit 1
    fi

    docker-compose build
}

deploy_docker() {
    log_info "Deploying with Docker Compose..."

    docker-compose up -d

    log_info "Waiting for services to be healthy..."
    sleep 10

    # Check health
    curl -f http://localhost:8000/health || {
        log_error "Backend health check failed."
        docker-compose logs backend
        exit 1
    }

    log_info "Deployment successful!"
    log_info "Frontend: http://localhost:8501"
    log_info "Backend:  http://localhost:8000"
}

# Main script
case "$ENVIRONMENT" in
    development|dev)
        check_prerequisites
        setup_virtualenv
        install_dependencies
        setup_database
        run_tests
        start_development
        ;;

    docker)
        check_prerequisites
        build_docker
        deploy_docker
        ;;

    production|prod)
        check_prerequisites
        setup_virtualenv
        install_dependencies
        run_tests
        log_info "Production deployment requires manual steps."
        log_info "See docs/setup.md for production deployment guide."
        ;;

    test)
        check_prerequisites
        setup_virtualenv
        install_dependencies
        run_tests
        ;;

    *)
        echo "Usage: $0 {development|docker|production|test}"
        echo ""
        echo "Environments:"
        echo "  development - Run locally with hot reload"
        echo "  docker      - Build and run with Docker Compose"
        echo "  production  - Prepare for production deployment"
        echo "  test        - Run tests only"
        exit 1
        ;;
esac
