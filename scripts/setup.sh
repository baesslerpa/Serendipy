#!/bin/bash
# Serendipy Setup Script
# Sets up Python backend and React frontend

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${GREEN}Setting up Serendipy...${NC}"

# Get script directory and project root
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_ROOT"

# Check Python version
echo -e "\n${YELLOW}Checking Python version...${NC}"
if command -v python3.11 &> /dev/null; then
    PYTHON_CMD=python3.11
elif command -v python3 &> /dev/null; then
    PYTHON_VERSION=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
    if [[ "$PYTHON_VERSION" < "3.11" ]]; then
        echo -e "${RED}Python 3.11+ required, found $PYTHON_VERSION${NC}"
        exit 1
    fi
    PYTHON_CMD=python3
else
    echo -e "${RED}Python 3 not found. Please install Python 3.11+${NC}"
    exit 1
fi

echo "Using Python: $PYTHON_CMD"

# Backend setup
echo -e "\n${YELLOW}Setting up Python backend...${NC}"
cd backend

if [ ! -d ".venv" ]; then
    echo "Creating virtual environment..."
    $PYTHON_CMD -m venv .venv
fi

echo "Activating virtual environment..."
source .venv/bin/activate

echo "Upgrading pip..."
pip install --upgrade pip

echo "Installing dependencies..."
pip install -e ".[dev]"

# Copy environment file if not exists
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "Created .env file from template"
fi

# Download ML models for offline use
echo -e "\n${YELLOW}Downloading ML models for offline use...${NC}"
$PYTHON_CMD -c "
from sentence_transformers import SentenceTransformer, CrossEncoder
print('Downloading E5-base multilingual model...')
SentenceTransformer('intfloat/multilingual-e5-base')
print('Downloading cross-encoder reranker...')
CrossEncoder('cross-encoder/mmarco-mMiniLMv2-L12-H384-v1')
print('Models cached successfully!')
"

# Download NLTK data
echo "Downloading NLTK data..."
$PYTHON_CMD -c "
import nltk
nltk.download('punkt', quiet=True)
nltk.download('punkt_tab', quiet=True)
print('NLTK data downloaded')
"

cd ..

# Frontend setup
echo -e "\n${YELLOW}Setting up React frontend...${NC}"
cd frontend

if [ ! -d "node_modules" ]; then
    echo "Installing npm dependencies..."
    npm install
fi

cd ..

# Create data directories
echo -e "\n${YELLOW}Creating data directories...${NC}"
mkdir -p data/chroma

echo -e "\n${GREEN}Setup complete!${NC}"
echo ""
echo "To start the application:"
echo "  ./scripts/start.sh"
echo ""
echo "Or manually:"
echo "  Backend:  cd backend && source .venv/bin/activate && uvicorn app.main:app --reload"
echo "  Frontend: cd frontend && npm run dev"
