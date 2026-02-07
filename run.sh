#!/bin/bash

# Configuration
PROJECT_DIR="$(pwd)/iturralde_app"
BACKEND_DIR="$PROJECT_DIR/backend"
FRONTEND_DIR="$PROJECT_DIR/frontend"

echo "Starting Iturralde Predictor Application Setup..."

# 1. Backend Setup
echo "Setting up Backend..."
if [ ! -d "$BACKEND_DIR/venv" ]; then
    python3 -m venv "$BACKEND_DIR/venv"
fi
source "$BACKEND_DIR/venv/bin/activate"
pip install -r "$BACKEND_DIR/requirements.txt"

# 2. Frontend Setup
echo "Setting up Frontend..."
cd "$FRONTEND_DIR"
# Always install to ensure deps are present (fast if cached)
npm install
npm install axios react-router-dom recharts framer-motion lucide-react

# 3. System checks
if ! command -v ffmpeg &> /dev/null; then
    echo "WARNING: ffmpeg is not installed. Whisper transcription requires ffmpeg."
    echo "Please install it using: sudo apt install ffmpeg"
fi

# 4. Start Everything
echo "Starting Application..."
# Backend in background
cd "$BACKEND_DIR"
uvicorn server:app --reload --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

# Frontend
cd "$FRONTEND_DIR"
npm run dev &
FRONTEND_PID=$!

echo "Backend running on http://localhost:8000"
echo "Frontend running on http://localhost:5173"
echo "Press Ctrl+C to stop."

trap "kill $BACKEND_PID $FRONTEND_PID; exit" SIGINT SIGTERM

wait
