#!/bin/bash

# Start script for fitness data analysis app
# Starts both the FastAPI backend and Next.js frontend

set -e  # Exit on error

echo "🏃‍♂️ Starting Fitness Data Analysis App"
echo "=====================================\n"

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Check if pipenv is installed
if ! command -v pipenv &> /dev/null; then
    echo "❌ pipenv not found. Please install pipenv: pip install pipenv"
    exit 1
fi

# Check if npm is installed
if ! command -v npm &> /dev/null; then
    echo "❌ npm not found. Please install Node.js and npm"
    exit 1
fi

# Install backend dependencies if needed
echo -e "${BLUE}📦 Installing Python dependencies...${NC}"
pipenv install

# Install frontend dependencies if needed
echo -e "${BLUE}📦 Installing Node.js dependencies...${NC}"
cd frontend
npm install
cd ..

echo -e "${GREEN}✅ Dependencies installed${NC}\n"

# Function to cleanup background processes
cleanup() {
    echo -e "\n${BLUE}🛑 Shutting down services...${NC}"
    # Kill background processes
    jobs -p | xargs -r kill
    exit 0
}

# Set up cleanup on script exit
trap cleanup SIGINT SIGTERM

echo -e "${GREEN}🚀 Starting services...${NC}"

# Start FastAPI backend in background
echo -e "${BLUE}🔧 Starting FastAPI backend on http://localhost:8000${NC}"
pipenv run python api.py &
BACKEND_PID=$!

# Wait a moment for backend to start
sleep 3

# Start Next.js frontend in background
echo -e "${BLUE}🌐 Starting Next.js frontend on http://localhost:3000${NC}"
cd frontend
npm run dev &
FRONTEND_PID=$!
cd ..

# Wait for processes to be ready
sleep 5

echo -e "\n${GREEN}✅ Services started successfully!${NC}"
echo -e "${GREEN}📊 Frontend: http://localhost:3000${NC}"
echo -e "${GREEN}🔧 Backend API: http://localhost:8000${NC}"
echo -e "${GREEN}📖 API Docs: http://localhost:8000/docs${NC}"
echo -e "\n${BLUE}Press Ctrl+C to stop all services${NC}\n"

# Wait for background processes
wait